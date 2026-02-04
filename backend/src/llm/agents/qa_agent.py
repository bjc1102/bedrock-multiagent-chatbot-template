"""QA Agent - AWS 기술 질의 및 가격 질문 답변."""

from typing import AsyncIterator
from dataclasses import dataclass
import asyncio
from strands import Agent, tool
from strands.models import BedrockModel
import structlog

from config.settings import get_settings
from src.prompts.loader import load_prompts, get_system_prompt
from src.llm.handlers import StreamingCallbackHandler
from src.llm.tools.documentation import search_documentation, read_documentation
from src.llm.tools.pricing import get_pricing, get_pricing_attributes

logger = structlog.get_logger()


@dataclass
class SubAgentEvent:
    """Sub-Agent 이벤트를 래핑하여 외부로 전달."""

    agent_name: str
    event: dict


@tool
async def qa_agent(query: str, conversation_history: str | None = None) -> AsyncIterator:
    """
    AWS 기술 질의 및 가격 질문에 답변합니다.

    AWS 공식 문서를 검색하여 정확한 기술 정보를 제공하고,
    가격 관련 질문에는 AWS Pricing API를 활용하여 답변합니다.

    Args:
        query: 사용자의 AWS 관련 질문
        conversation_history: 이전 대화 기록 (멀티턴 대화용)

    Yields:
        SubAgentEvent: 내부 도구 호출 이벤트
        str: 최종 답변
    """
    try:
        settings = get_settings()
        prompts = load_prompts(settings.prompts_path)

        model = BedrockModel(
            model_id=settings.default_model_id,
            region_name=settings.aws_region,
        )

        system_prompt = get_system_prompt(prompts, "qa_agent")
        handler = StreamingCallbackHandler()

        agent = Agent(
            model=model,
            system_prompt=system_prompt,
            callback_handler=handler,
            tools=[
                search_documentation,
                read_documentation,
                get_pricing,
                get_pricing_attributes,
            ],
        )

        # 대화 컨텍스트 구성
        if conversation_history:
            full_context = f"""[이전 대화 기록]
{conversation_history}

[현재 질문]
{query}"""
        else:
            full_context = query

        logger.info("QA Agent invoked", query=query[:100])

        # Agent 실행 (백그라운드)
        result = None

        async def run_agent():
            nonlocal result
            try:
                result = await agent.invoke_async(full_context)
            except Exception as e:
                logger.error("QA Agent invoke error", error=str(e))
                handler._queue.put_nowait({"type": "error", "message": str(e)})
            finally:
                handler.mark_done()

        agent_task = asyncio.create_task(run_agent())

        # 이벤트 스트림 전달 (SubAgentEvent로 래핑)
        async for event in handler.events():
            yield SubAgentEvent(agent_name="qa_agent", event=event)

        await agent_task

        logger.info(
            "QA Agent completed", result_length=len(str(result)) if result else 0
        )

        yield str(result) if result else "답변을 생성하지 못했습니다."

    except Exception as e:
        logger.error("QA Agent error", error=str(e))
        yield f"질문 처리 중 오류가 발생했습니다: {str(e)}"
