#!/usr/bin/env bash
set -euo pipefail

SKILL_ID="457"
SKILL_SLUG="aia-messy-excel-csv-cleaner"
REPO_URL="https://github.com/vbc-official/aia-messy-excel-csv-cleaner.git"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

show_help() {
  cat <<EOF
Usage: bash scripts/quickstart.sh [--info | --inputs | --checklist | --template FILE | --validate FILE | --install DIR]
Skill: [${SKILL_ID}] ${SKILL_SLUG}
EOF
}

show_info() {
  printf 'Skill ID: %s\n' "${SKILL_ID}"
  printf 'Slug:     %s\n' "${SKILL_SLUG}"
  printf 'Repo:     %s\n' "${REPO_URL}"
}

show_inputs() {
  printf 'Required inputs for %s:\n' "${SKILL_SLUG}"
  printf '  - %s: %s\n' "Tập file mẫu Excel/CSV đại diện" "Ít nhất 3-5 file thực tế từ các nguồn/chi nhánh khác nhau thể hiện đủ các kiểu lỗi định dạng."
  printf '  - %s: %s\n' "Lược đồ dữ liệu chuẩn đầu ra (Target Schema)" "Tên cột chuẩn snake_case, kiểu dữ liệu (String, Int64, Float64, Date YYYY-MM-DD), cột bắt buộc không được null."
  printf '  - %s: %s\n' "Quy tắc xử lý giá trị ngoại lệ" "Cách xử lý khi gặp SĐT sai độ dài, ngày tháng không hợp lệ hoặc dòng thiếu mã khách hàng (quarantine hay gán mặc định)."
  printf '  - %s: %s\n' "Định dạng & Nơi lưu đầu ra" "Xuất ra Parquet/CSV sạch, Google Sheets hoặc nạp trực tiếp vào PostgreSQL/DuckDB."
}

show_checklist() {
  printf 'Verification checklist for %s:\n' "${SKILL_SLUG}"
  printf '%s\n' "1. [ ] Bảng ánh xạ tên cột (Column Mapping Dictionary) cho các nguồn file lộn xộn."
  printf '%s\n' "2. [ ] Script Python (Polars/Pandas) hoặc Power Query làm sạch tự động có xử lý Unicode NFC, SĐT, ngày tháng và tiền tệ."
  printf '%s\n' "3. [ ] Cơ chế tách file Quarantine Errors kèm lý do lỗi rõ ràng cho từng dòng."
  printf '%s\n' "4. [ ] Báo cáo đối soát tổng kiểm soát (Control Totals) chứng minh không mất mát dữ liệu."
}

MODE="${1:---info}"
case "${MODE}" in
  --help|-h) show_help ;;
  --info) show_info ;;
  --inputs) show_inputs ;;
  --checklist) show_checklist ;;
  --template)
    OUT_FILE="${2:-input-template.json}"
    if command -v python >/dev/null 2>&1; then python "${SCRIPT_DIR}/run_skill.py" --template "${OUT_FILE}"; else node "${SCRIPT_DIR}/validate_skill.js" --template "${OUT_FILE}"; fi
    ;;
  --validate)
    IN_FILE="${2:?Missing input JSON file path}"
    if command -v python >/dev/null 2>&1; then python "${SCRIPT_DIR}/run_skill.py" --validate "${IN_FILE}"; else node "${SCRIPT_DIR}/validate_skill.js" --validate "${IN_FILE}"; fi
    ;;
  --install)
    TARGET_DIR="${2:-.agents/skills/${SKILL_SLUG}}"
    git clone "${REPO_URL}" "${TARGET_DIR}"
    ;;
  *)
    show_help
    exit 1
    ;;
esac
