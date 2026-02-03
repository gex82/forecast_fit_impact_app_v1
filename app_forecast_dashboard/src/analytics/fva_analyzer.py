from __future__ import annotations

from typing import Dict, List

import polars as pl

from .fit_metrics import prepare_accuracy_frame, calculate_wape


def compute_fva(actuals: pl.DataFrame, forecasts: pl.DataFrame) -> Dict[str, float]:
    if "forecast_source" not in forecasts.columns:
        return {}
    sources = (
        forecasts.get_column("forecast_source").drop_nulls().unique().to_list()
        if not forecasts.is_empty()
        else []
    )
    if not sources:
        return {}

    order = ["naive", "statistical", "consensus", "final"]
    sources_sorted = [s for s in order if s in sources] + [s for s in sources if s not in order]
    results: Dict[str, float] = {}
    previous_wape = None

    for source in sources_sorted:
        df = prepare_accuracy_frame(actuals, forecasts, forecast_source=source)
        wape = calculate_wape(df)
        results[f"wape_{source}"] = wape
        if previous_wape is not None:
            results[f"fva_{source}"] = max(previous_wape - wape, 0.0)
        previous_wape = wape

    return results


def fva_contribution_table(metrics: Dict[str, float]) -> pl.DataFrame:
    rows: List[Dict[str, float]] = []
    for key, value in metrics.items():
        if key.startswith("fva_"):
            stage = key.replace("fva_", "")
            rows.append({"stage": stage, "fva": value})
    return pl.DataFrame(rows) if rows else pl.DataFrame()
