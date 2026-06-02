#!/usr/bin/env python3
"""
Automated Report Generator - CLI Interface

Generate professional PDF/HTML reports from CSV, JSON, or Excel data.

Usage:
    python cli.py generate --data sales_data.csv --template sales_report.html --format html pdf
    python cli.py generate --data metrics.json --template metrics_report.html --email user@example.com
    python cli.py schedule --data sales_data.csv --template sales_report.html --cron "0 9 * * 1"
    python cli.py list-templates
    python cli.py inspect --data sales_data.csv
"""

import argparse
import json
import logging
import os
import sys
from datetime import datetime
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from report_generator.data_loader import DataLoader
from report_generator.chart_generator import ChartGenerator
from report_generator.report_builder import ReportBuilder
from report_generator.email_sender import EmailSender
from report_generator.scheduler import ReportScheduler

import pandas as pd


def setup_logging(verbose: bool = False):
    """Configure logging."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def build_sales_report_context(data: pd.DataFrame, chart_gen: ChartGenerator) -> dict:
    """Build context for a sales report from tabular data."""
    charts = []

    # Compute aggregates
    total_revenue = data["revenue"].sum() if "revenue" in data.columns else 0
    total_units = data["units_sold"].sum() if "units_sold" in data.columns else 0
    total_cost = data["cost"].sum() if "cost" in data.columns else 0
    total_profit = total_revenue - total_cost

    kpis = [
        {"name": "Total Revenue", "value": total_revenue, "unit": "USD"},
        {"name": "Total Units Sold", "value": total_units, "unit": "count"},
        {"name": "Total Profit", "value": total_profit, "unit": "USD"},
    ]

    # Revenue by region
    if "region" in data.columns:
        region_rev = data.groupby("region")["revenue"].sum().reset_index()
        chart_path = chart_gen.bar_chart(
            region_rev, "region", "revenue",
            title="Revenue by Region", filename="revenue_by_region.png"
        )
        charts.append({
            "base64": chart_gen.to_base64(chart_path),
            "title": "Revenue by Region",
        })

    # Revenue over time
    if "date" in data.columns and "revenue" in data.columns:
        monthly = data.groupby("date")["revenue"].sum().reset_index()
        monthly = monthly.sort_values("date")
        monthly["date"] = monthly["date"].astype(str)
        chart_path = chart_gen.line_chart(
            monthly, "date", "revenue",
            title="Revenue Over Time", filename="revenue_over_time.png"
        )
        charts.append({
            "base64": chart_gen.to_base64(chart_path),
            "title": "Revenue Over Time",
        })

    # Revenue by product (pie)
    if "product" in data.columns:
        product_rev = data.groupby("product")["revenue"].sum().reset_index()
        chart_path = chart_gen.pie_chart(
            product_rev, "product", "revenue",
            title="Revenue Distribution by Product",
            filename="revenue_by_product_pie.png"
        )
        charts.append({
            "base64": chart_gen.to_base64(chart_path),
            "title": "Revenue by Product",
        })

    # Build table data
    if "region" in data.columns and "product" in data.columns:
        summary_table = (
            data.groupby(["region", "product"])
            .agg({"units_sold": "sum", "revenue": "sum", "cost": "sum"})
            .reset_index()
        )
        summary_table["profit"] = summary_table["revenue"] - summary_table["cost"]
        table_columns = ["region", "product", "units_sold", "revenue", "cost", "profit"]
        table_data = summary_table.to_dict(orient="records")
    else:
        table_columns = list(data.columns)
        table_data = data.head(50).to_dict(orient="records")

    return {
        "title": "Sales Performance Report",
        "period": _detect_period(data),
        "kpis": kpis,
        "charts": charts,
        "table_title": "Sales Breakdown",
        "table_columns": table_columns,
        "table_data": table_data,
        "summary": (
            f"This report covers {len(data)} records across "
            f"{data['region'].nunique() if 'region' in data.columns else 'N/A'} regions. "
            f"Total revenue: ${total_revenue:,.2f}, Total profit: ${total_profit:,.2f} "
            f"(margin: {total_profit/total_revenue*100:.1f}%)."
        ),
    }


def build_metrics_report_context(data: dict, chart_gen: ChartGenerator) -> dict:
    """Build context for a metrics report from JSON data."""
    charts = []

    # KPI dashboard chart
    metrics = data.get("metrics", [])
    if metrics:
        chart_path = chart_gen.kpi_dashboard(
            metrics, title="KPI Overview", filename="kpi_dashboard.png"
        )
        charts.append({
            "base64": chart_gen.to_base64(chart_path),
            "title": "KPI Dashboard",
        })

    # Monthly revenue chart
    monthly = data.get("monthly_revenue", [])
    if monthly:
        df = pd.DataFrame(monthly)
        chart_path = chart_gen.bar_chart(
            df, "month", "revenue",
            title="Monthly Revenue", filename="monthly_revenue.png",
            color="#7c3aed"
        )
        charts.append({
            "base64": chart_gen.to_base64(chart_path),
            "title": "Monthly Revenue",
        })

    # Department budget chart
    departments = data.get("departments", [])
    if departments:
        dept_df = pd.DataFrame(departments)
        chart_path = chart_gen.bar_chart(
            dept_df, "name", "budget_used",
            title="Department Budget Utilization (%)",
            filename="dept_budget.png",
            horizontal=True,
            color="#a78bfa"
        )
        charts.append({
            "base64": chart_gen.to_base64(chart_path),
            "title": "Budget Utilization",
        })

    return {
        "report_title": data.get("report_title", "Metrics Report"),
        "company": data.get("company", ""),
        "period": data.get("period", ""),
        "metrics": metrics,
        "charts": charts,
        "departments": departments,
        "monthly_revenue": monthly,
    }


def _detect_period(data: pd.DataFrame) -> str:
    """Auto-detect the reporting period from data."""
    for col in data.columns:
        if "date" in col.lower():
            try:
                dates = pd.to_datetime(data[col])
                return f"{dates.min().strftime('%b %Y')} – {dates.max().strftime('%b %Y')}"
            except Exception:
                pass
    return ""


def _detect_template(data_path: str) -> str:
    """Auto-detect the best template based on data format."""
    ext = Path(data_path).suffix.lower()
    if ext == ".json":
        return "metrics_report.html"
    return "sales_report.html"


def cmd_generate(args):
    """Generate a report."""
    project_root = Path(__file__).parent

    # Load data
    print(f"📊 Loading data from: {args.data}")
    loader = DataLoader(args.data)
    raw_data = loader.load()

    # Setup chart generator
    chart_dir = project_root / "output" / "charts"
    chart_gen = ChartGenerator(output_dir=str(chart_dir))

    # Determine template
    template = args.template or _detect_template(args.data)
    print(f"📝 Using template: {template}")

    # Build context based on data type
    if isinstance(raw_data, dict):
        context = build_metrics_report_context(raw_data, chart_gen)
    else:
        context = build_sales_report_context(raw_data, chart_gen)

    # Generate report
    formats = args.format or ["html"]
    template_dir = project_root / "templates"
    output_dir = project_root / "output"

    builder = ReportBuilder(
        template_dir=str(template_dir),
        output_dir=str(output_dir),
    )

    print(f"🔨 Generating report in: {', '.join(formats)}")
    results = builder.generate_report(template, context, formats=formats)

    for fmt, path in results.items():
        print(f"  ✅ {fmt.upper()}: {path}")

    # Email if requested
    if args.email:
        sender = EmailSender(simulate=not args.smtp_live)
        to_list = [e.strip() for e in args.email.split(",")]

        attachments = list(results.values())
        result = sender.send_report(
            to_emails=to_list,
            subject=f"Report: {context.get('title', context.get('report_title', 'Report'))}",
            body="Please find the attached report.",
            attachments=attachments,
        )
        print(f"  📧 Email: {result['status']} → {', '.join(to_list)}")

    return results


def cmd_schedule(args):
    """Schedule report generation."""
    print(f"📅 Setting up scheduled report generation")

    scheduler = ReportScheduler()

    def generate_job():
        """Job wrapper for scheduled generation."""
        return cmd_generate(args)

    job_info = scheduler.add_job(
        name=f"report_{Path(args.data).stem}",
        func=generate_job,
        cron_expr=args.cron,
        interval_minutes=args.interval,
    )

    print(f"  📋 Job: {job_info['name']}")
    print(f"  ⏰ Schedule: {job_info['schedule']}")
    print(f"  🔜 Next run: {job_info['next_run']}")

    if args.run_now:
        print("\n▶ Running immediately...")
        results = scheduler.run_once()
        for r in results:
            print(f"  {'✅' if r['status'] == 'success' else '❌'} {r['name']}: {r['status']}")

    if args.daemon:
        print("\n🔄 Starting scheduler daemon (Ctrl+C to stop)...")
        scheduler.start()
    else:
        print("\n💡 Use --daemon to keep scheduler running")

    return job_info


def cmd_inspect(args):
    """Inspect a data file."""
    loader = DataLoader(args.data)
    summary = loader.get_summary()

    print(f"\n📋 Data Inspection: {args.data}")
    print(f"  Format: {summary['format']}")
    print(f"  Type: {summary['type']}")

    if summary["type"] == "tabular":
        print(f"  Rows: {summary['rows']}")
        print(f"  Columns: {summary['columns']}")
        print(f"\n  Column Details:")
        for col, dtype in summary["dtypes"].items():
            print(f"    • {col}: {dtype}")
    else:
        print(f"  Top-level keys: {summary.get('top_level_keys', 'N/A')}")

    return summary


def cmd_list_templates(args):
    """List available templates."""
    project_root = Path(__file__).parent
    template_dir = project_root / "templates"
    builder = ReportBuilder(template_dir=str(template_dir))
    templates = builder.list_templates()

    print("\n📄 Available Templates:")
    for t in templates:
        print(f"  • {t}")

    return templates


def main():
    parser = argparse.ArgumentParser(
        prog="report-generator",
        description="🔧 Automated Report Generator — Generate professional reports from data",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s generate --data sales.csv --format html pdf
  %(prog)s generate --data metrics.json --email team@company.com
  %(prog)s schedule --data sales.csv --cron "0 9 * * 1" --daemon
  %(prog)s inspect --data data.xlsx
  %(prog)s list-templates
        """,
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose logging")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Generate command
    gen_parser = subparsers.add_parser("generate", help="Generate a report")
    gen_parser.add_argument("--data", "-d", required=True, help="Path to data file (CSV/JSON/Excel)")
    gen_parser.add_argument("--template", "-t", help="Template name (auto-detected if not specified)")
    gen_parser.add_argument("--format", "-f", nargs="+", default=["html"],
                           choices=["html", "pdf"], help="Output formats")
    gen_parser.add_argument("--email", "-e", help="Send report to email(s), comma-separated")
    gen_parser.add_argument("--smtp-live", action="store_true",
                           help="Actually send emails (default: simulation)")

    # Schedule command
    sched_parser = subparsers.add_parser("schedule", help="Schedule report generation")
    sched_parser.add_argument("--data", "-d", required=True, help="Path to data file")
    sched_parser.add_argument("--template", "-t", help="Template name")
    sched_parser.add_argument("--format", "-f", nargs="+", default=["html"], choices=["html", "pdf"])
    sched_parser.add_argument("--cron", help="Cron expression (e.g., '0 9 * * 1')")
    sched_parser.add_argument("--interval", type=int, help="Interval in minutes")
    sched_parser.add_argument("--email", "-e", help="Email recipients")
    sched_parser.add_argument("--smtp-live", action="store_true")
    sched_parser.add_argument("--run-now", action="store_true", help="Run immediately before scheduling")
    sched_parser.add_argument("--daemon", action="store_true", help="Keep running as daemon")

    # Inspect command
    inspect_parser = subparsers.add_parser("inspect", help="Inspect a data file")
    inspect_parser.add_argument("--data", "-d", required=True, help="Path to data file")

    # List templates command
    subparsers.add_parser("list-templates", help="List available report templates")

    args = parser.parse_args()
    setup_logging(args.verbose)

    if not args.command:
        parser.print_help()
        sys.exit(1)

    commands = {
        "generate": cmd_generate,
        "schedule": cmd_schedule,
        "inspect": cmd_inspect,
        "list-templates": cmd_list_templates,
    }

    try:
        commands[args.command](args)
    except Exception as e:
        logging.error(f"Error: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
