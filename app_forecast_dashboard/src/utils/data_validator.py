from __future__ import annotations

from typing import Dict, List

import polars as pl

from .config import REQUIRED_TABLES
from .helpers import ensure_date_column

SCHEMA_CONTRACT = {
    "FACT_ACTUALS": {
        "required_columns": ["date", "sku_id", "location_id", "quantity"],
        "column_types": {
            "date": pl.Date,
            "sku_id": pl.Utf8,
            "location_id": pl.Utf8,
            "quantity": pl.Float64,
        },
    },
    "FACT_FORECASTS": {
        "required_columns": [
            "date",
            "target_date",
            "sku_id",
            "location_id",
            "horizon_weeks",
            "forecast_qty",
        ],
        "column_types": {
            "date": pl.Date,
            "target_date": pl.Date,
            "sku_id": pl.Utf8,
            "location_id": pl.Utf8,
            "horizon_weeks": pl.Int64,
            "forecast_qty": pl.Float64,
        },
    },
    "FACT_INVENTORY": {
        "required_columns": ["date", "sku_id", "location_id", "on_hand_qty"],
        "column_types": {
            "date": pl.Date,
            "sku_id": pl.Utf8,
            "location_id": pl.Utf8,
            "on_hand_qty": pl.Float64,
        },
    },
    "FACT_EXCEPTIONS": {
        "required_columns": ["exception_id", "created_date", "sku_id", "exception_type", "status"],
        "column_types": {
            "exception_id": pl.Utf8,
            "created_date": pl.Date,
            "sku_id": pl.Utf8,
            "exception_type": pl.Utf8,
            "status": pl.Utf8,
        },
    },
    "DIM_PRODUCT": {
        "required_columns": ["sku_id", "sku_name", "category"],
        "column_types": {
            "sku_id": pl.Utf8,
            "sku_name": pl.Utf8,
            "category": pl.Utf8,
        },
    },
    "DIM_LOCATION": {
        "required_columns": ["location_id", "location_name", "region"],
        "column_types": {
            "location_id": pl.Utf8,
            "location_name": pl.Utf8,
            "region": pl.Utf8,
        },
    },
    "DIM_TIME": {
        "required_columns": ["date"],
        "column_types": {"date": pl.Date},
    },
    "DIM_SEGMENT": {
        "required_columns": ["segment_id", "abc_class", "xyz_class"],
        "column_types": {
            "segment_id": pl.Utf8,
            "abc_class": pl.Utf8,
            "xyz_class": pl.Utf8,
        },
    },
    "FACT_TRANSITION": {
        "required_columns": ["sku_id", "transition_status"],
        "column_types": {
            "sku_id": pl.Utf8,
            "transition_status": pl.Utf8,
        },
    },
}

DATE_COLUMNS = {
    "FACT_ACTUALS": ["date"],
    "FACT_FORECASTS": ["date", "target_date"],
    "FACT_INVENTORY": ["date"],
    "FACT_EXCEPTIONS": [
        "created_date",
        "signal_date",
        "decision_date",
        "resolution_date",
    ],
    "DIM_TIME": ["date"],
    "FACT_TRANSITION": ["transition_start_date", "transition_end_date"],
}


def coerce_table(df: pl.DataFrame, table_name: str) -> pl.DataFrame:
    for col in DATE_COLUMNS.get(table_name, []):
        if col in df.columns:
            df = ensure_date_column(df, col)
    if table_name in SCHEMA_CONTRACT:
        for col, dtype in SCHEMA_CONTRACT[table_name]["column_types"].items():
            if col in df.columns:
                try:
                    df = df.with_columns(pl.col(col).cast(dtype, strict=False))
                except pl.ComputeError:
                    continue
    return df


def validate_table_presence(tables: Dict[str, pl.DataFrame]) -> List[str]:
    present = {name.upper() for name in tables}
    return [name for name in REQUIRED_TABLES if name not in present]


def validate_schema(df: pl.DataFrame, table_name: str) -> Dict[str, List[str]]:
    contract = SCHEMA_CONTRACT.get(table_name, {})
    required = contract.get("required_columns", [])
    missing_cols = [col for col in required if col not in df.columns]
    type_mismatches: List[str] = []
    null_violations: List[str] = []

    for col in required:
        if col in df.columns and df[col].null_count() > 0:
            null_violations.append(col)

    for col, dtype in contract.get("column_types", {}).items():
        if col in df.columns:
            if df[col].dtype != dtype:
                type_mismatches.append(f"{col}: {df[col].dtype} != {dtype}")

    return {
        "missing_columns": missing_cols,
        "type_mismatches": type_mismatches,
        "null_violations": null_violations,
    }


def validate_referential_integrity(tables: Dict[str, pl.DataFrame]) -> Dict[str, List[str]]:
    issues: Dict[str, List[str]] = {}
    if "DIM_PRODUCT" in tables:
        products = set(tables["DIM_PRODUCT"].get_column("sku_id").drop_nulls().to_list())
        for fact_name in ["FACT_ACTUALS", "FACT_FORECASTS", "FACT_INVENTORY", "FACT_EXCEPTIONS", "FACT_TRANSITION"]:
            if fact_name in tables and "sku_id" in tables[fact_name].columns:
                fact_skus = set(tables[fact_name].get_column("sku_id").drop_nulls().to_list())
                missing = sorted(fact_skus - products)
                if missing:
                    issues[f"{fact_name}.sku_id"] = missing[:20]
    if "DIM_LOCATION" in tables:
        locations = set(tables["DIM_LOCATION"].get_column("location_id").drop_nulls().to_list())
        for fact_name in ["FACT_ACTUALS", "FACT_FORECASTS", "FACT_INVENTORY", "FACT_EXCEPTIONS"]:
            if fact_name in tables and "location_id" in tables[fact_name].columns:
                fact_locs = set(tables[fact_name].get_column("location_id").drop_nulls().to_list())
                missing = sorted(fact_locs - locations)
                if missing:
                    issues[f"{fact_name}.location_id"] = missing[:20]
    return issues


def get_validation_report(tables: Dict[str, pl.DataFrame]) -> Dict[str, object]:
    missing_tables = validate_table_presence(tables)
    schema_issues = {}
    coerced_tables = {}

    for name, df in tables.items():
        coerced = coerce_table(df, name)
        coerced_tables[name] = coerced
        schema_issues[name] = validate_schema(coerced, name)

    ref_issues = validate_referential_integrity(coerced_tables)

    return {
        "missing_tables": missing_tables,
        "schema_issues": schema_issues,
        "referential_issues": ref_issues,
        "tables": coerced_tables,
    }
