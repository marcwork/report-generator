# Automated Report Generator — 실행 결과

## 프로젝트 상태: ✅ 완료

## 프로젝트 구조

```
report-generator/
├── cli.py                          # CLI 진입점 (argparse)
├── report_generator/
│   ├── __init__.py
│   ├── data_loader.py              # CSV/JSON/Excel 데이터 로딩
│   ├── chart_generator.py          # matplotlib 차트 생성
│   ├── report_builder.py           # Jinja2 HTML 렌더링 + WeasyPrint PDF
│   ├── email_sender.py             # SMTP 이메일 (시뮬레이션 모드 포함)
│   └── scheduler.py                # cron/interval 스케줄링
├── templates/
│   ├── sales_report.html           # 매출 보고서 템플릿
│   └── metrics_report.html         # 비즈니스 지표 템플릿
├── sample_data/
│   ├── sales_data.csv              # 36건 매출 데이터
│   ├── quarterly_metrics.json      # KPI/부서 지표
│   └── employee_survey.xlsx        # Excel 설문 데이터
├── output/                         # 생성된 보고서
├── requirements.txt
├── .gitignore
└── README.md
```

## 실행 테스트 결과

### 1. 데이터 검사 (inspect)

```
$ python cli.py inspect --data sample_data/sales_data.csv

📋 Data Inspection: sample_data/sales_data.csv
  Format: .csv
  Type: tabular
  Rows: 36
  Columns: 6
  Column Details:
    • date: datetime64[us]
    • region: str
    • product: str
    • units_sold: int64
    • revenue: float64
    • cost: float64
```

```
$ python cli.py inspect --data sample_data/employee_survey.xlsx

📋 Data Inspection: sample_data/employee_survey.xlsx
  Format: .xlsx
  Type: tabular
  Rows: 20
  Columns: 6
```

### 2. CSV → HTML + PDF 보고서 생성 (sales report)

```
$ python cli.py generate --data sample_data/sales_data.csv --format html pdf

📊 Loading data from: sample_data/sales_data.csv
📝 Using template: sales_report.html
🔨 Generating report in: html, pdf
  ✅ HTML: output/sales_report_report.html
  ✅ PDF: output/sales_report_report.pdf
```

**생성된 차트:**
- `revenue_by_region.png` — 지역별 매출 바 차트
- `revenue_over_time.png` — 시계열 매출 라인 차트
- `revenue_by_product_pie.png` — 제품별 매출 파이 차트

### 3. JSON → HTML + PDF 보고서 생성 (metrics report)

```
$ python cli.py generate --data sample_data/quarterly_metrics.json --format html pdf

📊 Loading data from: sample_data/quarterly_metrics.json
📝 Using template: metrics_report.html
🔨 Generating report in: html, pdf
  ✅ HTML: output/metrics_report_report.html
  ✅ PDF: output/metrics_report_report.pdf
```

**생성된 차트:**
- `kpi_dashboard.png` — KPI 대시보드 카드
- `monthly_revenue.png` — 월별 매출 바 차트
- `dept_budget.png` — 부서별 예산 사용률

### 4. 이메일 발송 테스트 (시뮬레이션)

```
$ python cli.py generate --data sample_data/sales_data.csv --format html \
    --email team@acme.com,boss@acme.com

  ✅ HTML: output/sales_report_report.html
  📧 Email: simulated → team@acme.com, boss@acme.com
```

시뮬레이션 로그 저장: `output/email_logs/email_sim_20260602_145603.txt`

### 5. 스케줄링 테스트

```
$ python cli.py schedule --data sample_data/sales_data.csv --cron "0 9 * * 1" --run-now

📅 Setting up scheduled report generation
  📋 Job: report_sales_data
  ⏰ Schedule: 0 9 * * 1
  🔜 Next run: 2026-06-08 09:00:00
▶ Running immediately...
  ✅ report_sales_data: success
```

### 6. 템플릿 목록

```
$ python cli.py list-templates

📄 Available Templates:
  • metrics_report.html
  • sales_report.html
```

## 생성된 산출물

| 파일 | 크기 | 설명 |
|------|------|------|
| `output/sales_report_report.html` | 190KB | 매출 HTML 보고서 (차트 임베디드) |
| `output/sales_report_report.pdf` | 150KB | 매출 PDF 보고서 |
| `output/metrics_report_report.html` | 158KB | 지표 HTML 보고서 (차트 임베디드) |
| `output/metrics_report_report.pdf` | 125KB | 지표 PDF 보고서 |
| `output/charts/` (6 files) | 250KB | 생성된 차트 이미지 |
| `output/email_logs/` | 1.5KB | 이메일 시뮬레이션 로그 |

## 구현된 기능 요약

| 기능 | 상태 | 설명 |
|------|------|------|
| CSV 데이터 입력 | ✅ | pandas, 날짜 자동 감지 |
| JSON 데이터 입력 | ✅ | 구조화된 JSON 파싱 |
| Excel 데이터 입력 | ✅ | openpyxl 기반 .xlsx 지원 |
| HTML 보고서 생성 | ✅ | Jinja2 템플릿, KPI 카드, 테이블 |
| PDF 보고서 생성 | ✅ | WeasyPrint HTML→PDF 변환 |
| 차트 자동 생성 | ✅ | bar, grouped bar, line, pie, KPI dashboard |
| 이메일 발송 | ✅ | SMTP + 시뮬레이션 모드 |
| 스케줄링 | ✅ | cron 표현식 + 고정 간격 |
| CLI 인터페이스 | ✅ | generate, schedule, inspect, list-templates |
| 템플릿 시스템 | ✅ | 확장 가능한 Jinja2 HTML 템플릿 |
| README.md | ✅ | 설치/사용법/API 문서 |

## 기술 스택

- Python 3.12
- pandas 3.0.3
- matplotlib 3.10.9
- Jinja2 3.1.6
- openpyxl 3.1.5
- WeasyPrint 68.1
- croniter 6.2.2
- argparse (stdlib)
