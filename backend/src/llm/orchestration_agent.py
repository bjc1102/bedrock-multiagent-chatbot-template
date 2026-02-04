"""Orchestration Agent - 사용자 요청을 분석하여 적절한 에이전트에 위임."""

from typing import AsyncGenerator
import asyncio
from strands import Agent
from strands.models import BedrockModel
import structlog

from config.settings import get_settings
from src.prompts.loader import load_prompts, get_system_prompt
from src.estimate import file_store
from src.llm.agents import qa_agent, estimate_agent
from src.llm.handlers import StreamingCallbackHandler

logger = structlog.get_logger()


class OrchestrationAgent:
    def __init__(self):
        self.settings = get_settings()
        self.prompts = load_prompts(self.settings.prompts_path)

    def _create_agent(self, callback_handler: StreamingCallbackHandler) -> Agent:
        model = BedrockModel(
            model_id=self.settings.default_model_id,
            region_name=self.settings.aws_region,
            additional_request_fields={
                "thinking": {
                    "type": "enabled",
                    "budget_tokens": 4096,
                }
            },
        )

        system_prompt = get_system_prompt(self.prompts, "orchestrator")

        return Agent(
            model=model,
            system_prompt=system_prompt,
            callback_handler=callback_handler,
            tools=[
                qa_agent,
                estimate_agent,
            ],
        )

    async def chat_stream(
        self,
        message: str,
        conversation_id: str | None = None,
        history: str | None = None,
    ) -> AsyncGenerator[dict, None]:
        handler = StreamingCallbackHandler()
        agent = self._create_agent(callback_handler=handler)

        context_message = self._build_context_message(message, conversation_id, history)

        logger.info(
            "Orchestration agent stream started",
            conversation_id=conversation_id,
            has_file_context=conversation_id is not None,
        )

        # Agent 실행 (백그라운드)
        async def run_agent():
            try:
                await agent.invoke_async(context_message)
            except Exception as e:
                logger.error("Agent invoke error", error=str(e))
                handler._queue.put_nowait({"type": "error", "message": str(e)})
            finally:
                handler.mark_done()

        agent_task = asyncio.create_task(run_agent())

        # 이벤트 스트림 전달
        try:
            async for event in handler.events():
                yield event
        except Exception as e:
            logger.error("Event stream error", error=str(e))
            yield {"type": "error", "message": str(e)}
        finally:
            await agent_task

    def _build_context_message(
        self, message: str, conversation_id: str | None, history: str | None = None
    ) -> str:
        """파일 컨텍스트와 대화 기록을 포함한 메시지 생성."""
        parts = []

        # 1. 대화 기록 추가
        if history:
            parts.append(f"[이전 대화 기록]\n{history}")

        # 2. 파일 컨텍스트 추가
        if conversation_id:
            file_context = file_store.get(conversation_id)
            if file_context and file_context.file:
                file_store.set_current_context(file_context)
                if file_context.metadata:
                    preview_text = file_context.metadata.to_context_string()
                    parts.append(f"[업로드된 파일: {file_context.file.file_name}]\n{preview_text}")
                else:
                    parts.append(f"[업로드된 파일: {file_context.file.file_name}]")

        # 3. 현재 메시지 추가
        parts.append(f"[현재 요청]\n{message}")

        return "\n\n---\n\n".join(parts)


orchestration_agent = OrchestrationAgent()
