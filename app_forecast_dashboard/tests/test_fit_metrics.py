import polars as pl

from src.analytics.fit_metrics import calculate_bias, calculate_mape, calculate_wape


def test_fit_metrics_basic():
    df = pl.DataFrame({
        "actual_qty": [100, 200, 300],
        "forecast_qty": [110, 190, 310],
    }).with_columns(
        (pl.col("forecast_qty") - pl.col("actual_qty")).alias("error_qty"),
        (pl.col("forecast_qty") - pl.col("actual_qty")).abs().alias("abs_error_qty"),
    )

    wape = calculate_wape(df)
    mape = calculate_mape(df)
    bias = calculate_bias(df)

    assert round(wape, 4) == round((10 + 10 + 10) / 600, 4)
    assert round(mape, 4) == round(((10/100) + (10/200) + (10/300)) / 3, 4)
    assert round(bias, 4) == round((10 - 10 + 10) / 600, 4)
