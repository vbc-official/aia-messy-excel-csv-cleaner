<#
.SYNOPSIS
PowerShell runner for standalone skill repository aia-messy-excel-csv-cleaner.
#>
[CmdletBinding()]
param(
    [ValidateSet('Info', 'Checklist', 'Template', 'Validate', 'InstallLocal')]
    [string]$Mode = 'Info',
    [string]$Path = '',
    [string]$TargetDir = '.agents/skills/aia-messy-excel-csv-cleaner'
)

$ErrorActionPreference = 'Stop'
$SkillId = '457'
$SkillSlug = 'aia-messy-excel-csv-cleaner'
$RepoUrl = 'https://github.com/vbc-official/aia-messy-excel-csv-cleaner.git'

$RequiredInputs = @(
    @{ Field = 'Tập file mẫu Excel/CSV đại diện'; Detail = 'Ít nhất 3-5 file thực tế từ các nguồn/chi nhánh khác nhau thể hiện đủ các kiểu lỗi định dạng.' },
    @{ Field = 'Lược đồ dữ liệu chuẩn đầu ra (Target Schema)'; Detail = 'Tên cột chuẩn snake_case, kiểu dữ liệu (String, Int64, Float64, Date YYYY-MM-DD), cột bắt buộc không được null.' },
    @{ Field = 'Quy tắc xử lý giá trị ngoại lệ'; Detail = 'Cách xử lý khi gặp SĐT sai độ dài, ngày tháng không hợp lệ hoặc dòng thiếu mã khách hàng (quarantine hay gán mặc định).' },
    @{ Field = 'Định dạng & Nơi lưu đầu ra'; Detail = 'Xuất ra Parquet/CSV sạch, Google Sheets hoặc nạp trực tiếp vào PostgreSQL/DuckDB.' }
)
$Checklist = @(
    'Bảng ánh xạ tên cột (Column Mapping Dictionary) cho các nguồn file lộn xộn.',
    'Script Python (Polars/Pandas) hoặc Power Query làm sạch tự động có xử lý Unicode NFC, SĐT, ngày tháng và tiền tệ.',
    'Cơ chế tách file Quarantine Errors kèm lý do lỗi rõ ràng cho từng dòng.',
    'Báo cáo đối soát tổng kiểm soát (Control Totals) chứng minh không mất mát dữ liệu.'
)

switch ($Mode) {
    'Info' {
        [PSCustomObject]@{
            Id = $SkillId
            Slug = $SkillSlug
            Title = 'Làm sạch, chuẩn hóa dữ liệu Excel/CSV lộn xộn quy mô lớn tự động'
            Category = 'AI Agent, Tự động hóa & BI Dữ liệu'
            RequiredInputs = $RequiredInputs.Count
            ChecklistItems = $Checklist.Count
            CloneCommand = "git clone $RepoUrl $TargetDir"
        } | Format-List
    }
    'Checklist' {
        for ($i = 0; $i -lt $Checklist.Count; $i++) {
            Write-Output ("{0}. [ ] {1}" -f ($i + 1), $Checklist[$i])
        }
    }
    'Template' {
        $outPath = if ($Path) { $Path } else { "$SkillSlug-input.json" }
        $tpl = [ordered]@{}
        foreach ($item in $RequiredInputs) { $tpl[$item.Field] = '' }
        $tpl | ConvertTo-Json -Depth 4 | Set-Content -Path $outPath -Encoding UTF8
        Write-Output "Created template at $outPath"
    }
    'Validate' {
        if (-not $Path -or -not (Test-Path $Path)) { throw "Provide an existing JSON file via -Path." }
        $payload = Get-Content -Path $Path -Raw -Encoding UTF8 | ConvertFrom-Json
        $missing = @()
        $present = @()
        foreach ($item in $RequiredInputs) {
            $f = $item.Field
            $val = $payload.$f
            if ($null -eq $val -or [string]::IsNullOrWhiteSpace([string]$val)) { $missing += $f } else { $present += $f }
        }
        [PSCustomObject]@{ Skill = $SkillSlug; Ready = ($missing.Count -eq 0); Present = $present; Missing = $missing } | ConvertTo-Json -Depth 4
        if ($missing.Count -gt 0) { exit 2 }
    }
    'InstallLocal' {
        git clone $RepoUrl $TargetDir
    }
}
