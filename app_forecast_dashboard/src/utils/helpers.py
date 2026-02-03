from __future__ import annotations

from datetime import date, datetime
from typing import Any, Dict, Iterable, List, Optional

import polars as pl


def safe_div(numerator: float, denominator: float, default: float = 0.0) -> float:
    if denominator == 0 or denominator is None:
        return default
    return numerator / denominator


def to_date(value: Any) -> Optional[date]:
    if value is None:
        return None
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if isinstance(value, datetime):
        return value.date()
    try:
        return datetime.fromisoformat(str(value)).date()
    except ValueError:
        return None


def ensure_date_column(df: pl.DataFrame, column: str) -> pl.DataFrame:
    if column not in df.columns:
        return df
    dtype = df[column].dtype
    if dtype == pl.Date:
        return df
    if dtype == pl.Datetime:
        return df.with_columns(pl.col(column).cast(pl.Date).alias(column))
    return df.with_columns(pl.col(column).str.strptime(pl.Date, strict=False).alias(column))


def as_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def format_pct(value: float, digits: int = 1) -> str:
    return f"{value * 100:.{digits}f}%"


def format_currency(value: float, digits: int = 0) -> str:
    return f"${value:,.{digits}f}"


def format_days(value: float, digits: int = 1) -> str:
    return f"{value:.{digits}f} days"


def unique_sorted(values: Iterable[Any]) -> List[Any]:
    return sorted({v for v in values if v is not None})


def pl_safe_mean(series: pl.Series) -> float:
    if series.is_empty():
        return 0.0
    return series.mean()


def pl_safe_sum(series: pl.Series) -> float:
    if series.is_empty():
        return 0.0
    return series.sum()


def normalize_table_names(tables: Dict[str, pl.DataFrame]) -> Dict[str, pl.DataFrame]:
    normalized = {}
    for name, df in tables.items():
        normalized[name.strip().upper()] = df
    return normalized
