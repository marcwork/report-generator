"""Chart generation module using matplotlib."""

import base64
import io
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import matplotlib
matplotlib.use("Agg")  # Non-interactive backend
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd
import numpy as np


class ChartGenerator:
    """Generate charts from data using matplotlib."""

    # Professional color palette
    COLORS = [
        "#2563eb", "#dc2626", "#16a34a", "#ea580c", "#9333ea",
        "#0891b2", "#ca8a04", "#e11d48", "#4f46e5", "#059669",
    ]

    def __init__(self, output_dir: str = "output/charts", style: str = "seaborn-v0_8-whitegrid"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Apply style safely
        available = plt.style.available
        if style in available:
            plt.style.use(style)
        elif "seaborn-v0_8" in available:
            plt.style.use("seaborn-v0_8")

        plt.rcParams.update({
            "figure.figsize": (10, 6),
            "figure.dpi": 150,
            "font.size": 11,
            "axes.titlesize": 14,
            "axes.labelsize": 12,
        })

    def bar_chart(
        self,
        data: pd.DataFrame,
        x: str,
        y: str,
        title: str = "Bar Chart",
        filename: str = "bar_chart.png",
        color: Optional[str] = None,
        horizontal: bool = False,
    ) -> str:
        """Generate a bar chart."""
        fig, ax = plt.subplots()

        colors = color or self.COLORS[0]
        if horizontal:
            ax.barh(data[x].astype(str), data[y], color=colors, edgecolor="white", linewidth=0.5)
            ax.set_xlabel(y)
            ax.set_ylabel(x)
        else:
            ax.bar(data[x].astype(str), data[y], color=colors, edgecolor="white", linewidth=0.5)
            ax.set_xlabel(x)
            ax.set_ylabel(y)
            plt.xticks(rotation=45, ha="right")

        ax.set_title(title, fontweight="bold", pad=15)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

        plt.tight_layout()
        return self._save(fig, filename)

    def grouped_bar_chart(
        self,
        data: pd.DataFrame,
        x: str,
        y: str,
        group: str,
        title: str = "Grouped Bar Chart",
        filename: str = "grouped_bar.png",
    ) -> str:
        """Generate a grouped bar chart."""
        fig, ax = plt.subplots()

        groups = data[group].unique()
        x_vals = data[x].unique()
        n_groups = len(groups)
        bar_width = 0.8 / n_groups
        x_pos = np.arange(len(x_vals))

        for i, grp in enumerate(groups):
            mask = data[group] == grp
            vals = []
            for xv in x_vals:
                subset = data[(data[group] == grp) & (data[x] == xv)]
                vals.append(subset[y].sum() if len(subset) > 0 else 0)

            offset = (i - n_groups / 2 + 0.5) * bar_width
            ax.bar(x_pos + offset, vals, bar_width, label=grp,
                   color=self.COLORS[i % len(self.COLORS)], edgecolor="white", linewidth=0.5)

        ax.set_xlabel(x)
        ax.set_ylabel(y)
        ax.set_title(title, fontweight="bold", pad=15)
        ax.set_xticks(x_pos)
        ax.set_xticklabels([str(v) for v in x_vals], rotation=45, ha="right")
        ax.legend(frameon=True, fancybox=True, shadow=False)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

        plt.tight_layout()
        return self._save(fig, filename)

    def line_chart(
        self,
        data: pd.DataFrame,
        x: str,
        y: str,
        title: str = "Line Chart",
        filename: str = "line_chart.png",
        group: Optional[str] = None,
    ) -> str:
        """Generate a line chart, optionally grouped."""
        fig, ax = plt.subplots()

        if group:
            for i, grp in enumerate(data[group].unique()):
                subset = data[data[group] == grp].sort_values(x)
                ax.plot(subset[x], subset[y], marker="o", linewidth=2, markersize=5,
                        color=self.COLORS[i % len(self.COLORS)], label=grp)
            ax.legend(frameon=True, fancybox=True)
        else:
            sorted_data = data.sort_values(x)
            ax.plot(sorted_data[x], sorted_data[y], marker="o", linewidth=2,
                    markersize=5, color=self.COLORS[0])

        ax.set_xlabel(x)
        ax.set_ylabel(y)
        ax.set_title(title, fontweight="bold", pad=15)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        plt.xticks(rotation=45, ha="right")
        plt.tight_layout()
        return self._save(fig, filename)

    def pie_chart(
        self,
        data: pd.DataFrame,
        labels: str,
        values: str,
        title: str = "Pie Chart",
        filename: str = "pie_chart.png",
    ) -> str:
        """Generate a pie chart."""
        fig, ax = plt.subplots()

        colors = self.COLORS[:len(data)]
        wedges, texts, autotexts = ax.pie(
            data[values],
            labels=data[labels],
            autopct="%1.1f%%",
            colors=colors,
            startangle=90,
            wedgeprops={"edgecolor": "white", "linewidth": 2},
        )

        for autotext in autotexts:
            autotext.set_fontsize(10)
            autotext.set_fontweight("bold")

        ax.set_title(title, fontweight="bold", pad=20)
        plt.tight_layout()
        return self._save(fig, filename)

    def kpi_dashboard(
        self,
        metrics: List[Dict[str, Any]],
        title: str = "KPI Dashboard",
        filename: str = "kpi_dashboard.png",
    ) -> str:
        """Generate a KPI dashboard with metric cards."""
        n = len(metrics)
        cols = min(n, 3)
        rows = (n + cols - 1) // cols

        fig, axes = plt.subplots(rows, cols, figsize=(4 * cols, 3 * rows))
        fig.suptitle(title, fontsize=16, fontweight="bold", y=1.02)

        if rows == 1 and cols == 1:
            axes = np.array([axes])
        axes = axes.flatten() if hasattr(axes, 'flatten') else [axes]

        for i, metric in enumerate(metrics):
            ax = axes[i]
            ax.set_xlim(0, 1)
            ax.set_ylim(0, 1)
            ax.axis("off")

            name = metric.get("name", "Metric")
            value = metric.get("value", 0)
            previous = metric.get("previous", None)
            unit = metric.get("unit", "")

            # Format value
            if unit == "USD":
                display_val = f"${value:,.0f}"
            elif unit == "percent":
                display_val = f"{value:.1f}%"
            else:
                display_val = f"{value:,}"

            # Calculate change
            change_text = ""
            change_color = "#6b7280"
            if previous is not None and previous != 0:
                change = ((value - previous) / previous) * 100
                arrow = "▲" if change > 0 else "▼" if change < 0 else "–"
                change_color = "#16a34a" if change > 0 else "#dc2626" if change < 0 else "#6b7280"
                # Invert for metrics where lower is better
                if name.lower() in ("support tickets", "bugs", "churn rate"):
                    change_color = "#16a34a" if change < 0 else "#dc2626" if change > 0 else "#6b7280"
                change_text = f"{arrow} {abs(change):.1f}%"

            # Draw card background
            rect = plt.Rectangle((0.05, 0.05), 0.9, 0.9, transform=ax.transAxes,
                                  facecolor="#f8fafc", edgecolor="#e2e8f0",
                                  linewidth=1.5, clip_on=False, zorder=0)
            ax.add_patch(rect)

            ax.text(0.5, 0.75, name, transform=ax.transAxes,
                    ha="center", va="center", fontsize=11, color="#64748b")
            ax.text(0.5, 0.45, display_val, transform=ax.transAxes,
                    ha="center", va="center", fontsize=22, fontweight="bold", color="#1e293b")
            if change_text:
                ax.text(0.5, 0.18, change_text, transform=ax.transAxes,
                        ha="center", va="center", fontsize=12, color=change_color, fontweight="bold")

        # Hide unused axes
        for j in range(i + 1, len(axes)):
            axes[j].axis("off")

        plt.tight_layout()
        return self._save(fig, filename)

    def to_base64(self, filepath: str) -> str:
        """Convert a chart image to base64 for HTML embedding."""
        with open(filepath, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")

    def _save(self, fig: plt.Figure, filename: str) -> str:
        """Save figure and return path."""
        filepath = self.output_dir / filename
        fig.savefig(filepath, bbox_inches="tight", facecolor="white", edgecolor="none")
        plt.close(fig)
        return str(filepath)
