from __future__ import annotations

from pathlib import Path
from typing import Dict, Tuple

import pandas as pd
import polars as pl

from .config import SYNTH_DIR
from .helpers import normalize_table_names


def load_csv_folder(folder: Path, require_files: bool = False) -> Dict[str, pl.DataFrame]:
    tables: Dict[str, pl.DataFrame] = {}
    if not folder.exists():
        if require_files:
            raise FileNotFoundError(f"No CSV files found in {folder}")
        return {}
    for csv_path in folder.glob("*.csv"):
        name = csv_path.stem.strip().upper()
        df = pl.read_csv(csv_path, try_parse_dates=True)
        tables[name] = df
    if require_files and not tables:
        raise FileNotFoundError(f"No CSV files found in {folder}")
    return normalize_table_names(tables)


def load_excel_workbook(path: Path) -> Dict[str, pl.DataFrame]:
    xl = pd.read_excel(path, sheet_name=None, engine="openpyxl")
    tables: Dict[str, pl.DataFrame] = {}
    for sheet, df in xl.items():
        name = str(sheet).strip().upper()
        tables[name] = pl.from_pandas(df)
    return normalize_table_names(tables)


def load_data(path: Path) -> Dict[str, pl.DataFrame]:
    if path.is_dir():
        return load_csv_folder(path)
    if path.suffix.lower() in {".xlsx", ".xls"}:
        return load_excel_workbook(path)
    raise ValueError(f"Unsupported data path: {path}")


def load_synth_data() -> Dict[str, pl.DataFrame]:
    return load_csv_folder(SYNTH_DIR, require_files=True)


def describe_tables(tables: Dict[str, pl.DataFrame]) -> Dict[str, Tuple[int, int]]:
    return {name: (df.height, df.width) for name, df in tables.items()}
