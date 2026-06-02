"""Report builder module - renders HTML and PDF reports from templates."""

import os
import shutil
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from jinja2 import Environment, FileSystemLoader, select_autoescape

from .chart_generator import ChartGenerator


class ReportBuilder:
    """Build HTML and PDF reports using Jinja2 templates."""

    def __init__(
        self,
        template_dir: str = "templates",
        output_dir: str = "output",
    ):
        self.template_dir = Path(template_dir)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.env = Environment(
            loader=FileSystemLoader(str(self.template_dir)),
            autoescape=select_autoescape(["html"]),
        )

        # Register custom filters
        self.env.filters["currency"] = lambda v: f"${v:,.2f}" if v else "$0.00"
        self.env.filters["number"] = lambda v: f"{v:,.0f}" if v else "0"
        self.env.filters["percent"] = lambda v: f"{v:.1f}%" if v else "0.0%"
        self.env.filters["change_arrow"] = self._change_arrow
        self.env.filters["change_class"] = self._change_class

    @staticmethod
    def _change_arrow(current, previous):
        """Return arrow indicator for change."""
        if previous is None or previous == 0:
            return "–"
        change = ((current - previous) / previous) * 100
        if change > 0:
            return f"▲ {change:.1f}%"
        elif change < 0:
            return f"▼ {abs(change):.1f}%"
        return "– 0.0%"

    @staticmethod
    def _change_class(current, previous, invert=False):
        """Return CSS class for change (positive/negative)."""
        if previous is None or previous == 0:
            return "neutral"
        change = current - previous
        if invert:
            change = -change
        if change > 0:
            return "positive"
        elif change < 0:
            return "negative"
        return "neutral"

    def render_html(
        self,
        template_name: str,
        context: Dict[str, Any],
        output_filename: Optional[str] = None,
    ) -> str:
        """Render an HTML report from a template."""
        template = self.env.get_template(template_name)

        # Add default context
        context.setdefault("generated_at", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        context.setdefault("generator_version", "1.0.0")

        html_content = template.render(**context)

        if output_filename is None:
            output_filename = template_name.replace(".html", "_report.html")

        output_path = self.output_dir / output_filename
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(html_content)

        return str(output_path)

    def render_pdf(
        self,
        html_path: str,
        output_filename: Optional[str] = None,
    ) -> str:
        """Convert HTML report to PDF using weasyprint."""
        html_path = Path(html_path)
        if not html_path.exists():
            raise FileNotFoundError(f"HTML file not found: {html_path}")

        if output_filename is None:
            output_filename = html_path.stem + ".pdf"

        output_path = self.output_dir / output_filename

        try:
            from weasyprint import HTML
            HTML(filename=str(html_path)).write_pdf(str(output_path))
        except ImportError:
            # Fallback: try wkhtmltopdf
            try:
                subprocess.run(
                    ["wkhtmltopdf", "--quiet", str(html_path), str(output_path)],
                    check=True, capture_output=True,
                )
            except (FileNotFoundError, subprocess.CalledProcessError) as e:
                raise RuntimeError(
                    "Neither weasyprint nor wkhtmltopdf is available. "
                    "Install one: pip install weasyprint"
                ) from e

        return str(output_path)

    def generate_report(
        self,
        template_name: str,
        context: Dict[str, Any],
        formats: List[str] = None,
        output_basename: Optional[str] = None,
    ) -> Dict[str, str]:
        """Generate report in specified formats. Returns dict of format -> filepath."""
        if formats is None:
            formats = ["html"]

        results = {}
        base = output_basename or template_name.replace(".html", "")

        # Always generate HTML first (needed for PDF)
        html_filename = f"{base}_report.html"
        html_path = self.render_html(template_name, context, html_filename)
        if "html" in formats:
            results["html"] = html_path

        if "pdf" in formats:
            pdf_filename = f"{base}_report.pdf"
            pdf_path = self.render_pdf(html_path, pdf_filename)
            results["pdf"] = pdf_path

        return results

    def list_templates(self) -> List[str]:
        """List available templates."""
        templates = []
        for f in self.template_dir.glob("*.html"):
            templates.append(f.name)
        return sorted(templates)
