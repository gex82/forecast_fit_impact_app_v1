from __future__ import annotations

from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[2]
DATA_ROOT = APP_ROOT / "data"
UPLOADS_DIR = DATA_ROOT / "uploads"
SYNTH_DIR = DATA_ROOT / "synth"

REQUIRED_TABLES = [
    "FACT_ACTUALS",
    "FACT_FORECASTS",
    "DIM_PRODUCT",
    "DIM_LOCATION",
]

OPTIONAL_TABLES = [
    "FACT_INVENTORY",
    "FACT_EXCEPTIONS",
    "FACT_TRANSITION",
    "DIM_TIME",
    "DIM_SEGMENT",
]

DEFAULT_CARRY_RATE = 0.2
DEFAULT_MARGIN_PCT = 0.35
DEFAULT_SLA_DAYS = 5

FORECAST_HORIZON_BUCKETS = {
    "1-4": (1, 4),
    "5-12": (5, 12),
    "13-26": (13, 26),
}

WAPE_TARGETS = {
    "1-4": 0.12,
    "5-12": 0.18,
    "13-26": 0.25,
}

WAPE_ALERTS = {
    "1-4": 0.18,
    "5-12": 0.25,
    "13-26": 0.35,
}

BIAS_THRESHOLDS = {
    "green": 0.03,
    "yellow": 0.08,
}

SLA_TARGETS = {
    "stockout_risk": 2,
    "demand_spike": 3,
    "inbound_delay": 5,
    "excess": 7,
}

CHART_COLORS = {
    "accent": "#A100FF",
    "success": "#00D26A",
    "warning": "#FFB800",
    "error": "#FF3366",
    "blue": "#3A86FF",
    "teal": "#00C2A8",
    "orange": "#FF7A00",
    "grey": "#B3B3B3",
}
