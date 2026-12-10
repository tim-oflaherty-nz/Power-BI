"""Shared helpers for the synthetic sample data generators.

Every generator uses a fixed random seed, so rerunning a script produces
identical files. None of the generators read the original source data.
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

REPO_ROOT = Path(__file__).resolve().parents[2]


def rng(seed: int) -> np.random.Generator:
    return np.random.default_rng(seed)


def _cell_value(v):
    """Convert pandas and numpy values into types openpyxl writes cleanly."""
    if v is None:
        return None
    if isinstance(v, float) and np.isnan(v):
        return None
    if v is pd.NaT:
        return None
    if isinstance(v, pd.Timestamp):
        return v.to_pydatetime()
    if isinstance(v, np.generic):
        return v.item()
    return v


def write_xlsx_tables(path: Path, tables: list[tuple[str, str, pd.DataFrame]]) -> None:
    """Write each DataFrame to its own sheet as a named Excel table.

    tables: list of (sheet name, Excel table name, DataFrame).
    Power Query in the models navigates by table name, so the names must match.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    wb = Workbook()
    wb.remove(wb.active)
    for sheet_name, table_name, df in tables:
        ws = wb.create_sheet(sheet_name)
        ws.append(list(df.columns))
        for row in df.itertuples(index=False, name=None):
            ws.append([_cell_value(v) for v in row])
        for idx, col in enumerate(df.columns, start=1):
            letter = get_column_letter(idx)
            if pd.api.types.is_datetime64_any_dtype(df[col]):
                has_time = (df[col].dropna().dt.normalize() != df[col].dropna()).any()
                fmt = "yyyy-mm-dd hh:mm:ss" if has_time else "yyyy-mm-dd"
                for cell in ws[letter][1:]:
                    cell.number_format = fmt
            ws.column_dimensions[letter].width = max(12, min(45, len(str(col)) + 4))
        ref = f"A1:{get_column_letter(len(df.columns))}{len(df) + 1}"
        table = Table(displayName=table_name, ref=ref)
        table.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
        ws.add_table(table)
    wb.save(path)


def month_start(d: dt.date) -> dt.date:
    return d.replace(day=1)


def month_end(d: dt.date) -> dt.date:
    nxt = (d.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    return nxt - dt.timedelta(days=1)


def nz_financial_year(d: dt.date) -> str:
    """NZ public sector financial year runs 1 July to 30 June, e.g. 2023/24."""
    start = d.year if d.month >= 7 else d.year - 1
    return f"{start}/{str(start + 1)[-2:]}"


def fake_nhi(gen: np.random.Generator, n: int) -> list[str]:
    """Patient identifiers in a deliberately invalid format (two digits, four
    letters, digits) so they can never collide with a real NHI number."""
    letters = np.array(list("ABCDEFGHIJKLMNOPQRSTUVWXYZ"))
    out = []
    for _ in range(n):
        a = gen.integers(10, 100)
        b = "".join(gen.choice(letters, 4))
        c = gen.integers(100, 100000)
        out.append(f"{a}-{b}-{c}")
    return out
