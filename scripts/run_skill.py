#!/usr/bin/env python3
"""Python runner and input validator for aia-messy-excel-csv-cleaner."""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

SKILL_SPEC: Dict[str, Any] = json.loads(r"""{
  "id": "457",
  "slug": "aia-messy-excel-csv-cleaner",
  "title": "Làm sạch, chuẩn hóa dữ liệu Excel/CSV lộn xộn quy mô lớn tự động",
  "description": "Xây dựng quy trình tự động bằng Python (Polars/Pandas) hoặc Power Query để xử lý các file Excel/CSV lộn xộn nhiều sheet, gộp ô (merged cells), lẫn định dạng ngày tháng Việt/Mỹ, sai mã hóa UTF-8 và chuẩn hóa số điện thoại/tỉnh thành trước khi nạp vào BI/ERP.",
  "category": "AI Agent, Tự động hóa & BI Dữ liệu",
  "language": "vi",
  "nd30Compliant": false,
  "inputsRequired": [
    {
      "field": "Tập file mẫu Excel/CSV đại diện",
      "detail": "Ít nhất 3-5 file thực tế từ các nguồn/chi nhánh khác nhau thể hiện đủ các kiểu lỗi định dạng."
    },
    {
      "field": "Lược đồ dữ liệu chuẩn đầu ra (Target Schema)",
      "detail": "Tên cột chuẩn snake_case, kiểu dữ liệu (String, Int64, Float64, Date YYYY-MM-DD), cột bắt buộc không được null."
    },
    {
      "field": "Quy tắc xử lý giá trị ngoại lệ",
      "detail": "Cách xử lý khi gặp SĐT sai độ dài, ngày tháng không hợp lệ hoặc dòng thiếu mã khách hàng (quarantine hay gán mặc định)."
    },
    {
      "field": "Định dạng & Nơi lưu đầu ra",
      "detail": "Xuất ra Parquet/CSV sạch, Google Sheets hoặc nạp trực tiếp vào PostgreSQL/DuckDB."
    }
  ],
  "workflowSteps": [
    {
      "stepTitle": "Khảo sát cấu trúc thực tế và phát hiện bẫy định dạng",
      "actions": [
        "Tự động quét encoding file (UTF-8, UTF-8-SIG, CP1252), dấu phân cách CSV (, hoặc ;), và xác định đúng dòng tiêu đề (header row) thay vì mặc định dòng 1.",
        "Liệt kê toàn bộ tên cột biến thể từ các file (ví dụ 'SĐT', 'Dien thoai', 'Phone') để lập bảng ánh xạ tên cột (Column Mapping)."
      ]
    },
    {
      "stepTitle": "Xử lý cấu trúc bảng lộn xộn (Merged Cells, Subtotal, Cột ẩn)",
      "actions": [
        "Điền giá trị xuống (forward-fill) cho các ô bị gộp dọc (merged cells) ở cột nhóm/chi nhánh trước khi loại bỏ các dòng trống hoặc dòng ghi chú cuối bảng.",
        "Lọc bỏ các dòng tổng phụ (Subtotal/Tổng cộng) xen giữa dữ liệu bằng biểu thức chính quy hoặc điều kiện khóa chính rỗng."
      ]
    },
    {
      "stepTitle": "Chuẩn hóa kiểu dữ liệu: Ngày tháng, Tiền tệ, SĐT và Chuỗi tiếng Việt",
      "actions": [
        "Chuẩn hóa Unicode tiếng Việt về dạng dựng sẵn (NFC), cắt khoảng trắng thừa đầu/cuối và gom nhiều khoảng trắng liên tiếp thành một.",
        "Chuẩn hóa SĐT Việt Nam (đổi +84/84 thành 0, xóa dấu chấm/gạch, kiểm tra đủ 10 số), tách riêng định dạng ngày DD/MM/YYYY và chuyển số tiền dạng chuỗi về kiểu số chuẩn."
      ]
    },
    {
      "stepTitle": "Kiểm định chất lượng (Data Quality Gate) và tách dòng lỗi",
      "actions": [
        "Áp dụng các luật kiểm tra schema (Pandera/Pydantic hoặc rule Polars): kiểm tra trùng khóa chính, giá trị âm bất hợp lệ, ngày tương lai vô lý.",
        "Tách các dòng vi phạm sang file 'quarantine_errors.csv' kèm cột lý do lỗi để người phụ trách sửa tại nguồn, không làm hỏng luồng dữ liệu sạch."
      ]
    },
    {
      "stepTitle": "Đối soát tổng kiểm soát và xuất dữ liệu sạch",
      "actions": [
        "So sánh tổng số lượng và tổng tiền trước khi lọc dòng lỗi và tổng (dữ liệu sạch + dữ liệu quarantine) để đảm bảo không thất thoát 1 dòng nào.",
        "Xuất file sạch (Parquet/CSV UTF-8) kèm báo cáo tóm tắt Data Profiling (số dòng nạp, tỷ lệ null, số dòng lỗi)."
      ]
    }
  ],
  "rules": [
    "Phương trình bảo toàn dữ liệu: Count(Raw_Data_Rows) == Count(Clean_Rows) + Count(Quarantine_Rows) + Count(Intentional_Subtotals_Removed).",
    "Chuẩn hóa Unicode bắt buộc: Mọi chuỗi tiếng Việt phải đưa về NFC trước khi so sánh/join để tránh lỗi 2 chữ 'Hòa' nhìn giống nhau nhưng khác mã byte.",
    "Quy tắc giữ số 0 đầu: Mã SKU, SĐT, CCCD, Mã số thuế phải đọc dưới dạng String ngay từ bước parse file, không để Excel/Pandas tự ép thành số nguyên."
  ],
  "pitfalls": [
    "Để Pandas/Excel tự đoán kiểu dữ liệu khiến số điện thoại hoặc mã SKU '00123' bị mất số 0 ở đầu.",
    "Lẫn lộn ngày DD/MM/YYYY và MM/DD/YYYY (ví dụ ngày 04/05 hiểu nhầm thành 5 tháng 4 thay vì 4 tháng 5) mà không kiểm tra dải giá trị.",
    "Gộp nhầm cả dòng 'Tổng cộng' ở cuối các sheet chi nhánh vào bảng dữ liệu làm doanh thu bị nhân đôi."
  ],
  "checklist": [
    "Bảng ánh xạ tên cột (Column Mapping Dictionary) cho các nguồn file lộn xộn.",
    "Script Python (Polars/Pandas) hoặc Power Query làm sạch tự động có xử lý Unicode NFC, SĐT, ngày tháng và tiền tệ.",
    "Cơ chế tách file Quarantine Errors kèm lý do lỗi rõ ràng cho từng dòng.",
    "Báo cáo đối soát tổng kiểm soát (Control Totals) chứng minh không mất mát dữ liệu."
  ]
}""")


def build_template() -> Dict[str, str]:
    """Create starter JSON keyed by every required field."""
    return {item["field"]: "" for item in SKILL_SPEC["inputsRequired"]}


def validate_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Validate input JSON against required fields."""
    missing: List[str] = []
    present: List[str] = []
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        val = payload.get(field)
        if val is None or (isinstance(val, str) and not val.strip()):
            missing.append(field)
        else:
            present.append(field)
    total = len(SKILL_SPEC["inputsRequired"])
    score = round((len(present) / total) * 100, 1) if total else 100.0
    return {
        "skill": SKILL_SPEC["slug"],
        "ready": len(missing) == 0,
        "readinessPercent": score,
        "presentFields": present,
        "missingFields": missing,
    }


def render_runbook(payload: Dict[str, Any]) -> str:
    """Render structured Markdown runbook from supplied inputs."""
    lines = [
        f"# Runbook: [{SKILL_SPEC['id']}] {SKILL_SPEC['title']}",
        f"- Category: {SKILL_SPEC['category']}",
        "",
        "## Provided Inputs",
    ]
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        lines.append(f"- **{field}**: {payload.get(field, '<missing>')}")
    lines.append("")
    lines.append("## Workflow Steps")
    for idx, step in enumerate(SKILL_SPEC["workflowSteps"], start=1):
        lines.append(f"{idx}. **{step['stepTitle']}**")
        for act in step["actions"]:
            lines.append(f"   - {act}")
    lines.append("")
    lines.append("## Checklist")
    for chk in SKILL_SPEC["checklist"]:
        lines.append(f"- [ ] {chk}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=f"Runner for {SKILL_SPEC['slug']}")
    parser.add_argument("--info", action="store_true")
    parser.add_argument("--checklist", action="store_true")
    parser.add_argument("--template", metavar="FILE")
    parser.add_argument("--validate", metavar="FILE")
    parser.add_argument("--runbook", metavar="FILE")
    args = parser.parse_args()

    if args.template:
        out_path = Path(args.template)
        out_path.write_text(json.dumps(build_template(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote starter input template to {out_path}")
        return 0
    if args.validate:
        data = json.loads(Path(args.validate).read_text(encoding="utf-8"))
        report = validate_payload(data)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["ready"] else 2
    if args.runbook:
        data = json.loads(Path(args.runbook).read_text(encoding="utf-8"))
        print(render_runbook(data))
        return 0
    if args.checklist:
        for idx, chk in enumerate(SKILL_SPEC["checklist"], start=1):
            print(f"{idx}. [ ] {chk}")
        return 0

    print(json.dumps({
        "id": SKILL_SPEC["id"],
        "slug": SKILL_SPEC["slug"],
        "title": SKILL_SPEC["title"],
        "category": SKILL_SPEC["category"],
        "requiredInputCount": len(SKILL_SPEC["inputsRequired"]),
        "workflowStepCount": len(SKILL_SPEC["workflowSteps"]),
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
