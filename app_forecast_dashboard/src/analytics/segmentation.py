from __future__ import annotations

from typing import Optional

import polars as pl


def compute_abc_class(actuals: pl.DataFrame, config: dict | None = None) -> pl.DataFrame:
    if actuals.is_empty() or "sku_id" not in actuals.columns:
        return pl.DataFrame()
    metric_col = "revenue" if "revenue" in actuals.columns else "quantity"
    sku_totals = actuals.group_by("sku_id").agg(pl.col(metric_col).sum().alias("total"))
    sku_totals = sku_totals.sort("total", descending=True)
    seg_cfg = (config or {}).get("segmentation", {})
    a_rank_max = seg_cfg.get("a_rank_max")
    b_rank_max = seg_cfg.get("b_rank_max")
    if isinstance(a_rank_max, int) and isinstance(b_rank_max, int) and a_rank_max > 0 and b_rank_max > a_rank_max:
        sku_totals = sku_totals.with_row_index("rank")
        sku_totals = sku_totals.with_columns((pl.col("rank") + 1).alias("rank"))
        sku_totals = sku_totals.with_columns(
            pl.when(pl.col("rank") <= a_rank_max)
            .then(pl.lit("A"))
            .when(pl.col("rank") <= b_rank_max)
            .then(pl.lit("B"))
            .otherwise(pl.lit("C"))
            .alias("abc_class")
        )
    else:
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


def compute_xyz_class(actuals: pl.DataFrame, config: dict | None = None) -> pl.DataFrame:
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
    seg_cfg = (config or {}).get("segmentation", {})
    x_cov_max = seg_cfg.get("x_cov_max", 0.5)
    y_cov_max = seg_cfg.get("y_cov_max", 1.0)
    sku_stats = sku_stats.with_columns(
        pl.when(pl.col("cov") < float(x_cov_max))
        .then(pl.lit("X"))
        .when(pl.col("cov") <= float(y_cov_max))
        .then(pl.lit("Y"))
        .otherwise(pl.lit("Z"))
        .alias("xyz_class")
    )
    return sku_stats.select(["sku_id", "xyz_class"])


def assign_segments(actuals: pl.DataFrame, dim_product: Optional[pl.DataFrame] = None, config: dict | None = None) -> pl.DataFrame:
    abc = compute_abc_class(actuals, config)
    xyz = compute_xyz_class(actuals, config)
    if abc.is_empty() or xyz.is_empty():
        return pl.DataFrame()
    seg = abc.join(xyz, on="sku_id", how="inner").with_columns(
        (pl.col("abc_class") + pl.col("xyz_class")).alias("segment")
    )
    if dim_product is not None and "sku_id" in dim_product.columns:
        seg = dim_product.select(["sku_id"]).join(seg, on="sku_id", how="left")
    return seg
