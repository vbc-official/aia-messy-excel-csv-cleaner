# Làm sạch, chuẩn hóa dữ liệu Excel/CSV lộn xộn quy mô lớn tự động

> **Nhóm chuyên môn:** AI Agent, Tự động hóa & BI Dữ liệu | **Kho độc lập:** `vbc-official/aia-messy-excel-csv-cleaner` | **Giấy phép:** MIT

Xây dựng quy trình tự động bằng Python (Polars/Pandas) hoặc Power Query để xử lý các file Excel/CSV lộn xộn nhiều sheet, gộp ô (merged cells), lẫn định dạng ngày tháng Việt/Mỹ, sai mã hóa UTF-8 và chuẩn hóa số điện thoại/tỉnh thành trước khi nạp vào BI/ERP.

---

## 1. Chức năng cốt lõi của Skill

Skill này giúp AI Agent và người dùng thực hiện trọn vẹn nghiệp vụ **Làm sạch, chuẩn hóa dữ liệu Excel/CSV lộn xộn quy mô lớn tự động** theo quy trình chuẩn hóa:
1. **Kiểm tra & thu thập đủ đầu vào bắt buộc:** Tự động rà soát 4 trường dữ liệu đầu vào trước khi xử lý.
2. **Thực thi theo quy trình 5 bước chuẩn:** Dẫn dắt từng bước từ phân tích điều kiện, áp dụng căn cứ pháp lý đến hoàn thiện hồ sơ/kết quả đầu ra.
3. **Kiểm soát rủi ro & nghiệm thu:** Áp dụng các quy tắc kiểm soát bắt buộc, cảnh báo lỗi thường gặp và xuất checklist nghiệm thu 4 điểm.

## 2. Khi nào kích hoạt & Câu lệnh gọi mẫu

- Nhân sự dữ liệu hoặc kế toán phải xử lý hàng tuần các file Excel gửi từ nhiều chi nhánh/nhà phân phối với cấu trúc cột lệch nhau, có dòng tiêu đề gộp ô và dòng tổng cộng xen giữa bảng.
- File CSV xuất từ hệ thống cũ bị lỗi font tiếng Việt (UTF-8 BOM vs Windows-1258), lẫn ngày dạng DD/MM/YYYY và MM/DD/YYYY hoặc số tiền dính ký tự 'VND', dấu chấm/phẩy lẫn lộn.
- Dữ liệu đầu vào quá lớn (hàng trăm nghìn đến vài triệu dòng) làm Excel bị treo khi dùng công thức VLOOKUP thủ công.

**Ví dụ câu lệnh gọi AI Agent (Prompt mẫu):**
- *"Áp dụng skill `aia-messy-excel-csv-cleaner` để thực hiện: Làm sạch, chuẩn hóa dữ liệu Excel/CSV lộn xộn quy mô lớn tự động."*
- *"Kiểm tra dữ liệu đầu vào và lập checklist nghiệm thu cho nghiệp vụ Làm sạch, chuẩn hóa dữ liệu Excel/CSV lộn xộn quy mô lớn tự động."*
- *"Hướng dẫn chi tiết từng bước và cảnh báo lỗi thường gặp khi làm Làm sạch, chuẩn hóa dữ liệu Excel/CSV lộn xộn quy mô lớn tự động."*

## 3. Căn cứ pháp lý & Chuẩn nghiệp vụ

- Nguyên tắc toàn vẹn dữ liệu ETL: không bao giờ ghi đè trực tiếp lên file gốc (Immutable Raw Layer), mọi bước làm sạch phải tái lập được qua code/script.
- Chuẩn hóa dữ liệu Việt Nam: SĐT di động 10 số đầu 0, mã hóa UTF-8, múi giờ +07:00 và chuẩn danh mục đơn vị hành chính.
- Kiểm soát chất lượng dữ liệu (Data Quality Assertions): đếm số dòng đầu vào vs đầu ra, tổng kiểm soát (Control Total) cột tiền trước và sau khi làm sạch.

## 4. Dữ liệu đầu vào cần chuẩn bị

| Trường dữ liệu | Mô tả & Yêu cầu cụ thể |
| :--- | :--- |
| **Tập file mẫu Excel/CSV đại diện** | Ít nhất 3-5 file thực tế từ các nguồn/chi nhánh khác nhau thể hiện đủ các kiểu lỗi định dạng. |
| **Lược đồ dữ liệu chuẩn đầu ra (Target Schema)** | Tên cột chuẩn snake_case, kiểu dữ liệu (String, Int64, Float64, Date YYYY-MM-DD), cột bắt buộc không được null. |
| **Quy tắc xử lý giá trị ngoại lệ** | Cách xử lý khi gặp SĐT sai độ dài, ngày tháng không hợp lệ hoặc dòng thiếu mã khách hàng (quarantine hay gán mặc định). |
| **Định dạng & Nơi lưu đầu ra** | Xuất ra Parquet/CSV sạch, Google Sheets hoặc nạp trực tiếp vào PostgreSQL/DuckDB. |

**Mẫu JSON đầu vào (`input.json`):**
```json
{
  "Tập file mẫu Excel/CSV đại diện": "<Ít nhất 3-5 file thực tế từ các nguồn/chi nhánh >",
  "Lược đồ dữ liệu chuẩn đầu ra (Target Schema)": "<Tên cột chuẩn snake_case, kiểu dữ liệu (String, >",
  "Quy tắc xử lý giá trị ngoại lệ": "<Cách xử lý khi gặp SĐT sai độ dài, ngày tháng kh>",
  "Định dạng & Nơi lưu đầu ra": "<Xuất ra Parquet/CSV sạch, Google Sheets hoặc nạp>"
}
```

## 5. Quy trình thực hiện chi tiết từng bước

### Bước 1: Khảo sát cấu trúc thực tế và phát hiện bẫy định dạng
  - Tự động quét encoding file (UTF-8, UTF-8-SIG, CP1252), dấu phân cách CSV (, hoặc ;), và xác định đúng dòng tiêu đề (header row) thay vì mặc định dòng 1.
  - Liệt kê toàn bộ tên cột biến thể từ các file (ví dụ 'SĐT', 'Dien thoai', 'Phone') để lập bảng ánh xạ tên cột (Column Mapping).

### Bước 2: Xử lý cấu trúc bảng lộn xộn (Merged Cells, Subtotal, Cột ẩn)
  - Điền giá trị xuống (forward-fill) cho các ô bị gộp dọc (merged cells) ở cột nhóm/chi nhánh trước khi loại bỏ các dòng trống hoặc dòng ghi chú cuối bảng.
  - Lọc bỏ các dòng tổng phụ (Subtotal/Tổng cộng) xen giữa dữ liệu bằng biểu thức chính quy hoặc điều kiện khóa chính rỗng.

### Bước 3: Chuẩn hóa kiểu dữ liệu: Ngày tháng, Tiền tệ, SĐT và Chuỗi tiếng Việt
  - Chuẩn hóa Unicode tiếng Việt về dạng dựng sẵn (NFC), cắt khoảng trắng thừa đầu/cuối và gom nhiều khoảng trắng liên tiếp thành một.
  - Chuẩn hóa SĐT Việt Nam (đổi +84/84 thành 0, xóa dấu chấm/gạch, kiểm tra đủ 10 số), tách riêng định dạng ngày DD/MM/YYYY và chuyển số tiền dạng chuỗi về kiểu số chuẩn.

### Bước 4: Kiểm định chất lượng (Data Quality Gate) và tách dòng lỗi
  - Áp dụng các luật kiểm tra schema (Pandera/Pydantic hoặc rule Polars): kiểm tra trùng khóa chính, giá trị âm bất hợp lệ, ngày tương lai vô lý.
  - Tách các dòng vi phạm sang file 'quarantine_errors.csv' kèm cột lý do lỗi để người phụ trách sửa tại nguồn, không làm hỏng luồng dữ liệu sạch.

### Bước 5: Đối soát tổng kiểm soát và xuất dữ liệu sạch
  - So sánh tổng số lượng và tổng tiền trước khi lọc dòng lỗi và tổng (dữ liệu sạch + dữ liệu quarantine) để đảm bảo không thất thoát 1 dòng nào.
  - Xuất file sạch (Parquet/CSV UTF-8) kèm báo cáo tóm tắt Data Profiling (số dòng nạp, tỷ lệ null, số dòng lỗi).

## 6. Công thức, Định mức & Quy tắc kiểm soát

- Phương trình bảo toàn dữ liệu: Count(Raw_Data_Rows) == Count(Clean_Rows) + Count(Quarantine_Rows) + Count(Intentional_Subtotals_Removed).
- Chuẩn hóa Unicode bắt buộc: Mọi chuỗi tiếng Việt phải đưa về NFC trước khi so sánh/join để tránh lỗi 2 chữ 'Hòa' nhìn giống nhau nhưng khác mã byte.
- Quy tắc giữ số 0 đầu: Mã SKU, SĐT, CCCD, Mã số thuế phải đọc dưới dạng String ngay từ bước parse file, không để Excel/Pandas tự ép thành số nguyên.

## 7. Lỗi thường gặp & Checklist nghiệm thu

### Lỗi thực tế cần tránh
- [!] Để Pandas/Excel tự đoán kiểu dữ liệu khiến số điện thoại hoặc mã SKU '00123' bị mất số 0 ở đầu.
- [!] Lẫn lộn ngày DD/MM/YYYY và MM/DD/YYYY (ví dụ ngày 04/05 hiểu nhầm thành 5 tháng 4 thay vì 4 tháng 5) mà không kiểm tra dải giá trị.
- [!] Gộp nhầm cả dòng 'Tổng cộng' ở cuối các sheet chi nhánh vào bảng dữ liệu làm doanh thu bị nhân đôi.

### Checklist đầu ra bắt buộc
- [ ] Bảng ánh xạ tên cột (Column Mapping Dictionary) cho các nguồn file lộn xộn.
- [ ] Script Python (Polars/Pandas) hoặc Power Query làm sạch tự động có xử lý Unicode NFC, SĐT, ngày tháng và tiền tệ.
- [ ] Cơ chế tách file Quarantine Errors kèm lý do lỗi rõ ràng cho từng dòng.
- [ ] Báo cáo đối soát tổng kiểm soát (Control Totals) chứng minh không mất mát dữ liệu.

## 8. Hướng dẫn Cài đặt & Cấu trúc Kho

### Cài đặt trực tiếp vào dự án / công cụ AI
```bash
git clone https://github.com/vbc-official/aia-messy-excel-csv-cleaner.git
```

- **Antigravity Plugin:** chép thư mục này vào `%USERPROFILE%\.gemini\config\plugins\aia-messy-excel-csv-cleaner` (Windows) hoặc `~/.gemini/config/plugins/aia-messy-excel-csv-cleaner` (macOS/Linux).
- **Standalone Skill (Antigravity / Claude Code / Codex / Cursor / Gemini CLI):** chép `skills/aia-messy-excel-csv-cleaner/` vào `.agents/skills/aia-messy-excel-csv-cleaner` hoặc `.claude/skills/aia-messy-excel-csv-cleaner`.

### Cấu trúc tệp trong Repository
```text
aia-messy-excel-csv-cleaner/
├── SKILL.md                              # Hướng dẫn chuẩn cho AI Agent (YAML + 6 mục)
├── skills/aia-messy-excel-csv-cleaner/SKILL.md         # Bản tương thích Plugin/Agents
├── plugin.json                           # Metadata Antigravity Plugin
├── README.md                             # Tài liệu hướng dẫn đầy đủ
└── assets/icon.svg
```

## Giấy phép

MIT License - Copyright (c) 2026 Vietnam Enterprise Community Development Co., Ltd. (VBC).
