# 📊 Automated Report Generator

A professional Python CLI tool that transforms raw data (CSV, JSON, Excel) into polished PDF and HTML reports with auto-generated charts, email delivery, and scheduling support.

![Python 3.10+](https://img.shields.io/badge/Python-3.10+-blue.svg)
![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)

## Features

- **Multi-format data input** — CSV, JSON, and Excel (.xlsx) support via pandas
- **Professional HTML reports** — Jinja2-based templates with KPI cards, tables, and embedded charts
- **PDF export** — WeasyPrint-powered high-quality PDF generation
- **Auto chart generation** — Bar, grouped bar, line, pie charts, and KPI dashboards via matplotlib
- **Email delivery** — SMTP support with simulation mode for safe testing
- **Scheduling** — Cron expressions or fixed intervals for recurring reports
- **Extensible templates** — Add custom Jinja2 HTML templates for any report type
- **CLI interface** — Clean argparse-based CLI with `generate`, `schedule`, `inspect`, and `list-templates` commands

## Project Structure

```
report-generator/
├── cli.py                          # CLI entry point
├── report_generator/
│   ├── __init__.py
│   ├── data_loader.py              # CSV/JSON/Excel loading
│   ├── chart_generator.py          # matplotlib chart creation
│   ├── report_builder.py           # Jinja2 HTML rendering + PDF export
│   ├── email_sender.py             # SMTP email with simulation mode
│   └── scheduler.py                # Cron/interval scheduling
├── templates/
│   ├── sales_report.html           # Sales report template
│   └── metrics_report.html         # Business metrics template
├── sample_data/
│   ├── sales_data.csv              # Sample sales data (36 records)
│   ├── quarterly_metrics.json      # Sample KPI/department metrics
│   └── employee_survey.xlsx        # Sample Excel survey data
├── output/                         # Generated reports and charts
├── requirements.txt
└── README.md
```

## Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/report-generator.git
cd report-generator

# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Dependencies

| Package | Purpose |
|---------|---------|
| pandas | Data loading and manipulation |
| matplotlib | Chart/graph generation |
| Jinja2 | HTML template rendering |
| openpyxl | Excel file support |
| weasyprint | PDF generation from HTML |
| croniter | Cron expression parsing |

## Usage

### Generate a Report

```bash
# HTML report from CSV data
python cli.py generate --data sample_data/sales_data.csv --format html

# HTML + PDF from JSON metrics
python cli.py generate --data sample_data/quarterly_metrics.json --format html pdf

# Generate and email (simulation mode — no SMTP needed)
python cli.py generate --data sample_data/sales_data.csv \
    --format html pdf \
    --email team@company.com,boss@company.com
```

### Inspect Data

```bash
python cli.py inspect --data sample_data/sales_data.csv
```

Output:
```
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

### Schedule Reports

```bash
# Schedule weekly report (every Monday at 9 AM)
python cli.py schedule --data sample_data/sales_data.csv \
    --cron "0 9 * * 1" --daemon

# Schedule with immediate first run
python cli.py schedule --data sample_data/sales_data.csv \
    --interval 60 --run-now

# One-shot scheduled run (no daemon)
python cli.py schedule --data sample_data/sales_data.csv \
    --cron "0 9 * * 1" --run-now
```

### List Templates

```bash
python cli.py list-templates
```

## Report Templates

### Sales Report (`sales_report.html`)
- KPI summary cards (revenue, units, profit)
- Revenue by region bar chart
- Revenue trend line chart
- Product distribution pie chart
- Detailed sales breakdown table

### Metrics Report (`metrics_report.html`)
- KPI cards with change indicators
- KPI dashboard visualization
- Monthly revenue bar chart
- Department overview with budget utilization progress bars

### Creating Custom Templates

Add a new `.html` file to the `templates/` directory using Jinja2 syntax:

```html
<!DOCTYPE html>
<html>
<head><title>{{ title }}</title></head>
<body>
    <h1>{{ title }}</h1>
    <p>Generated: {{ generated_at }}</p>

    {% for chart in charts %}
    <img src="data:image/png;base64,{{ chart.base64 }}" alt="{{ chart.title }}">
    {% endfor %}

    <table>
        {% for row in table_data %}
        <tr>
            {% for col in table_columns %}
            <td>{{ row[col] }}</td>
            {% endfor %}
        </tr>
        {% endfor %}
    </table>
</body>
</html>
```

## Email Configuration

By default, emails run in **simulation mode** (no SMTP server needed). To send real emails:

```bash
# Set environment variables
export SMTP_USERNAME=your@gmail.com
export SMTP_PASSWORD=your-app-password

# Use --smtp-live flag
python cli.py generate --data data.csv --email recipient@company.com --smtp-live
```

Simulation mode logs all email details to `output/email_logs/` for verification.

## API Usage

```python
from report_generator.data_loader import DataLoader
from report_generator.chart_generator import ChartGenerator
from report_generator.report_builder import ReportBuilder
from report_generator.email_sender import EmailSender

# Load data
loader = DataLoader("sales_data.csv")
df = loader.load_as_dataframe()

# Generate charts
charts = ChartGenerator(output_dir="output/charts")
chart_path = charts.bar_chart(df, x="region", y="revenue", title="Revenue by Region")

# Build report
builder = ReportBuilder(template_dir="templates", output_dir="output")
results = builder.generate_report("sales_report.html", context={...}, formats=["html", "pdf"])

# Send via email
sender = EmailSender(simulate=True)
sender.send_report(to_emails=["team@co.com"], subject="Weekly Report", body="See attached.", attachments=[results["pdf"]])
```

## License

MIT
