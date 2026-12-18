#!/usr/bin/env node
"use strict";

const fs = require("fs");
const path = require("path");

const SKILL_SPEC = {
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
};

function buildTemplate() {
  const tpl = {};
  for (const item of SKILL_SPEC.inputsRequired) {
    tpl[item.field] = "";
  }
  return tpl;
}

function validateInput(payload) {
  const present = [];
  const missing = [];
  for (const item of SKILL_SPEC.inputsRequired) {
    const val = payload[item.field];
    if (val === undefined || val === null || String(val).trim() === "") missing.push(item.field);
    else present.push(item.field);
  }
  const total = SKILL_SPEC.inputsRequired.length;
  const score = total > 0 ? Math.round((present.length / total) * 1000) / 10 : 100;
  return { slug: SKILL_SPEC.slug, ready: missing.length === 0, readinessPercent: score, presentFields: present, missingFields: missing };
}

function main() {
  const args = process.argv.slice(2);
  const tplIdx = args.indexOf("--template");
  if (tplIdx !== -1 && args[tplIdx + 1]) {
    const target = path.resolve(args[tplIdx + 1]);
    fs.writeFileSync(target, JSON.stringify(buildTemplate(), null, 2) + "\n", "utf8");
    console.log("Created template:", target);
    return;
  }
  const valIdx = args.indexOf("--validate");
  if (valIdx !== -1 && args[valIdx + 1]) {
    const result = validateInput(JSON.parse(fs.readFileSync(path.resolve(args[valIdx + 1]), "utf8")));
    console.log(JSON.stringify(result, null, 2));
    if (!result.ready) process.exitCode = 2;
    return;
  }
  if (args.includes("--checklist")) {
    SKILL_SPEC.checklist.forEach((item, i) => console.log(`${i + 1}. [ ] ${item}`));
    return;
  }
  console.log(JSON.stringify({
    id: SKILL_SPEC.id,
    slug: SKILL_SPEC.slug,
    title: SKILL_SPEC.title,
    category: SKILL_SPEC.category,
    requiredFields: SKILL_SPEC.inputsRequired.map((x) => x.field),
  }, null, 2));
}

if (require.main === module) {
  main();
}

module.exports = { SKILL_SPEC, buildTemplate, validateInput };
