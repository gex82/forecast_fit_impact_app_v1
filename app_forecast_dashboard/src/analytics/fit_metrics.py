from __future__ import annotations

from typing import Dict, Optional

import polars as pl

from ..utils.helpers import pl_safe_sum, safe_div


def select_latest_forecast(forecasts: pl.DataFrame) -> pl.DataFrame:
    if "date" not in forecasts.columns:
        return forecasts
    sort_cols = ["sku_id", "location_id", "target_date", "horizon_weeks"]
    if "forecast_source" in forecasts.columns:
        sort_cols.append("forecast_source")
    return (
        forecasts.sort("date")
        .group_by(sort_cols)
        .agg(
            pl.col("forecast_qty").last().alias("forecast_qty"),
            pl.col("date").last().alias("forecast_date"),
        )
    )


def prepare_accuracy_frame(
    actuals: pl.DataFrame,
    forecasts: pl.DataFrame,
    dim_product: Optional[pl.DataFrame] = None,
    dim_location: Optional[pl.DataFrame] = None,
    horizon_weeks: Optional[int] = None,
    forecast_source: Optional[str] = None,
) -> pl.DataFrame:
    df_actuals = actuals.rename({"date": "target_date", "quantity": "actual_qty"})
    df_fcst = forecasts
    if horizon_weeks is not None and "horizon_weeks" in df_fcst.columns:
        df_fcst = df_fcst.filter(pl.col("horizon_weeks") == horizon_weeks)
    if forecast_source and "forecast_source" in df_fcst.columns:
        df_fcst = df_fcst.filter(pl.col("forecast_source") == forecast_source)

    df_fcst = select_latest_forecast(df_fcst)

    joined = df_actuals.join(
        df_fcst,
        on=["sku_id", "location_id", "target_date"],
        how="inner",
    )
    joined = joined.with_columns(
        (pl.col("forecast_qty") - pl.col("actual_qty")).alias("error_qty"),
        (pl.col("forecast_qty") - pl.col("actual_qty")).abs().alias("abs_error_qty"),
    )

    if dim_product is not None and "sku_id" in dim_product.columns:
        prod_cols = [c for c in dim_product.columns if c not in joined.columns]
        joined = joined.join(dim_product.select(["sku_id"] + prod_cols), on="sku_id", how="left")
    if dim_location is not None and "location_id" in dim_location.columns:
        loc_cols = [c for c in dim_location.columns if c not in joined.columns]
        joined = joined.join(dim_location.select(["location_id"] + loc_cols), on="location_id", how="left")

    return joined


def apply_filters(df: pl.DataFrame, filters: Dict[str, str]) -> pl.DataFrame:
    result = df
    if filters.get("segment") and "segment" in df.columns:
        result = result.filter(pl.col("segment") == filters["segment"])
    if filters.get("category") and "category" in df.columns:
        result = result.filter(pl.col("category") == filters["category"])
    if filters.get("region") and "region" in df.columns:
        result = result.filter(pl.col("region") == filters["region"])
    if filters.get("horizon") and "horizon_weeks" in df.columns:
        try:
            h = int(filters["horizon"])
            result = result.filter(pl.col("horizon_weeks") == h)
        except ValueError:
            pass
    return result


def calculate_wape(df: pl.DataFrame) -> float:
    return safe_div(pl_safe_sum(df.get_column("abs_error_qty")), pl_safe_sum(df.get_column("actual_qty")))


def calculate_mape(df: pl.DataFrame) -> float:
    if df.is_empty():
        return 0.0
    mape_df = df.filter(pl.col("actual_qty") != 0)
    if mape_df.is_empty():
        return 0.0
    return mape_df.select((pl.col("abs_error_qty") / pl.col("actual_qty")).mean()).item()


def calculate_bias(df: pl.DataFrame) -> float:
    return safe_div(pl_safe_sum(df.get_column("error_qty")), pl_safe_sum(df.get_column("actual_qty")))


def calculate_rmse(df: pl.DataFrame) -> float:
    if df.is_empty():
        return 0.0
    return df.select((pl.col("error_qty") ** 2).mean().sqrt()).item()


def summarize_fit_metrics(df: pl.DataFrame) -> Dict[str, float]:
    return {
        "wape": calculate_wape(df),
        "mape": calculate_mape(df),
        "bias": calculate_bias(df),
        "rmse": calculate_rmse(df),
    }


def actual_vs_forecast_timeseries(df: pl.DataFrame) -> pl.DataFrame:
    if "target_date" not in df.columns:
        return pl.DataFrame()
    return (
        df.group_by("target_date")
        .agg(
            pl.col("actual_qty").sum().alias("actual_qty"),
            pl.col("forecast_qty").sum().alias("forecast_qty"),
        )
        .sort("target_date")
    )


def error_by_category(df: pl.DataFrame) -> pl.DataFrame:
    if "category" not in df.columns:
        return pl.DataFrame()
    return (
        df.group_by("category")
        .agg(
            pl.col("abs_error_qty").sum().alias("abs_error_qty"),
            pl.col("actual_qty").sum().alias("actual_qty"),
        )
        .with_columns(
            (pl.col("abs_error_qty") / pl.col("actual_qty")).alias("wape")
        )
        .sort("wape", descending=True)
    )
