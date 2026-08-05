"""
Utility functions for the application.
"""

import csv
import json
import sqlite3
import os
from typing import List, Dict, Any, Optional
import openpyxl


def load_data_from_file(filepath: str) -> tuple:
    """
    Load data from various file formats.

    Returns:
        tuple: (data, filename, all_columns, categorical_cols, numeric_cols)
    """
    _, ext = os.path.splitext(filepath.lower())
    data = []

    if ext == ".csv":
        with open(filepath, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            data = list(reader)
    elif ext in (".json", ".txt"):
        with open(filepath, "r", encoding="utf-8") as f:
            loaded = json.load(f)
            if isinstance(loaded, list):
                data = loaded
            elif isinstance(loaded, dict) and "data" in loaded:
                data = loaded["data"]
    elif ext in (".xlsx", ".xlsm", ".xltx", ".xltm"):
        wb = openpyxl.load_workbook(filepath, read_only=True, data_only=True)
        ws = wb.active
        rows_iter = ws.iter_rows(values_only=True)
        headers = next(rows_iter)
        headers = [str(h).strip() if h is not None else f"Column{i}"
                   for i, h in enumerate(headers)]
        headers = [h for h in headers if h]

        for r in rows_iter:
            if any(x is not None for x in r):
                row_dict = {}
                for col_idx, h in enumerate(headers):
                    val = r[col_idx] if col_idx < len(r) else None
                    row_dict[h] = str(val) if val is not None else ""
                data.append(row_dict)
        wb.close()
    elif ext in (".db", ".sqlite", ".sqlite3"):
        conn = sqlite3.connect(filepath)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        if tables:
            table_name = tables[0][0]
            cursor.execute(f"SELECT * FROM {table_name}")
            cols = [d[0] for d in cursor.description]
            rows = cursor.fetchall()
            data = [dict(zip(cols, row)) for row in rows]
        conn.close()

    if not data:
        raise ValueError("No data found or unsupported format.")

    all_columns = list(data[0].keys())
    categorical_cols = []
    numeric_cols = []

    for col in all_columns:
        val = data[0][col]
        is_num = False
        try:
            if val is not None:
                float(str(val).replace(",", "").replace("$", "").strip())
                is_num = True
        except ValueError:
            pass

        if any(kw in col.lower() for kw in ["cases", "duration", "days", "count",
                                            "amount", "value", "score", "total",
                                            "id", "price", "quantity"]):
            is_num = True
        if any(kw in col.lower() for kw in ["date", "priority", "status", "stage",
                                            "name", "number"]):
            is_num = False

        if is_num:
            numeric_cols.append(col)
        else:
            categorical_cols.append(col)

    return data, os.path.basename(filepath), all_columns, categorical_cols, numeric_cols


def get_best_group_column(categorical_cols: List[str]) -> Optional[str]:
    """Find the best column for grouping/analysis."""
    if not categorical_cols:
        return None

    group_keywords = ["advocate", "attorney", "lawyer", "counsel", "name",
                      "team", "department", "region", "category", "type",
                      "status", "stage", "priority", "level"]

    scored_cols = []
    for col in categorical_cols:
        col_lower = col.lower()
        score = sum(1 for kw in group_keywords if kw in col_lower)
        scored_cols.append((score, col))

    scored_cols.sort(key=lambda x: x[0], reverse=True)
    return scored_cols[0][1] if scored_cols else categorical_cols[0]


def generate_dynamic_sheets(categorical_cols: List[str], numeric_cols: List[str]) -> List[str]:
    """Generate sheet names dynamically based on data columns."""
    sheets = ["Data Source"]
    if categorical_cols:
        for col in categorical_cols[:3]:
            sheets.append(f"{col} Analysis")

        if len(categorical_cols) > 0 and len(numeric_cols) > 0:
            if "Executive Summary" not in sheets:
                sheets.append("Executive Summary")

    if len(sheets) == 1:
        sheets.append("Overview")

    return sheets