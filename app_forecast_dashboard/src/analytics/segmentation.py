from __future__ import annotations

from typing import Optional

import polars as pl


def compute_abc_class(actuals: pl.DataFrame) -> pl.DataFrame:
    if actuals.is_empty() or "sku_id" not in actuals.columns:
        return pl.DataFrame()
    metric_col = "revenue" if "revenue" in actuals.columns else "quantity"
    sku_totals = actuals.group_by("sku_id").agg(pl.col(metric_col).sum().alias("total"))
    sku_totals = sku_totals.sort("total", descending=True)
    total_sum = sku_totals.select(pl.col("total").sum()).item() or 0.0
    if total_sum == 0:
        return sku_totals.with_columns(pl.lit("C").alias("abc_class"))
    sku_totals = sku_totals.with_columns((pl.col("total").cum_sum() / total_sum).alias("cum_share"))
    sku_totals = sku_totals.with_columns(
        pl.when(pl.col("cum_share") <= 0.8)
        .then(pl.lit("A"))
        .when(pl.col("cum_share") <= 0.95)
        .then(pl.lit("B"))
        .otherwise(pl.lit("C"))
        .alias("abc_class")
    )
    return sku_totals.select(["sku_id", "abc_class"])


def compute_xyz_class(actuals: pl.DataFrame) -> pl.DataFrame:
    if actuals.is_empty() or "sku_id" not in actuals.columns:
        return pl.DataFrame()
    metric_col = "quantity"
    sku_stats = actuals.group_by("sku_id").agg(
        pl.col(metric_col).mean().alias("mean_qty"),
        pl.col(metric_col).std().alias("std_qty"),
    )
    sku_stats = sku_stats.with_columns(
        pl.when(pl.col("mean_qty") == 0)
        .then(0.0)
        .otherwise(pl.col("std_qty") / pl.col("mean_qty"))
        .alias("cov")
    )
    sku_stats = sku_stats.with_columns(
        pl.when(pl.col("cov") < 0.5)
        .then(pl.lit("X"))
        .when(pl.col("cov") <= 1.0)
        .then(pl.lit("Y"))
        .otherwise(pl.lit("Z"))
        .alias("xyz_class")
    )
    return sku_stats.select(["sku_id", "xyz_class"])


def assign_segments(actuals: pl.DataFrame, dim_product: Optional[pl.DataFrame] = None) -> pl.DataFrame:
    abc = compute_abc_class(actuals)
    xyz = compute_xyz_class(actuals)
    if abc.is_empty() or xyz.is_empty():
        return pl.DataFrame()
    seg = abc.join(xyz, on="sku_id", how="inner").with_columns(
        (pl.col("abc_class") + pl.col("xyz_class")).alias("segment")
    )
    if dim_product is not None and "sku_id" in dim_product.columns:
        seg = dim_product.select(["sku_id"]).join(seg, on="sku_id", how="left")
    return seg
