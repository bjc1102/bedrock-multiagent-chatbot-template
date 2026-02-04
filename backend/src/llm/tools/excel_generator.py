from strands import tool
import structlog
import io
from datetime import datetime

from src.estimate.store import file_store

logger = structlog.get_logger()


@tool
def generate_estimate_excel(
    items: list[dict],
    region: str,
    include_ri: bool = True,
    customer_name: str | None = None,
) -> dict:
    """
    최종 견적서를 Excel 파일로 생성합니다.

    Args:
        items: 견적 항목 목록 (category, purpose, service, detail, hourly_rate, hours, quantity, monthly_cost 등)
        region: 견적 리전
        include_ri: RI 1년 가격 포함 여부
        customer_name: 고객사명

    Returns:
        생성된 Excel 파일의 바이트와 메타데이터
    """
    try:
        import xlsxwriter

        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {"in_memory": True})

        header_format = workbook.add_format(
            {
                "bold": True,
                "bg_color": "#4472C4",
                "font_color": "white",
                "border": 1,
                "align": "center",
                "valign": "vcenter",
            }
        )

        cell_format = workbook.add_format(
            {
                "border": 1,
                "align": "left",
                "valign": "vcenter",
            }
        )

        number_format = workbook.add_format(
            {
                "border": 1,
                "align": "right",
                "valign": "vcenter",
                "num_format": "#,##0.00",
            }
        )

        currency_format = workbook.add_format(
            {
                "border": 1,
                "align": "right",
                "valign": "vcenter",
                "num_format": "$#,##0.00",
            }
        )

        total_format = workbook.add_format(
            {
                "bold": True,
                "bg_color": "#E2EFDA",
                "border": 1,
                "align": "right",
                "valign": "vcenter",
                "num_format": "$#,##0.00",
            }
        )

        title_format = workbook.add_format(
            {
                "bold": True,
                "font_size": 16,
                "align": "left",
            }
        )

        info_format = workbook.add_format(
            {
                "font_size": 11,
                "align": "left",
            }
        )

        ws_detail = workbook.add_worksheet("견적 상세")

        ws_detail.set_column("A:A", 12)
        ws_detail.set_column("B:B", 15)
        ws_detail.set_column("C:C", 15)
        ws_detail.set_column("D:D", 25)
        ws_detail.set_column("E:E", 12)
        ws_detail.set_column("F:F", 10)
        ws_detail.set_column("G:G", 8)
        ws_detail.set_column("H:H", 15)
        ws_detail.set_column("I:I", 25)

        ws_detail.write("A1", "AWS 비용 견적서", title_format)
        ws_detail.write(
            "A3", f"생성일: {datetime.now().strftime('%Y-%m-%d')}", info_format
        )
        ws_detail.write("A4", f"리전: {region}", info_format)
        if customer_name:
            ws_detail.write("A5", f"고객사: {customer_name}", info_format)

        headers = [
            "구분",
            "용도",
            "서비스",
            "상세 내역",
            "시간당($)",
            "시간",
            "수량",
            "월 비용($)",
            "비고",
        ]
        header_row = 7

        for col, header in enumerate(headers):
            ws_detail.write(header_row, col, header, header_format)

        total_ondemand = 0
        total_ri = 0

        for row_idx, item in enumerate(items):
            row = header_row + 1 + row_idx

            ws_detail.write(row, 0, item.get("category", ""), cell_format)
            ws_detail.write(row, 1, item.get("purpose", ""), cell_format)
            ws_detail.write(row, 2, item.get("service", ""), cell_format)
            ws_detail.write(row, 3, item.get("detail", ""), cell_format)

            hourly = item.get("hourly_rate")
            if hourly is not None:
                ws_detail.write(row, 4, hourly, currency_format)
            else:
                ws_detail.write(row, 4, "가격 미확인", cell_format)

            ws_detail.write(row, 5, item.get("hours", 730), number_format)
            ws_detail.write(row, 6, item.get("quantity", 1), number_format)

            monthly = item.get("monthly_cost")
            if monthly is not None:
                ws_detail.write(row, 7, monthly, currency_format)
                total_ondemand += monthly
            else:
                ws_detail.write(row, 7, "미확인", cell_format)

            ws_detail.write(row, 8, item.get("note", ""), cell_format)

            if include_ri and item.get("monthly_cost_ri"):
                total_ri += item["monthly_cost_ri"]

        summary_row = header_row + len(items) + 2

        ws_detail.write(summary_row, 6, "월 합계 (On-Demand)", cell_format)
        ws_detail.write(summary_row, 7, total_ondemand, total_format)

        if include_ri and total_ri > 0:
            ws_detail.write(summary_row + 1, 6, "월 합계 (RI 1년)", cell_format)
            ws_detail.write(summary_row + 1, 7, total_ri, total_format)

            savings = (
                ((total_ondemand - total_ri) / total_ondemand * 100)
                if total_ondemand > 0
                else 0
            )
            ws_detail.write(summary_row + 1, 8, f"{savings:.0f}% 절감", info_format)

        ws_detail.write(summary_row + 3, 6, "연 비용 (On-Demand)", cell_format)
        ws_detail.write(summary_row + 3, 7, total_ondemand * 12, total_format)

        if include_ri and total_ri > 0:
            ws_detail.write(summary_row + 4, 6, "연 비용 (RI 1년)", cell_format)
            ws_detail.write(summary_row + 4, 7, total_ri * 12, total_format)

        workbook.close()
        output.seek(0)

        filename = f"AWS_Estimate_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"
        content = output.getvalue()

        # file_store에 저장 (다운로드용)
        context = file_store.get_current_context()
        download_url = None
        if context:
            file_store.save_estimate(context.conversation_id, filename, content)
            download_url = f"/api/estimate/{context.conversation_id}/download"

        logger.info(
            "Excel generated",
            item_count=len(items),
            total_ondemand=total_ondemand,
            filename=filename,
            has_download_url=download_url is not None,
        )

        return {
            "success": True,
            "filename": filename,
            "download_url": download_url,
            "total_monthly_ondemand": total_ondemand,
            "total_monthly_ri": total_ri if include_ri else None,
            "item_count": len(items),
        }

    except Exception as e:
        logger.error("Excel generation failed", error=str(e))
        return {
            "success": False,
            "error": f"Excel 생성 실패: {str(e)}",
            "filename": None,
            "content": None,
        }
