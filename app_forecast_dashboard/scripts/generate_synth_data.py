import argparse
from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd


def build_dim_product(num_skus: int, rng: np.random.Generator) -> pd.DataFrame:
    categories = ["Drinkware", "Coolers", "Equipment"]
    subcategories = {
        "Drinkware": ["Bottles", "Tumblers", "Cups"],
        "Coolers": ["Hard", "Soft"],
        "Equipment": ["Bags", "Accessories"],
    }
    sku_ids = [f"SKU{str(i).zfill(4)}" for i in range(1, num_skus + 1)]
    cat_choices = rng.choice(categories, size=num_skus, p=[0.5, 0.3, 0.2])
    rows = []
    for sku_id, category in zip(sku_ids, cat_choices):
        sub = rng.choice(subcategories[category])
        unit_cost = rng.uniform(8, 60)
        unit_price = unit_cost * rng.uniform(1.6, 2.4)
        margin_pct = (unit_price - unit_cost) / unit_price
        rows.append(
            {
                "sku_id": sku_id,
                "sku_name": f"{category} {sku_id}",
                "category": category,
                "subcategory": sub,
                "lifecycle_stage": rng.choice(["new", "growth", "mature", "decline"], p=[0.15, 0.35, 0.4, 0.1]),
                "abc_class": None,
                "xyz_class": None,
                "unit_cost": round(unit_cost, 2),
                "unit_price": round(unit_price, 2),
                "margin_pct": round(margin_pct, 4),
                "source_country": rng.choice(["CN", "MX", "US"], p=[0.5, 0.3, 0.2]),
                "lead_time_days": int(rng.integers(15, 60)),
            }
        )
    return pd.DataFrame(rows)


def build_dim_location(rng: np.random.Generator) -> pd.DataFrame:
    regions = ["US-East", "US-West", "CA", "EMEA", "APAC"]
    rows = []
    for idx, region in enumerate(regions, start=1):
        rows.append(
            {
                "location_id": f"LOC{idx:02d}",
                "location_name": f"{region} Hub",
                "location_type": "Market",
                "region": region,
                "country": region.split("-")[0] if "-" in region else region,
                "timezone": "UTC",
                "is_nearshore": region in {"US-East", "US-West", "CA"},
            }
        )
    return pd.DataFrame(rows)


def build_dim_time(dates: pd.DatetimeIndex) -> pd.DataFrame:
    df = pd.DataFrame({"date": dates})
    df["week_id"] = df["date"].dt.isocalendar().week.astype(str)
    df["month_id"] = df["date"].dt.to_period("M").astype(str)
    df["quarter"] = "Q" + df["date"].dt.quarter.astype(str)
    df["fiscal_year"] = df["date"].dt.year
    df["is_peak_season"] = df["date"].dt.month.isin([5, 6, 7, 11, 12])
    return df


def build_dim_segment() -> pd.DataFrame:
    segments = [
        ("AX", "A", "X"),
        ("AY", "A", "Y"),
        ("AZ", "A", "Z"),
        ("BX", "B", "X"),
        ("BY", "B", "Y"),
        ("BZ", "B", "Z"),
        ("CX", "C", "X"),
        ("CY", "C", "Y"),
        ("CZ", "C", "Z"),
    ]
    rows = []
    for seg_id, abc, xyz in segments:
        rows.append(
            {
                "segment_id": seg_id,
                "abc_class": abc,
                "xyz_class": xyz,
                "description": f"{seg_id} segment",
                "forecast_method": "statistical",
                "safety_stock_method": "service_level",
                "review_frequency": "weekly",
            }
        )
    return pd.DataFrame(rows)


def build_actuals(dim_product: pd.DataFrame, dim_location: pd.DataFrame, dates: pd.DatetimeIndex, rng: np.random.Generator) -> pd.DataFrame:
    rows = []
    for _, prod in dim_product.iterrows():
        base = rng.uniform(40, 180)
        seasonality = np.sin(np.linspace(0, 2 * np.pi, len(dates)))
        for _, loc in dim_location.iterrows():
            loc_factor = rng.uniform(0.6, 1.3)
            noise = rng.normal(0, 10, size=len(dates))
            demand = np.maximum(0, base * loc_factor * (1 + 0.2 * seasonality) + noise)
            for dt, qty in zip(dates, demand):
                rows.append(
                    {
                        "date": dt.date(),
                        "sku_id": prod["sku_id"],
                        "location_id": loc["location_id"],
                        "channel": rng.choice(["DTC", "Wholesale", "Marketplace"], p=[0.4, 0.4, 0.2]),
                        "quantity": round(qty, 2),
                        "revenue": round(qty * prod["unit_price"], 2),
                    }
                )
    return pd.DataFrame(rows)


def build_forecasts(actuals: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    horizons = [1, 4, 8, 12]
    sources = ["statistical", "consensus", "final"]
    rows = []
    for horizon in horizons:
        horizon_days = horizon * 7
        for _, row in actuals.iterrows():
            error = rng.normal(0, 0.12)
            forecast_qty = max(0, row["quantity"] * (1 + error))
            rows.append(
                {
                    "date": row["date"] - timedelta(days=horizon_days),
                    "target_date": row["date"],
                    "sku_id": row["sku_id"],
                    "location_id": row["location_id"],
                    "horizon_weeks": horizon,
                    "forecast_qty": round(forecast_qty, 2),
                    "forecast_source": rng.choice(sources, p=[0.5, 0.3, 0.2]),
                    "override_flag": rng.choice([True, False], p=[0.2, 0.8]),
                    "confidence_level": round(rng.uniform(0.7, 0.95), 2),
                }
            )
    return pd.DataFrame(rows)


def build_inventory(actuals: pd.DataFrame, dim_product: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    rows = []
    sample = actuals.sample(n=min(5000, len(actuals)), random_state=42)
    product_lookup = dim_product.set_index("sku_id").to_dict("index")
    for _, row in sample.iterrows():
        prod = product_lookup[row["sku_id"]]
        on_hand = row["quantity"] * rng.uniform(1.2, 2.0)
        rows.append(
            {
                "date": row["date"],
                "sku_id": row["sku_id"],
                "location_id": row["location_id"],
                "on_hand_qty": round(on_hand, 2),
                "in_transit_qty": round(on_hand * rng.uniform(0.1, 0.3), 2),
                "safety_stock": round(on_hand * 0.5, 2),
                "reorder_point": round(on_hand * 0.4, 2),
                "days_of_supply": round(on_hand / max(row["quantity"], 1), 2),
                "unit_cost": prod["unit_cost"],
            }
        )
    return pd.DataFrame(rows)


def build_exceptions(actuals: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    exception_types = ["stockout_risk", "demand_spike", "inbound_delay", "excess"]
    rows = []
    sample = actuals.sample(n=min(1000, len(actuals)), random_state=7)
    for idx, row in sample.iterrows():
        created = pd.to_datetime(row["date"])
        signal = created - timedelta(days=int(rng.integers(0, 2)))
        decision = created + timedelta(days=int(rng.integers(0, 3)))
        resolution = decision + timedelta(days=int(rng.integers(1, 6)))
        rows.append(
            {
                "exception_id": f"EX{idx:05d}",
                "created_date": created.date(),
                "signal_date": signal.date(),
                "decision_date": decision.date(),
                "resolution_date": resolution.date(),
                "sku_id": row["sku_id"],
                "location_id": row["location_id"],
                "exception_type": rng.choice(exception_types, p=[0.35, 0.25, 0.2, 0.2]),
                "severity": rng.choice(["high", "medium", "low"], p=[0.2, 0.5, 0.3]),
                "recommended_action": rng.choice(["expedite", "reallocate", "hold"], p=[0.4, 0.4, 0.2]),
                "actual_action": rng.choice(["expedite", "reallocate", "hold"], p=[0.35, 0.45, 0.2]),
                "owner": rng.choice(["planner_a", "planner_b", "planner_c"]),
                "status": rng.choice(["resolved", "in_progress", "open"], p=[0.6, 0.25, 0.15]),
                "impact_value": round(float(rng.uniform(500, 5000)), 2),
                "sla_target_days": int(rng.choice([2, 3, 5, 7])),
            }
        )
    return pd.DataFrame(rows)


def build_transition(dim_product: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    sample = dim_product.sample(n=min(100, len(dim_product)), random_state=11)
    rows = []
    for _, row in sample.iterrows():
        pre_lt = int(rng.integers(30, 70))
        post_lt = max(10, pre_lt - int(rng.integers(5, 20)))
        rows.append(
            {
                "sku_id": row["sku_id"],
                "transition_status": rng.choice(["not_started", "in_progress", "completed"], p=[0.3, 0.4, 0.3]),
                "pre_source_country": "CN",
                "post_source_country": rng.choice(["MX", "US"], p=[0.7, 0.3]),
                "pre_lead_time_days": pre_lt,
                "post_lead_time_days": post_lt,
                "transition_start_date": (pd.Timestamp.today() - pd.Timedelta(days=180)).date(),
                "transition_end_date": (pd.Timestamp.today() + pd.Timedelta(days=90)).date(),
                "transition_cost": round(float(rng.uniform(10000, 60000)), 2),
                "pre_service_level": round(rng.uniform(0.85, 0.93), 2),
                "post_service_level": round(rng.uniform(0.9, 0.97), 2),
            }
        )
    return pd.DataFrame(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="data/synth", help="Output folder")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--skus", type=int, default=120)
    args = parser.parse_args()

    rng = np.random.default_rng(args.seed)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    dim_product = build_dim_product(args.skus, rng)
    dim_location = build_dim_location(rng)
    dates = pd.date_range(end=pd.Timestamp.today().normalize(), periods=52, freq="W")

    dim_time = build_dim_time(dates)
    dim_segment = build_dim_segment()

    actuals = build_actuals(dim_product, dim_location, dates, rng)
    forecasts = build_forecasts(actuals, rng)
    inventory = build_inventory(actuals, dim_product, rng)
    exceptions = build_exceptions(actuals, rng)
    transition = build_transition(dim_product, rng)

    dim_product.to_csv(out_dir / "DIM_PRODUCT.csv", index=False)
    dim_location.to_csv(out_dir / "DIM_LOCATION.csv", index=False)
    dim_time.to_csv(out_dir / "DIM_TIME.csv", index=False)
    dim_segment.to_csv(out_dir / "DIM_SEGMENT.csv", index=False)
    actuals.to_csv(out_dir / "FACT_ACTUALS.csv", index=False)
    forecasts.to_csv(out_dir / "FACT_FORECASTS.csv", index=False)
    inventory.to_csv(out_dir / "FACT_INVENTORY.csv", index=False)
    exceptions.to_csv(out_dir / "FACT_EXCEPTIONS.csv", index=False)
    transition.to_csv(out_dir / "FACT_TRANSITION.csv", index=False)

    print(f"Wrote synthetic data to {out_dir}")


if __name__ == "__main__":
    main()
