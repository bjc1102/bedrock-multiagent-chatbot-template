"""Estimate Agent - AWS 마이그레이션 비용 견적 생성."""

from typing import AsyncIterator
from dataclasses import dataclass
import asyncio
from strands import Agent, tool
from strands.models import BedrockModel
import structlog

from config.settings import get_settings
from src.prompts.loader import load_prompts, get_system_prompt
from src.llm.handlers import StreamingCallbackHandler
from src.llm.tools import (
    get_sheet_data,
    read_pdf_page,
    get_pricing,
    get_pricing_attributes,
)

logger = structlog.get_logger()


@dataclass
class SubAgentEvent:
    """Sub-Agent 이벤트를 래핑하여 외부로 전달."""

    agent_name: str
    event: dict


@tool
async def estimate_agent(request: str, conversation_history: str | None = None) -> AsyncIterator:
    """
    AWS 마이그레이션 비용 견적을 생성합니다.

    업로드된 서버 현황표를 분석하여 AWS 서비스로 매핑하고,
    Pricing API를 통해 정확한 비용을 산출합니다.

    Args:
        request: 현재 견적 요청 내용
        conversation_history: 이전 대화 기록 (멀티턴 대화용)

    Yields:
        SubAgentEvent: 내부 도구 호출 이벤트
        str: 최종 견적서
    """
    try:
        settings = get_settings()
        prompts = load_prompts(settings.prompts_path)

        model = BedrockModel(
            model_id=settings.default_model_id,
            region_name=settings.aws_region,
            additional_request_fields={
                "thinking": {
                    "type": "enabled",
                    "budget_tokens": 4096,
                }
            },
        )

        system_prompt = get_system_prompt(prompts, "estimate_agent")
        handler = StreamingCallbackHandler()

        agent = Agent(
            model=model,
            system_prompt=system_prompt,
            callback_handler=handler,
            tools=[
                get_sheet_data,
                read_pdf_page,
                get_pricing,
                get_pricing_attributes,
            ],
        )

        # 대화 컨텍스트 구성
        if conversation_history:
            full_context = f"""[이전 대화 기록]
{conversation_history}

[현재 요청]
{request}"""
        else:
            full_context = request

        logger.info("Estimate Agent invoked", request=request[:100])

        result = None

        async def run_agent():
            nonlocal result
            try:
                result = await agent.invoke_async(full_context)
            except Exception as e:
                logger.error("Estimate Agent invoke error", error=str(e))
                handler._queue.put_nowait({"type": "error", "message": str(e)})
            finally:
                handler.mark_done()

        agent_task = asyncio.create_task(run_agent())

        async for event in handler.events():
            yield SubAgentEvent(agent_name="estimate_agent", event=event)

        await agent_task

        logger.info(
            "Estimate Agent completed",
            result_length=len(str(result)) if result else 0,
        )

        yield str(result) if result else "견적서를 생성하지 못했습니다."

    except Exception as e:
        logger.error("Estimate Agent error", error=str(e))
        yield f"견적 생성 중 오류가 발생했습니다: {str(e)}"
