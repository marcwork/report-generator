"""Data loading module - supports CSV, JSON, and Excel formats."""

import json
import os
from pathlib import Path
from typing import Any, Dict, Optional, Union

import pandas as pd


class DataLoader:
    """Load data from CSV, JSON, or Excel files into pandas DataFrames or dicts."""

    SUPPORTED_EXTENSIONS = {".csv", ".json", ".xlsx", ".xls"}

    def __init__(self, file_path: str):
        self.file_path = Path(file_path)
        if not self.file_path.exists():
            raise FileNotFoundError(f"Data file not found: {file_path}")

        self.extension = self.file_path.suffix.lower()
        if self.extension not in self.SUPPORTED_EXTENSIONS:
            raise ValueError(
                f"Unsupported file format: {self.extension}. "
                f"Supported: {', '.join(self.SUPPORTED_EXTENSIONS)}"
            )

    def load(self) -> Union[pd.DataFrame, Dict[str, Any]]:
        """Load data from file. Returns DataFrame for tabular data, dict for JSON."""
        loaders = {
            ".csv": self._load_csv,
            ".json": self._load_json,
            ".xlsx": self._load_excel,
            ".xls": self._load_excel,
        }
        return loaders[self.extension]()

    def load_as_dataframe(self) -> pd.DataFrame:
        """Load data and ensure it's a DataFrame."""
        data = self.load()
        if isinstance(data, dict):
            # Try to convert structured JSON to DataFrame
            if "data" in data and isinstance(data["data"], list):
                return pd.DataFrame(data["data"])
            elif any(isinstance(v, list) for v in data.values()):
                # Find the first list value and convert
                for key, val in data.items():
                    if isinstance(val, list) and len(val) > 0 and isinstance(val[0], dict):
                        return pd.DataFrame(val)
            return pd.json_normalize(data)
        return data

    def load_as_dict(self) -> Dict[str, Any]:
        """Load data and ensure it's a dict."""
        data = self.load()
        if isinstance(data, pd.DataFrame):
            return {"data": data.to_dict(orient="records"), "columns": list(data.columns)}
        return data

    def _load_csv(self) -> pd.DataFrame:
        """Load CSV file."""
        df = pd.read_csv(self.file_path)
        # Auto-detect date columns
        for col in df.columns:
            if "date" in col.lower():
                try:
                    df[col] = pd.to_datetime(df[col])
                except (ValueError, TypeError):
                    pass
        return df

    def _load_json(self) -> Dict[str, Any]:
        """Load JSON file."""
        with open(self.file_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _load_excel(self) -> pd.DataFrame:
        """Load Excel file."""
        df = pd.read_excel(self.file_path, engine="openpyxl")
        return df

    def get_summary(self) -> Dict[str, Any]:
        """Get a summary of the loaded data."""
        data = self.load()
        summary = {
            "file": str(self.file_path),
            "format": self.extension,
        }

        if isinstance(data, pd.DataFrame):
            summary.update({
                "type": "tabular",
                "rows": len(data),
                "columns": len(data.columns),
                "column_names": list(data.columns),
                "dtypes": {col: str(dtype) for col, dtype in data.dtypes.items()},
            })
        else:
            summary.update({
                "type": "structured",
                "top_level_keys": list(data.keys()) if isinstance(data, dict) else None,
            })

        return summary
