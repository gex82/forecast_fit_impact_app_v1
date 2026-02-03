import polars as pl

from src.utils.data_validator import get_validation_report


def test_missing_tables():
    tables = {
        "FACT_ACTUALS": pl.DataFrame({"date": [], "sku_id": [], "location_id": [], "quantity": []}),
        "FACT_FORECASTS": pl.DataFrame({
            "date": [],
            "target_date": [],
            "sku_id": [],
            "location_id": [],
            "horizon_weeks": [],
            "forecast_qty": [],
        }),
        "DIM_PRODUCT": pl.DataFrame({"sku_id": [], "sku_name": [], "category": []}),
    }
    report = get_validation_report(tables)
    assert "DIM_LOCATION" in report["missing_tables"]
