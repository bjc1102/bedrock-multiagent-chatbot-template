"""AWS Documentation MCP 도구 래퍼."""

import os
import traceback
import uuid
from strands import tool
from strands.tools.mcp import MCPClient
from mcp import stdio_client, StdioServerParameters
import structlog

logger = structlog.get_logger()


def _create_docs_mcp_client() -> MCPClient:
    """AWS Documentation MCP 클라이언트 생성."""
    env = os.environ.copy()

    aws_profile = os.environ.get("AWS_PROFILE")
    if aws_profile:
        env["AWS_PROFILE"] = aws_profile

    return MCPClient(
        lambda: stdio_client(
            StdioServerParameters(
                command="uvx",
                args=["awslabs.aws-documentation-mcp-server@latest"],
                env=env,
            )
        )
    )


@tool
def search_documentation(
    search_phrase: str,
    limit: int = 10,
) -> dict:
    """
    AWS 공식 문서를 검색합니다.

    Args:
        search_phrase: 검색할 문구 (예: "Lambda function URLs", "S3 bucket versioning")
        limit: 반환할 최대 결과 수 (기본값: 10)

    Returns:
        검색 결과 목록 (url, title, context 포함)
    """
    try:
        mcp = _create_docs_mcp_client()

        with mcp:
            result = mcp.call_tool_sync(
                tool_use_id=str(uuid.uuid4()),
                name="search_documentation",
                arguments={
                    "search_phrase": search_phrase,
                    "limit": limit,
                },
            )

            logger.info(
                "Documentation search completed",
                search_phrase=search_phrase,
                result_count=len(result) if isinstance(result, list) else 1,
            )

            return {
                "success": True,
                "search_phrase": search_phrase,
                "results": result,
            }

    except FileNotFoundError:
        logger.error("uvx command not found")
        return {
            "success": False,
            "error": "uvx 명령어를 찾을 수 없습니다. uv를 설치해주세요.",
            "search_phrase": search_phrase,
            "results": [],
        }
    except Exception as e:
        tb = traceback.format_exc()
        logger.error("Documentation search failed", error=str(e), traceback=tb)
        return {
            "success": False,
            "error": f"문서 검색 실패: {str(e)}",
            "search_phrase": search_phrase,
            "results": [],
            "traceback": tb,
        }


@tool
def read_documentation(
    url: str,
    max_length: int = 5000,
    start_index: int = 0,
) -> dict:
    """
    AWS 공식 문서 페이지의 내용을 읽습니다.

    Args:
        url: AWS 문서 URL (docs.aws.amazon.com 도메인)
        max_length: 반환할 최대 문자 수 (기본값: 5000)
        start_index: 시작 인덱스 (긴 문서 페이지네이션용)

    Returns:
        문서 내용 (마크다운 형식)
    """
    try:
        mcp = _create_docs_mcp_client()

        with mcp:
            result = mcp.call_tool_sync(
                tool_use_id=str(uuid.uuid4()),
                name="read_documentation",
                arguments={
                    "url": url,
                    "max_length": max_length,
                    "start_index": start_index,
                },
            )

            logger.info(
                "Documentation read completed",
                url=url,
                content_length=len(str(result)) if result else 0,
            )

            return {
                "success": True,
                "url": url,
                "content": result,
            }

    except FileNotFoundError:
        logger.error("uvx command not found")
        return {
            "success": False,
            "error": "uvx 명령어를 찾을 수 없습니다. uv를 설치해주세요.",
            "url": url,
            "content": None,
        }
    except Exception as e:
        tb = traceback.format_exc()
        logger.error("Documentation read failed", url=url, error=str(e), traceback=tb)
        return {
            "success": False,
            "error": f"문서 읽기 실패: {str(e)}",
            "url": url,
            "content": None,
            "traceback": tb,
        }
