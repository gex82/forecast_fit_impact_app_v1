from datetime import date

import polars as pl

from src.analytics.speed_metrics import calculate_sla_compliance, calculate_signal_latency


def test_speed_metrics():
    df = pl.DataFrame({
        "signal_date": [date(2025, 1, 1), date(2025, 1, 2)],
        "created_date": [date(2025, 1, 2), date(2025, 1, 4)],
        "decision_date": [date(2025, 1, 3), date(2025, 1, 6)],
        "resolution_date": [date(2025, 1, 4), date(2025, 1, 9)],
        "sla_target_days": [3, 5],
    })
    assert calculate_signal_latency(df) == 1.5
    assert calculate_sla_compliance(df) == 1.0
