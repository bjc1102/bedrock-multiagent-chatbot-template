"""Streaming Callback Handler - 사이클 추적 기반 스트리밍."""

from typing import AsyncIterator
from dataclasses import dataclass, field
from pathlib import Path
import asyncio
import json
from datetime import datetime
import structlog

logger = structlog.get_logger()

# 디버그 로그 파일
DEBUG_LOG_PATH = Path(__file__).parent.parent.parent.parent.parent / "tmp" / "callback_events.log"


@dataclass
class StreamingCallbackHandler:
    """사이클 추적 기반 스트리밍 핸들러.

    strands Agent의 이벤트 루프를 추적하여:
    - 도구 호출 사이클: Step 이벤트만 emit
    - 최종 사이클: 텍스트 스트리밍
    """

    # 상태
    current_tool_id: str | None = None
    seen_tool_ids: set = field(default_factory=set)
    seen_tool_results: set = field(default_factory=set)
    has_text_in_current_block: bool = False  # 현재 블록에 텍스트가 있는지

    # 이벤트 큐
    _queue: asyncio.Queue = field(default_factory=asyncio.Queue)
    _done: bool = False

    def __call__(self, **kwargs) -> None:
        """strands callback_handler 인터페이스."""
        # 파일에 이벤트 로깅
        self._log_to_file(kwargs)

        event = self._process_event(kwargs)
        if event:
            self._queue.put_nowait(event)

    def _log_to_file(self, kwargs: dict) -> None:
        """이벤트를 파일에 로깅."""
        try:
            # 직렬화 가능한 형태로 변환
            log_entry = {
                "timestamp": datetime.now().isoformat(),
                "keys": list(kwargs.keys()),
            }

            # 주요 필드 추출
            if "data" in kwargs:
                log_entry["data"] = kwargs["data"][:100] if len(kwargs.get("data", "")) > 100 else kwargs["data"]

            if "current_tool_use" in kwargs:
                tool = kwargs["current_tool_use"]
                log_entry["tool_use"] = {
                    "name": tool.get("name"),
                    "toolUseId": tool.get("toolUseId"),
                }

            if "stop_reason" in kwargs:
                log_entry["stop_reason"] = kwargs["stop_reason"]

            if "message" in kwargs:
                msg = kwargs["message"]
                if isinstance(msg, dict):
                    log_entry["message"] = {
                        "role": msg.get("role"),
                        "keys": list(msg.keys()) if isinstance(msg, dict) else str(type(msg)),
                    }
                    # toolResult 확인용 상세 로깅
                    content = msg.get("content", [])
                    if isinstance(content, list):
                        for item in content:
                            if isinstance(item, dict) and "toolResult" in item:
                                log_entry["has_toolResult"] = True
                                log_entry["toolResult_id"] = item["toolResult"].get("toolUseId", "")
                                break

            if "reasoningText" in kwargs:
                log_entry["reasoningText"] = kwargs["reasoningText"][:50] + "..."

            if "complete" in kwargs:
                log_entry["complete"] = kwargs["complete"]

            if "result" in kwargs:
                log_entry["result"] = "present"

            with open(DEBUG_LOG_PATH, "a") as f:
                f.write(json.dumps(log_entry, ensure_ascii=False) + "\n")

        except Exception as e:
            logger.warning("Failed to log event", error=str(e))

    def _process_event(self, kwargs: dict) -> dict | None:
        # Sub-Agent 이벤트 처리 (tool_stream_event)
        if "tool_stream_event" in kwargs:
            return self._process_sub_agent_event(kwargs["tool_stream_event"])

        # Extended Thinking
        if "reasoningText" in kwargs:
            return {
                "type": "thinking",
                "content": kwargs["reasoningText"],
            }

        # 텍스트 생성 - 바로 스트리밍
        if "data" in kwargs:
            self.has_text_in_current_block = True
            return {
                "type": "text",
                "content": kwargs["data"],
            }

        # 도구 호출 감지
        if "current_tool_use" in kwargs:
            tool_use = kwargs["current_tool_use"]
            tool_name = tool_use.get("name")
            tool_id = tool_use.get("toolUseId")

            # 새 도구 시작
            if tool_id and tool_id not in self.seen_tool_ids:
                self.seen_tool_ids.add(tool_id)
                self.current_tool_id = tool_id

                # 텍스트 블록이 있었으면 종료 신호 먼저 보냄
                if self.has_text_in_current_block:
                    self._queue.put_nowait({"type": "text_block_end"})
                    self.has_text_in_current_block = False

                return {
                    "type": "tool_start",
                    "tool_name": tool_name,
                    "tool_id": tool_id,
                }

            # tool input 업데이트
            tool_input = tool_use.get("input")
            if tool_input and tool_id == self.current_tool_id:
                return {
                    "type": "tool_input",
                    "tool_name": tool_name,
                    "tool_id": tool_id,
                    "content": str(tool_input),
                }
            return None

        # 도구 결과 (message 이벤트에서 추출)
        if "message" in kwargs:
            msg = kwargs["message"]
            if isinstance(msg, dict):
                result = self._extract_tool_result(msg)
                if result:
                    self.current_tool_id = None
                    return result
            return None

        # 완료 (result 이벤트)
        if "result" in kwargs:
            result = kwargs["result"]

            # 메트릭스
            if hasattr(result, "metrics"):
                metrics = result.metrics
                self._queue.put_nowait({
                    "type": "metadata",
                    "usage": {
                        "input_tokens": getattr(metrics, "input_tokens", 0),
                        "output_tokens": getattr(metrics, "output_tokens", 0),
                    },
                })

            self._done = True
            return None

        # 완료 (complete 이벤트) - fallback
        if kwargs.get("complete"):
            self._done = True
            return None

        return None

    def _extract_tool_result(self, message: dict) -> dict | None:
        """메시지에서 도구 결과 추출."""
        if message.get("role") != "user":
            return None

        for content in message.get("content", []):
            if "toolResult" not in content:
                continue

            tool_result = content["toolResult"]
            tool_use_id = tool_result.get("toolUseId", "")

            # 이미 처리된 결과는 스킵
            if tool_use_id in self.seen_tool_results:
                continue

            self.seen_tool_results.add(tool_use_id)

            # 결과 텍스트 추출
            result_content = tool_result.get("content", [])
            text_parts = [
                item["text"]
                for item in result_content
                if isinstance(item, dict) and "text" in item
            ]
            result_text = "\n".join(text_parts)

            return {
                "type": "tool_result",
                "tool_id": tool_use_id,
                "content": result_text,
                "result_count": len(result_content),
                "status": tool_result.get("status", "success"),
            }

        return None

    def _process_sub_agent_event(self, tool_stream: dict) -> dict | None:
        """Sub-Agent 이벤트 처리."""
        # SubAgentEvent 객체인 경우
        data = tool_stream.get("data")
        if data is None:
            return None

        # SubAgentEvent 타입 체크 (duck typing)
        if not hasattr(data, "agent_name") or not hasattr(data, "event"):
            return None

        agent_name = data.agent_name
        inner_event = data.event

        # Sub-Agent 내부 thinking
        if inner_event.get("type") == "thinking":
            return {
                "type": "thinking",
                "content": inner_event.get("content", ""),
                "agent_name": agent_name,
            }

        # Sub-Agent 내부 도구 시작
        if inner_event.get("type") == "tool_start":
            tool_name = inner_event.get("tool_name", "")
            tool_id = inner_event.get("tool_id", "")

            if tool_id and tool_id not in self.seen_tool_ids:
                self.seen_tool_ids.add(tool_id)
                return {
                    "type": "tool_start",
                    "tool_name": f"{agent_name}:{tool_name}",
                    "tool_id": tool_id,
                }

        # Sub-Agent 내부 도구 입력
        if inner_event.get("type") == "tool_input":
            return {
                "type": "tool_input",
                "tool_name": f"{agent_name}:{inner_event.get('tool_name', '')}",
                "tool_id": inner_event.get("tool_id", ""),
                "content": inner_event.get("content", ""),
            }

        # Sub-Agent 내부 도구 결과
        if inner_event.get("type") == "tool_result":
            tool_id = inner_event.get("tool_id", "")
            if tool_id not in self.seen_tool_results:
                self.seen_tool_results.add(tool_id)
                return {
                    "type": "tool_result",
                    "tool_id": tool_id,
                    "content": inner_event.get("content", ""),
                    "result_count": inner_event.get("result_count", 1),
                    "status": inner_event.get("status", "success"),
                }

        # Sub-Agent 텍스트는 무시 (최종 결과만 Orchestrator가 전달)
        return None

    def mark_done(self) -> None:
        """핸들러 완료 표시."""
        self._done = True

    async def events(self) -> AsyncIterator[dict]:
        """이벤트 스트림 반환."""
        while not self._done:
            try:
                event = await asyncio.wait_for(self._queue.get(), timeout=0.1)
                yield event
            except asyncio.TimeoutError:
                continue

        # 남은 이벤트 drain
        while not self._queue.empty():
            yield self._queue.get_nowait()
