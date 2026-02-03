from __future__ import annotations

from pathlib import Path
from typing import Dict, Tuple
import re

import pandas as pd
import polars as pl

from .config import SYNTH_DIR
from .helpers import normalize_table_names

SHEET_NAME_MAP = {
    "P1_DATA_FACT_ACTUALS": ("FACT_ACTUALS", 2),
    "P1_DATA_FACT_FORECAST_FINAL": ("FACT_FORECASTS", 3),
    "P1_DATA_FACT_FORECAST_VERS": ("FACT_FORECASTS", 1),
    "P1_DATA_FACT_INVENTORY": ("FACT_INVENTORY", 2),
    "P1_DATA_FACT_EXCEPTIONS": ("FACT_EXCEPTIONS", 2),
    "P1_DATA_FACT_ACTIONS": ("FACT_ACTIONS", 1),
    "P1_DATA_FACT_SIGNALS": ("FACT_SIGNALS", 1),
    "P1_DATA_FACT_SUPPLY_CONSTR": ("FACT_SUPPLY_CONSTR", 1),
    "P1_DATA_DIM_SKU": ("DIM_PRODUCT", 2),
    "P1_DATA_DIM_MARKET": ("DIM_LOCATION", 2),
    "P1_DATA_DIM_CHANNEL": ("DIM_CHANNEL", 1),
    "P1_DATA_DIM_HIER": ("DIM_HIER", 1),
}

COLUMN_RENAME_MAP = {
    "FACT_ACTUALS": {
        "Week_Start": "date",
        "SKU_ID": "sku_id",
        "Market_ID": "location_id",
        "Channel_ID": "channel",
        "Actual_Units": "quantity",
        "Actual_Revenue": "revenue",
        "Unit_Price": "unit_price",
        "Unit_Cost": "unit_cost",
        "Category": "category",
        "Subcategory": "subcategory",
        "Origin": "source_country",
    },
    "FACT_FORECASTS": {
        "Forecast_Issue_Week": "date",
        "Week_Start": "target_date",
        "Horizon_Wks": "horizon_weeks",
        "SKU_ID": "sku_id",
        "Market_ID": "location_id",
        "Channel_ID": "channel",
        "Fcst_Units": "forecast_qty",
        "Category": "category",
        "Subcategory": "subcategory",
        "Primary_Origin": "source_country",
        "LeadTime_Days": "lead_time_days",
    },
    "DIM_PRODUCT": {
        "SKU_ID": "sku_id",
        "SKU_Name": "sku_name",
        "Category": "category",
        "Subcategory": "subcategory",
        "Lifecycle": "lifecycle_stage",
        "Primary_Origin": "source_country",
        "Unit_Price": "unit_price",
        "Unit_Cost": "unit_cost",
        "Gross_Margin_Pct": "margin_pct",
        "LeadTime_Days": "lead_time_days",
    },
    "DIM_LOCATION": {
        "Market_ID": "location_id",
        "Market_Name": "location_name",
        "Strategic_Focus": "region",
    },
    "FACT_EXCEPTIONS": {
        "Exception_ID": "exception_id",
        "Week_Start": "created_date",
        "SKU_ID": "sku_id",
        "Market_ID": "location_id",
        "Channel_ID": "channel",
        "Exception_Type": "exception_type",
        "Status": "status",
        "Owner": "owner",
        "Signal_Timestamp": "signal_date",
        "Decision_Timestamp": "decision_date",
        "Execution_Timestamp": "resolution_date",
        "SLA_Met": "sla_met",
    },
}


def _map_table_name(raw_name: str) -> tuple[str, int]:
    name = raw_name.strip().upper()
    return SHEET_NAME_MAP.get(name, (name, 0))


def load_csv_folder(folder: Path, require_files: bool = False) -> Dict[str, pl.DataFrame]:
    tables: Dict[str, pl.DataFrame] = {}
    priorities: Dict[str, int] = {}
    if not folder.exists():
        if require_files:
            raise FileNotFoundError(f"No CSV files found in {folder}")
        return {}
    for csv_path in folder.glob("*.csv"):
        name, priority = _map_table_name(csv_path.stem)
        df = pl.read_csv(csv_path, try_parse_dates=True)
        existing_priority = priorities.get(name, -1)
        if priority >= existing_priority:
            tables[name] = df
            priorities[name] = priority
    if require_files and not tables:
        raise FileNotFoundError(f"No CSV files found in {folder}")
    return normalize_table_names(tables)


def _detect_header_row(df_preview: pd.DataFrame) -> int | None:
    for idx, row in df_preview.iterrows():
        values = [str(v).strip() for v in row.tolist() if pd.notna(v)]
        if len(values) < 3:
            continue
        if any(re.search(r"(id|week|date)", v, re.IGNORECASE) for v in values):
            return idx
    return None


def _read_excel_sheet(path: Path, sheet: str) -> pd.DataFrame:
    preview = pd.read_excel(path, sheet_name=sheet, header=None, nrows=12, engine="openpyxl")
    header_row = _detect_header_row(preview)
    if header_row is not None:
        return pd.read_excel(path, sheet_name=sheet, header=header_row, engine="openpyxl")
    return pd.read_excel(path, sheet_name=sheet, engine="openpyxl")


def load_excel_workbook(path: Path) -> Dict[str, pl.DataFrame]:
    xl = pd.read_excel(path, sheet_name=None, engine="openpyxl", nrows=0)
    tables: Dict[str, pl.DataFrame] = {}
    priorities: Dict[str, int] = {}
    for sheet in xl.keys():
        df = _read_excel_sheet(path, sheet)
        name, priority = _map_table_name(str(sheet))
        existing_priority = priorities.get(name, -1)
        if priority >= existing_priority:
            pl_df = pl.from_pandas(df)
            if name in COLUMN_RENAME_MAP:
                rename_map = {k: v for k, v in COLUMN_RENAME_MAP[name].items() if k in pl_df.columns}
                if rename_map:
                    pl_df = pl_df.rename(rename_map)
            if name == "DIM_LOCATION" and "region" not in pl_df.columns and "location_id" in pl_df.columns:
                pl_df = pl_df.with_columns(pl.col("location_id").alias("region"))
            tables[name] = pl_df
            priorities[name] = priority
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
