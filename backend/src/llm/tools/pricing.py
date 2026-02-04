import os
import traceback
import uuid
from strands import tool
from strands.tools.mcp import MCPClient
from mcp import stdio_client, StdioServerParameters
import structlog

logger = structlog.get_logger()


def _create_mcp_client() -> MCPClient:
    """매 요청마다 새 MCP 클라이언트 생성 (STDIO는 재사용 불가)"""
    # 현재 환경변수 상속 + AWS_REGION 설정
    env = os.environ.copy()
    env["AWS_REGION"] = "us-east-1"

    # dev: AWS_PROFILE 환경변수 사용, prod: 설정 안 하면 ECS Task Role 사용
    aws_profile = os.environ.get("AWS_PROFILE")
    if aws_profile:
        env["AWS_PROFILE"] = aws_profile

    return MCPClient(
        lambda: stdio_client(
            StdioServerParameters(
                command="uvx",
                args=["awslabs.aws-pricing-mcp-server@latest"],
                env=env,
            )
        )
    )


@tool
def get_pricing(
    service_code: str,
    region: str,
    filters: list[dict] | None = None,
    pricing_type: str = "on_demand",
) -> dict:
    """
    AWS 서비스 가격을 조회합니다.

    Args:
        service_code: AWS 서비스 코드 (AmazonEC2, AmazonRDS, AmazonS3, AmazonEBS, AWSDataTransfer)
        region: AWS 리전 (예: ap-northeast-2)
        filters: 가격 필터 조건 목록
        pricing_type: 가격 유형 (on_demand, ri_1yr)

    Returns:
        가격 정보와 상세 내역
    """
    try:
        mcp = _create_mcp_client()

        with mcp:
            api_filters = filters or []
            output_options = {
                "pricing_terms": ["OnDemand", "FlatRate"]
                if pricing_type == "on_demand"
                else ["Reserved"],
                "exclude_free_products": True,
            }

            result = mcp.call_tool_sync(
                tool_use_id=str(uuid.uuid4()),
                name="get_pricing",
                arguments={
                    "service_code": service_code,
                    "region": region,
                    "filters": api_filters,
                    "output_options": output_options,
                },
            )

            logger.info(
                "Pricing fetched",
                service_code=service_code,
                region=region,
            )

            return {
                "success": True,
                "service_code": service_code,
                "region": region,
                "pricing_type": pricing_type,
                "data": result,
            }

    except Exception as e:
        error_str = str(e).lower()
        tb = traceback.format_exc()
        if "throttling" in error_str or "rate limit" in error_str:
            logger.warning("Pricing API throttled", service_code=service_code)
        else:
            logger.error(
                "Pricing fetch failed",
                service_code=service_code,
                error=str(e),
                traceback=tb,
            )

        return {
            "success": False,
            "error": f"가격 조회 실패: {str(e)}",
            "service_code": service_code,
            "region": region,
            "data": None,
            "traceback": tb,
        }


@tool
def get_pricing_attributes(service_code: str, attribute_name: str) -> dict:
    """
    AWS 서비스의 가격 필터 속성 값을 조회합니다.

    Args:
        service_code: AWS 서비스 코드
        attribute_name: 속성명 (예: instanceType, memory)

    Returns:
        속성 값 목록
    """
    try:
        mcp = _create_mcp_client()

        with mcp:
            result = mcp.call_tool_sync(
                tool_use_id=str(uuid.uuid4()),
                name="get_pricing_attribute_values",
                arguments={
                    "service_code": service_code,
                    "attribute_names": [attribute_name],
                },
            )

            return {
                "success": True,
                "service_code": service_code,
                "attribute_name": attribute_name,
                "values": result.get(attribute_name, [])
                if isinstance(result, dict)
                else [],
            }

    except Exception as e:
        logger.error("Attribute fetch failed", service_code=service_code, error=str(e))
        return {
            "success": False,
            "error": str(e),
            "values": [],
        }
