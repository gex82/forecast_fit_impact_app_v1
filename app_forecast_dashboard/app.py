from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Dict, List, Optional

import polars as pl
from flask import Flask, redirect, render_template, request, send_file, url_for
from werkzeug.utils import secure_filename

from src.analytics.fva_analyzer import compute_fva, fva_contribution_table
from src.analytics.fit_metrics import (
    actual_vs_forecast_timeseries,
    apply_filters,
    error_by_category,
    prepare_accuracy_frame,
    summarize_fit_metrics,
)
from src.analytics.impact_calculator import (
    calculate_total_error_cost,
    calculate_value_potential,
    impact_by_category,
)
from src.analytics.segmentation import assign_segments
from src.analytics.speed_metrics import (
    action_roi_scatter,
    calculate_decision_latency,
    calculate_execution_latency,
    calculate_signal_latency,
    calculate_sla_compliance,
    exception_volume_trend,
)
from src.analytics.transition_metrics import (
    calculate_china_dependence,
    calculate_lead_time_reduction,
    calculate_service_improvement,
    calculate_transition_cost,
    transition_status_counts,
)
from src.utils.config import FORECAST_HORIZON_BUCKETS, REQUIRED_TABLES, SYNTH_DIR, UPLOADS_DIR, WAPE_TARGETS
from src.utils.data_loader import describe_tables, load_csv_folder, load_data, load_synth_data
from src.utils.data_validator import get_validation_report
from src.utils.helpers import format_currency, format_pct, unique_sorted

app = Flask(__name__)
app.secret_key = "forecast-dashboard"


@dataclass
class AppState:
    tables: Dict[str, pl.DataFrame] = field(default_factory=dict)
    validation_report: Dict[str, object] = field(default_factory=dict)
    last_message: Optional[str] = None

    def has_data(self) -> bool:
        return bool(self.tables)


STATE = AppState()


DATA_DICTIONARY = [
    {"table": "FACT_ACTUALS", "field": "date", "type": "DATE", "description": "Period date"},
    {"table": "FACT_ACTUALS", "field": "sku_id", "type": "STRING", "description": "Product SKU"},
    {"table": "FACT_ACTUALS", "field": "location_id", "type": "STRING", "description": "Location identifier"},
    {"table": "FACT_ACTUALS", "field": "quantity", "type": "FLOAT", "description": "Units sold"},
    {"table": "FACT_FORECASTS", "field": "target_date", "type": "DATE", "description": "Forecast target period"},
    {"table": "FACT_FORECASTS", "field": "horizon_weeks", "type": "INT", "description": "Forecast horizon"},
    {"table": "FACT_FORECASTS", "field": "forecast_qty", "type": "FLOAT", "description": "Forecasted units"},
    {"table": "FACT_EXCEPTIONS", "field": "exception_type", "type": "STRING", "description": "Exception class"},
    {"table": "DIM_PRODUCT", "field": "category", "type": "STRING", "description": "Product category"},
    {"table": "DIM_LOCATION", "field": "region", "type": "STRING", "description": "Region"},
]


def _synth_available() -> bool:
    return SYNTH_DIR.exists() and any(SYNTH_DIR.glob("*.csv"))


def _load_tables(tables: Dict[str, pl.DataFrame]) -> None:
    report = get_validation_report(tables)
    STATE.tables = report.get("tables", {})
    STATE.validation_report = report


def _require_tables() -> bool:
    return all(name in STATE.tables for name in REQUIRED_TABLES)


@app.before_request
def _auto_load_synth() -> None:
    if not STATE.tables and _synth_available():
        try:
            _load_tables(load_synth_data())
        except Exception:
            pass


def _filter_options_fit(df: pl.DataFrame) -> Dict[str, List[str]]:
    return {
        "segment": unique_sorted(df.get_column("segment").to_list()) if "segment" in df.columns else [],
        "category": unique_sorted(df.get_column("category").to_list()) if "category" in df.columns else [],
        "region": unique_sorted(df.get_column("region").to_list()) if "region" in df.columns else [],
        "horizon": unique_sorted(df.get_column("horizon_weeks").to_list()) if "horizon_weeks" in df.columns else [],
    }


def _fit_chart_payload(df: pl.DataFrame) -> Dict[str, object]:
    payload = {}
    ts = actual_vs_forecast_timeseries(df)
    if not ts.is_empty():
        payload["actual_forecast"] = {
            "labels": [str(d) for d in ts.get_column("target_date").to_list()],
            "actual": ts.get_column("actual_qty").to_list(),
            "forecast": ts.get_column("forecast_qty").to_list(),
        }
    cat = error_by_category(df)
    if not cat.is_empty():
        payload["error_category"] = {
            "labels": cat.get_column("category").to_list(),
            "values": cat.get_column("wape").to_list(),
        }
    impact = impact_by_category(df)
    if not impact.is_empty():
        payload["impact_category"] = {
            "labels": impact.get_column("category").to_list(),
            "values": impact.get_column("total_cost").to_list(),
        }
    return payload


def _speed_filter_options(exceptions: pl.DataFrame) -> Dict[str, List[str]]:
    return {
        "exception_type": unique_sorted(exceptions.get_column("exception_type").to_list()) if "exception_type" in exceptions.columns else [],
        "channel": unique_sorted(exceptions.get_column("channel").to_list()) if "channel" in exceptions.columns else [],
        "scope": ["0-4", "4-8", "8+"],
    }


def _apply_speed_filters(exceptions: pl.DataFrame, filters: Dict[str, str]) -> pl.DataFrame:
    result = exceptions
    if filters.get("exception_type"):
        result = result.filter(pl.col("exception_type") == filters["exception_type"])
    if filters.get("channel") and "channel" in result.columns:
        result = result.filter(pl.col("channel") == filters["channel"])
    if filters.get("scope") and "created_date" in result.columns:
        today = pl.lit(date.today())
        diff_weeks = (today - pl.col("created_date")).dt.total_days() / 7
        if filters["scope"] == "0-4":
            result = result.filter(diff_weeks <= 4)
        elif filters["scope"] == "4-8":
            result = result.filter((diff_weeks > 4) & (diff_weeks <= 8))
        else:
            result = result.filter(diff_weeks > 8)
    return result


def _transition_filter_options(transition: pl.DataFrame) -> Dict[str, List[str]]:
    return {
        "cohort": ["Pre-transition", "Post-transition"],
        "scenario": ["Shock", "Stable", "Transition shift"],
        "status": unique_sorted(transition.get_column("transition_status").to_list()) if "transition_status" in transition.columns else [],
    }


@app.route("/")
def index():
    if STATE.has_data():
        return redirect(url_for("fit_impact"))
    return redirect(url_for("setup"))


@app.route("/setup", methods=["GET", "POST"])
def setup():
    upload_error = None
    upload_success = None

    if request.method == "POST":
        if request.form.get("load_synth") == "1":
            try:
                tables = load_synth_data()
                _load_tables(tables)
                upload_success = "Synthetic data loaded."
            except Exception as exc:
                upload_error = f"Synthetic data not found. Run scripts/generate_synth_data.py first. ({exc})"
        else:
            file = request.files.get("data_file")
            if not file or file.filename == "":
                upload_error = "Please select a file to upload."
            else:
                UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
                filename = secure_filename(file.filename)
                saved_path = UPLOADS_DIR / filename
                file.save(saved_path)
                try:
                    if saved_path.suffix.lower() == ".csv":
                        tables = load_csv_folder(UPLOADS_DIR)
                    else:
                        tables = load_data(saved_path)
                    _load_tables(tables)
                    upload_success = f"Loaded {filename}."
                except Exception as exc:
                    upload_error = f"Failed to load data: {exc}"

    report = STATE.validation_report or {}
    tables_info = []
    if STATE.tables:
        for name, (rows, cols) in describe_tables(STATE.tables).items():
            tables_info.append({"name": name, "rows": rows, "cols": cols})
    missing_tables = report.get("missing_tables")
    if not STATE.tables and missing_tables is None:
        missing_tables = REQUIRED_TABLES

    return render_template(
        "setup.html",
        title="Setup",
        active_page="setup",
        tables_info=tables_info,
        missing_tables=missing_tables or [],
        schema_issues=report.get("schema_issues", {}),
        referential_issues=report.get("referential_issues", {}),
        data_dictionary=DATA_DICTIONARY,
        upload_error=upload_error,
        upload_success=upload_success,
    )


@app.route("/fit-impact")
def fit_impact():
    if not _require_tables():
        return redirect(url_for("setup"))

    actuals = STATE.tables.get("FACT_ACTUALS", pl.DataFrame())
    forecasts = STATE.tables.get("FACT_FORECASTS", pl.DataFrame())
    dim_product = STATE.tables.get("DIM_PRODUCT", pl.DataFrame())
    dim_location = STATE.tables.get("DIM_LOCATION", pl.DataFrame())

    base_df = prepare_accuracy_frame(actuals, forecasts, dim_product, dim_location)
    segment_df = assign_segments(actuals, dim_product)
    if not segment_df.is_empty():
        base_df = base_df.join(segment_df, on="sku_id", how="left")

    filters = {
        "segment": request.args.get("segment", ""),
        "category": request.args.get("category", ""),
        "region": request.args.get("region", ""),
        "horizon": request.args.get("horizon", ""),
    }
    filtered = apply_filters(base_df, filters)

    metrics = summarize_fit_metrics(filtered)
    impact_cost = calculate_total_error_cost(filtered)

    horizon_bucket = None
    if filters.get("horizon"):
        for bucket, (low, high) in FORECAST_HORIZON_BUCKETS.items():
            if low <= int(filters["horizon"]) <= high:
                horizon_bucket = bucket
                break
    target_wape = WAPE_TARGETS.get(horizon_bucket or "1-4", 0.12)
    current_wape = metrics["wape"] or 0.0001
    target_cost = impact_cost * (target_wape / current_wape)
    value_potential = calculate_value_potential(impact_cost, target_cost)

    fva_metrics = compute_fva(actuals, forecasts)
    fva_table = fva_contribution_table(fva_metrics)

    chart_payload = _fit_chart_payload(filtered)
    if not fva_table.is_empty():
        chart_payload["fva"] = {
            "labels": fva_table.get_column("stage").to_list(),
            "values": fva_table.get_column("fva").to_list(),
        }

    top_rows = []
    if not filtered.is_empty():
        group_cols = ["sku_id"]
        if "region" in filtered.columns:
            group_cols.append("region")
        elif "location_id" in filtered.columns:
            group_cols.append("location_id")
        top_rows = (
            filtered.group_by(group_cols)
            .agg(
                pl.col("actual_qty").sum().alias("actual_qty"),
                pl.col("forecast_qty").sum().alias("forecast_qty"),
                pl.col("abs_error_qty").sum().alias("abs_error_qty"),
            )
            .sort("abs_error_qty", descending=True)
            .head(12)
            .to_dicts()
        )

    return render_template(
        "fit_impact.html",
        title="Fit & Impact",
        active_page="fit",
        filters=filters,
        filter_options=_filter_options_fit(base_df),
        metrics={
            "wape": format_pct(metrics["wape"], 1),
            "bias": format_pct(metrics["bias"], 1),
            "impact_cost": format_currency(impact_cost, 0),
            "value_potential": format_currency(value_potential, 0),
        },
        chart_data=chart_payload,
        top_rows=top_rows,
    )


@app.route("/speed")
def speed():
    if "FACT_EXCEPTIONS" not in STATE.tables:
        return redirect(url_for("setup"))

    exceptions = STATE.tables.get("FACT_EXCEPTIONS", pl.DataFrame())
    actuals = STATE.tables.get("FACT_ACTUALS", pl.DataFrame())
    forecasts = STATE.tables.get("FACT_FORECASTS", pl.DataFrame())
    filters = {
        "exception_type": request.args.get("exception_type", ""),
        "channel": request.args.get("channel", ""),
        "scope": request.args.get("scope", ""),
    }
    filtered = _apply_speed_filters(exceptions, filters)

    signal_latency = calculate_signal_latency(filtered)
    decision_latency = calculate_decision_latency(filtered)
    execution_latency = calculate_execution_latency(filtered)
    sla = calculate_sla_compliance(filtered)

    volume = exception_volume_trend(filtered)
    roi = action_roi_scatter(filtered)

    chart_payload = {
        "latency": {
            "labels": ["Signal", "Decision", "Execution"],
            "values": [signal_latency, decision_latency, execution_latency],
        }
    }
    if not volume.is_empty():
        chart_payload["exceptions"] = {
            "labels": [str(d) for d in volume.get_column("created_date").to_list()],
            "values": volume.get_column("exception_count").to_list(),
        }
    if not roi.is_empty():
        chart_payload["roi"] = {
            "values": [
                {"x": row["days_to_resolve"], "y": row["value"]}
                for row in roi.to_dicts()
                if row["days_to_resolve"] is not None
            ]
        }

    cov_values = []
    if not actuals.is_empty() and not forecasts.is_empty():
        acc_df = prepare_accuracy_frame(actuals, forecasts)
        if not acc_df.is_empty():
            wape_sku = (
                acc_df.group_by("sku_id")
                .agg(
                    pl.col("abs_error_qty").sum().alias("abs_error_qty"),
                    pl.col("actual_qty").sum().alias("actual_qty"),
                )
                .with_columns((pl.col("abs_error_qty") / pl.col("actual_qty")).alias("wape"))
            )
            cov_df = (
                actuals.group_by("sku_id")
                .agg(
                    pl.col("quantity").mean().alias("mean_qty"),
                    pl.col("quantity").std().alias("std_qty"),
                )
                .with_columns(
                    pl.when(pl.col("mean_qty") == 0)
                    .then(0.0)
                    .otherwise(pl.col("std_qty") / pl.col("mean_qty"))
                    .alias("cov")
                )
            )
            cov_join = wape_sku.join(cov_df.select(["sku_id", "cov"]), on="sku_id", how="inner")
            cov_values = [
                {"x": row["cov"], "y": row["wape"]}
                for row in cov_join.select(["cov", "wape"]).to_dicts()
                if row["cov"] is not None and row["wape"] is not None
            ]
    if cov_values:
        chart_payload["cov"] = {"values": cov_values}

    queue_rows = []
    if not filtered.is_empty():
        df = filtered.with_columns(
            (pl.col("resolution_date") - pl.col("created_date")).dt.total_days().alias("resolution_days")
        ).sort("created_date", descending=True)
        queue_rows = df.head(20).select(
            ["created_date", "sku_id", "exception_type", "status", "owner", "resolution_days"]
        ).to_dicts()

    return render_template(
        "speed.html",
        title="Speed",
        active_page="speed",
        filters=filters,
        filter_options=_speed_filter_options(exceptions),
        metrics={
            "signal_latency": f"{signal_latency:.1f}",
            "decision_latency": f"{decision_latency:.1f}",
            "execution_latency": f"{execution_latency:.1f}",
            "sla_compliance": format_pct(sla, 1),
        },
        chart_data=chart_payload,
        queue_rows=queue_rows,
    )


@app.route("/transition")
def transition():
    if "FACT_TRANSITION" not in STATE.tables:
        return redirect(url_for("setup"))

    transition_df = STATE.tables.get("FACT_TRANSITION", pl.DataFrame())
    dim_product = STATE.tables.get("DIM_PRODUCT", pl.DataFrame())

    metrics = {
        "china_dependence": format_pct(calculate_china_dependence(dim_product), 1),
        "lead_time_reduction": f"{calculate_lead_time_reduction(transition_df):.1f}",
        "transition_cost": format_currency(calculate_transition_cost(transition_df), 0),
        "service_improvement": format_pct(calculate_service_improvement(transition_df), 1),
    }

    status_counts = transition_status_counts(transition_df)
    chart_payload = {}
    if not status_counts.is_empty():
        chart_payload["status"] = {
            "labels": status_counts.get_column("transition_status").to_list(),
            "values": status_counts.get_column("count").to_list(),
        }
    if "pre_lead_time_days" in transition_df.columns and "post_lead_time_days" in transition_df.columns:
        chart_payload["leadtime"] = {
            "labels": ["Lead Time"],
            "pre": [transition_df.get_column("pre_lead_time_days").mean() or 0],
            "post": [transition_df.get_column("post_lead_time_days").mean() or 0],
        }
    chart_payload["value"] = {
        "labels": ["Value Potential"],
        "values": [float(transition_df.get_column("transition_cost").sum() or 0)],
    }

    return render_template(
        "transition.html",
        title="Transition",
        active_page="transition",
        filters={"cohort": "", "scenario": "", "status": ""},
        filter_options=_transition_filter_options(transition_df),
        metrics=metrics,
        chart_data=chart_payload,
    )


@app.route("/govern")
def govern():
    return render_template("govern.html", title="Governance", active_page="govern")


@app.route("/export/fit-impact")
def export_fit_impact():
    if not _require_tables():
        return redirect(url_for("setup"))
    actuals = STATE.tables.get("FACT_ACTUALS", pl.DataFrame())
    forecasts = STATE.tables.get("FACT_FORECASTS", pl.DataFrame())
    dim_product = STATE.tables.get("DIM_PRODUCT", pl.DataFrame())
    dim_location = STATE.tables.get("DIM_LOCATION", pl.DataFrame())
    base_df = prepare_accuracy_frame(actuals, forecasts, dim_product, dim_location)
    filtered = apply_filters(base_df, request.args)
    export_path = UPLOADS_DIR / "fit_impact_export.csv"
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    filtered.write_csv(export_path)
    return send_file(export_path, as_attachment=True)


@app.route("/export/speed")
def export_speed():
    if "FACT_EXCEPTIONS" not in STATE.tables:
        return redirect(url_for("setup"))
    exceptions = STATE.tables.get("FACT_EXCEPTIONS", pl.DataFrame())
    export_path = UPLOADS_DIR / "speed_export.csv"
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    exceptions.write_csv(export_path)
    return send_file(export_path, as_attachment=True)


@app.route("/export/transition")
def export_transition():
    if "FACT_TRANSITION" not in STATE.tables:
        return redirect(url_for("setup"))
    transition_df = STATE.tables.get("FACT_TRANSITION", pl.DataFrame())
    export_path = UPLOADS_DIR / "transition_export.csv"
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    transition_df.write_csv(export_path)
    return send_file(export_path, as_attachment=True)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5003, debug=True)
