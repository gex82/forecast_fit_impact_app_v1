import polars as pl

from src.analytics.impact_calculator import calculate_over_forecast_cost, calculate_under_forecast_cost


def test_impact_costs():
    df = pl.DataFrame({
        "error_qty": [10, -5, 0],
        "unit_cost": [2.0, 2.0, 2.0],
        "unit_price": [5.0, 5.0, 5.0],
        "margin_pct": [0.4, 0.4, 0.4],
    })
    over_cost = calculate_over_forecast_cost(df, carry_rate=0.2)
    under_cost = calculate_under_forecast_cost(df)

    assert over_cost == 10 * 2.0 * 0.2
    assert under_cost == 5 * 5.0 * 0.4
