from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Dict, List, Optional

import polars as pl
from flask import Flask, jsonify, redirect, render_template, request, send_file, url_for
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
from src.utils.config_manager import (
    get_active_scenario_id,
    load_active_config,
    load_default_config,
    merge_config,
    save_active_config,
    set_active_scenario,
    validate_config,
)
from src.utils.data_loader import describe_tables, load_csv_folder, load_data, load_synth_data
from src.utils.data_validator import get_validation_report
from src.utils.helpers import format_currency, format_days, format_pct, unique_sorted
from src.utils.scenario_manager import create_scenario, delete_scenario, get_scenario, list_scenarios, update_scenario
from src.utils.data_request_tracker import add_request, delete_request, list_requests, update_request
from src.utils.assumption_manager import add_assumption, delete_assumption, list_assumptions, update_assumption

app = Flask(__name__)
app.secret_key = "forecast-dashboard"


@dataclass
class AppState:
    tables: Dict[str, pl.DataFrame] = field(default_factory=dict)
    validation_report: Dict[str, object] = field(default_factory=dict)
    last_message: Optional[str] = None
    config: Dict[str, object] = field(default_factory=dict)
    active_scenario: Optional[Dict[str, object]] = None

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
    if not STATE.config:
        _load_config_state()


@app.context_processor
def _inject_globals():
    return {
        "active_scenario": STATE.active_scenario,
        "active_config": STATE.config,
    }


def _load_config_state() -> None:
    base = load_active_config()
    scenario_id = get_active_scenario_id()
    active = None
    if scenario_id:
        scenario = get_scenario(scenario_id)
        if scenario and scenario.get("parameters"):
            base = merge_config(base, scenario["parameters"])
            active = scenario
    STATE.config = base
    STATE.active_scenario = active


def _filter_options_fit(df: pl.DataFrame) -> Dict[str, List[str]]:
    return {
        "segment": unique_sorted(df.get_column("segment").to_list()) if "segment" in df.columns else [],
        "category": unique_sorted(df.get_column("category").to_list()) if "category" in df.columns else [],
        "region": unique_sorted(df.get_column("region").to_list()) if "region" in df.columns else [],
        "horizon": unique_sorted(df.get_column("horizon_weeks").to_list()) if "horizon_weeks" in df.columns else [],
    }


def _fit_chart_payload(df: pl.DataFrame, config: Dict[str, object] | None = None) -> Dict[str, object]:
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
    impact = impact_by_category(df, config=config)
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


CONFIG_FIELDS = {
    "evaluation": {
        "eval_start_week": str,
        "eval_end_week": str,
        "selected_horizon_weeks": int,
        "include_channels": str,
        "include_markets": str,
        "currency": str,
    },
    "targets": {
        "target_wape": float,
        "target_bias_abs": float,
        "target_cov": float,
        "target_signal_latency_hours": float,
        "target_decision_latency_hours": float,
        "target_execution_latency_hours": float,
        "target_sla_met_pct": float,
        "target_leadtime_fit_pct": float,
    },
    "impact": {
        "carrying_cost_pct_week": float,
        "markdown_cost_pct": float,
        "lost_margin_multiplier": float,
        "expedite_premium_pct": float,
        "service_lost_sales_factor": float,
        "impact_threshold_pct_revenue": float,
    },
    "segmentation": {
        "a_rank_max": int,
        "b_rank_max": int,
        "x_cov_max": float,
        "y_cov_max": float,
    },
    "weights": {
        "performance": float,
        "financial_impact": float,
        "speed": float,
        "capability_fit": float,
    },
}

PARAMETER_MAP = {
    "eval_start_week": ("evaluation", "eval_start_week"),
    "eval_end_week": ("evaluation", "eval_end_week"),
    "selected_horizon_weeks": ("evaluation", "selected_horizon_weeks"),
    "include_channels": ("evaluation", "include_channels"),
    "include_markets": ("evaluation", "include_markets"),
    "currency": ("evaluation", "currency"),
    "target_wape": ("targets", "target_wape"),
    "target_bias_abs": ("targets", "target_bias_abs"),
    "target_cov": ("targets", "target_cov"),
    "target_signal_latency_hours": ("targets", "target_signal_latency_hours"),
    "target_decision_latency_hours": ("targets", "target_decision_latency_hours"),
    "target_execution_latency_hours": ("targets", "target_execution_latency_hours"),
    "target_sla_met_pct": ("targets", "target_sla_met_pct"),
    "target_leadtime_fit_pct": ("targets", "target_leadtime_fit_pct"),
    "carrying_cost_pct_week": ("impact", "carrying_cost_pct_week"),
    "markdown_cost_pct": ("impact", "markdown_cost_pct"),
    "lost_margin_multiplier": ("impact", "lost_margin_multiplier"),
    "expedite_premium_pct": ("impact", "expedite_premium_pct"),
    "service_lost_sales_factor": ("impact", "service_lost_sales_factor"),
    "impact_threshold_pct_revenue": ("impact", "impact_threshold_pct_revenue"),
    "a_rank_max": ("segmentation", "a_rank_max"),
    "b_rank_max": ("segmentation", "b_rank_max"),
    "x_cov_max": ("segmentation", "x_cov_max"),
    "y_cov_max": ("segmentation", "y_cov_max"),
    "weight_performance": ("weights", "performance"),
    "weight_financial_impact": ("weights", "financial_impact"),
    "weight_speed": ("weights", "speed"),
    "weight_capability_fit": ("weights", "capability_fit"),
}

EXCEL_LABEL_MAP = {
    "eval start week": "eval_start_week",
    "eval end week": "eval_end_week",
    "selected horizon wks": "selected_horizon_weeks",
    "include channels": "include_channels",
    "include markets": "include_markets",
    "currency": "currency",
    "target wape units": "target_wape",
    "target bias abs bias": "target_bias_abs",
    "target volatility cov": "target_cov",
    "target signal latency hrs": "target_signal_latency_hours",
    "target decision latency hrs": "target_decision_latency_hours",
    "target execution latency hrs": "target_execution_latency_hours",
    "target sla met": "target_sla_met_pct",
    "target leadtime fit": "target_leadtime_fit_pct",
    "carrying cost week of unit cost": "carrying_cost_pct_week",
    "markdown cost of price for excess": "markdown_cost_pct",
    "lost margin multiplier stockout": "lost_margin_multiplier",
    "expedite premium of unit cost": "expedite_premium_pct",
    "service lost sales factor if stockout": "service_lost_sales_factor",
    "impact threshold of revenue": "impact_threshold_pct_revenue",
    "a rank max top n skus": "a_rank_max",
    "b rank max next n skus": "b_rank_max",
    "x cov max": "x_cov_max",
    "y cov max": "y_cov_max",
    "weight performance": "weight_performance",
    "weight financial impact": "weight_financial_impact",
    "weight speed s oe": "weight_speed",
    "weight capability fit checklist": "weight_capability_fit",
}


def _normalize_key(value: str) -> str:
    normalized = re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()
    return re.sub(r"\s+", " ", normalized)


def _apply_param_overrides(base: Dict[str, object], overrides: Dict[str, str]) -> Dict[str, object]:
    updated = json.loads(json.dumps(base))
    for key, value in overrides.items():
        key = EXCEL_LABEL_MAP.get(_normalize_key(key), key)
        if key not in PARAMETER_MAP:
            continue
        section, field = PARAMETER_MAP[key]
        cast = CONFIG_FIELDS[section][field]
        if value == "":
            parsed = None
        else:
            try:
                if cast is int:
                    parsed = int(float(value))
                elif cast is float:
                    parsed = float(value)
                else:
                    parsed = str(value)
            except ValueError:
                parsed = value
        updated.setdefault(section, {})[field] = parsed
    return updated


def _parse_config_form(form: dict) -> Dict[str, object]:
    config: Dict[str, object] = {}
    for section, fields in CONFIG_FIELDS.items():
        section_data: Dict[str, object] = {}
        for field, cast in fields.items():
            raw = form.get(f"{section}.{field}")
            if raw is None or raw == "":
                section_data[field] = None
                continue
            try:
                if cast is int:
                    section_data[field] = int(float(raw))
                elif cast is float:
                    section_data[field] = float(raw)
                else:
                    section_data[field] = str(raw)
            except ValueError:
                section_data[field] = raw
        config[section] = section_data
    return config


def _apply_eval_filters(df: pl.DataFrame, config: Dict[str, object]) -> pl.DataFrame:
    eval_cfg = (config or {}).get("evaluation", {}) if isinstance(config, dict) else {}
    result = df
    start = eval_cfg.get("eval_start_week")
    end = eval_cfg.get("eval_end_week")
    if start and end and "target_date" in result.columns:
        start_lit = pl.lit(start).str.strptime(pl.Date, strict=False)
        end_lit = pl.lit(end).str.strptime(pl.Date, strict=False)
        result = result.filter((pl.col("target_date") >= start_lit) & (pl.col("target_date") <= end_lit))
    horizon = eval_cfg.get("selected_horizon_weeks")
    if horizon and "horizon_weeks" in result.columns:
        candidate = result.filter(pl.col("horizon_weeks") == int(horizon))
        if not candidate.is_empty():
            result = candidate
    channels = eval_cfg.get("include_channels")
    if channels and channels != "ALL" and "channel" in result.columns:
        result = result.filter(pl.col("channel") == channels)
    markets = eval_cfg.get("include_markets")
    if markets and markets != "ALL":
        if "region" in result.columns:
            result = result.filter(pl.col("region") == markets)
        elif "location_id" in result.columns:
            result = result.filter(pl.col("location_id") == markets)
    return result


def _normalize_pct(value: object) -> float:
    try:
        val = float(value)
    except (TypeError, ValueError):
        return 0.0
    return val / 100 if val > 1.5 else val


def _apply_assumption_params(base: Dict[str, object], params: Dict[str, object]) -> Dict[str, object]:
    updated = json.loads(json.dumps(base))
    assumptions = updated.setdefault("assumptions", {})
    if params.get("demand_adjustment_pct") not in (None, ""):
        assumptions["demand_adjustment_pct"] = _normalize_pct(params.get("demand_adjustment_pct"))
    if params.get("cost_adjustment_pct") not in (None, ""):
        assumptions["cost_adjustment_pct"] = _normalize_pct(params.get("cost_adjustment_pct"))
    if params.get("lead_time_override_days") not in (None, ""):
        try:
            assumptions["lead_time_override_days"] = float(params.get("lead_time_override_days"))
        except (TypeError, ValueError):
            pass
    if params.get("service_level_target_pct") not in (None, ""):
        assumptions["service_level_target_pct"] = _normalize_pct(params.get("service_level_target_pct"))
        updated.setdefault("targets", {})["target_sla_met_pct"] = assumptions["service_level_target_pct"]
    return updated


def _apply_assumptions_to_data(
    config: Dict[str, object],
    actuals: pl.DataFrame,
    forecasts: pl.DataFrame,
    dim_product: pl.DataFrame,
    transition: pl.DataFrame,
) -> tuple[pl.DataFrame, pl.DataFrame, pl.DataFrame, pl.DataFrame]:
    assumptions = (config or {}).get("assumptions", {}) if isinstance(config, dict) else {}
    demand_adj = float(assumptions.get("demand_adjustment_pct") or 0.0)
    cost_adj = float(assumptions.get("cost_adjustment_pct") or 0.0)
    lead_override = assumptions.get("lead_time_override_days")

    if demand_adj:
        factor = 1 + demand_adj
        if "quantity" in actuals.columns:
            actuals = actuals.with_columns((pl.col("quantity") * factor).alias("quantity"))
        if "revenue" in actuals.columns:
            actuals = actuals.with_columns((pl.col("revenue") * factor).alias("revenue"))
        if "forecast_qty" in forecasts.columns:
            forecasts = forecasts.with_columns((pl.col("forecast_qty") * factor).alias("forecast_qty"))

    if cost_adj:
        factor = 1 + cost_adj
        if "unit_cost" in dim_product.columns:
            dim_product = dim_product.with_columns((pl.col("unit_cost") * factor).alias("unit_cost"))
        if "unit_price" in dim_product.columns:
            dim_product = dim_product.with_columns((pl.col("unit_price") * factor).alias("unit_price"))

    if lead_override is not None and "post_lead_time_days" in transition.columns:
        try:
            delta = float(lead_override)
            transition = transition.with_columns(
                (pl.col("post_lead_time_days") + delta).clip_min(1).alias("post_lead_time_days")
            )
        except (TypeError, ValueError):
            pass

    return actuals, forecasts, dim_product, transition


def _config_for_option(option_id: str | None) -> tuple[Dict[str, object], str]:
    if option_id == "default":
        return load_default_config(), "Default Config"
    if option_id == "active" or option_id is None:
        label = "Active Config"
        if STATE.active_scenario:
            label = f"Active: {STATE.active_scenario.get('name', 'Scenario')}"
        return STATE.config or load_active_config(), label
    scenario = get_scenario(option_id)
    if scenario and scenario.get("parameters"):
        base = load_default_config()
        return merge_config(base, scenario["parameters"]), scenario.get("name", option_id)
    return load_default_config(), "Default Config"


def _compute_summary(config: Dict[str, object]) -> Dict[str, Dict[str, str]]:
    actuals = STATE.tables.get("FACT_ACTUALS", pl.DataFrame())
    forecasts = STATE.tables.get("FACT_FORECASTS", pl.DataFrame())
    dim_product = STATE.tables.get("DIM_PRODUCT", pl.DataFrame())
    dim_location = STATE.tables.get("DIM_LOCATION", pl.DataFrame())
    transition_df = STATE.tables.get("FACT_TRANSITION", pl.DataFrame())
    exceptions = STATE.tables.get("FACT_EXCEPTIONS", pl.DataFrame())

    actuals, forecasts, dim_product, transition_df = _apply_assumptions_to_data(
        config, actuals, forecasts, dim_product, transition_df
    )

    base_df = prepare_accuracy_frame(actuals, forecasts, dim_product, dim_location)
    base_df = _apply_eval_filters(base_df, config)
    segment_df = assign_segments(actuals, dim_product, config)
    if not segment_df.is_empty():
        base_df = base_df.join(segment_df, on="sku_id", how="left")

    metrics = summarize_fit_metrics(base_df) if not base_df.is_empty() else {"wape": 0, "bias": 0}
    impact_cost = calculate_total_error_cost(base_df, config=config) if not base_df.is_empty() else 0.0

    eval_cfg = (config or {}).get("evaluation", {})
    horizon = eval_cfg.get("selected_horizon_weeks")
    horizon_bucket = None
    if horizon:
        for bucket, (low, high) in FORECAST_HORIZON_BUCKETS.items():
            if low <= int(horizon) <= high:
                horizon_bucket = bucket
                break
    target_wape = (config.get("targets", {}) or {}).get("target_wape")
    if target_wape is None:
        target_wape = WAPE_TARGETS.get(horizon_bucket or "1-4", 0.12)
    current_wape = metrics.get("wape") or 0.0001
    target_cost = impact_cost * (target_wape / current_wape)
    value_potential = calculate_value_potential(impact_cost, target_cost)

    speed_filters = {
        "exception_type": "",
        "channel": str(eval_cfg.get("include_channels")) if eval_cfg.get("include_channels") not in (None, "ALL") else "",
        "scope": "",
    }
    speed_df = _apply_speed_filters(exceptions, speed_filters) if not exceptions.is_empty() else exceptions
    start = eval_cfg.get("eval_start_week")
    end = eval_cfg.get("eval_end_week")
    if start and end and "created_date" in speed_df.columns:
        start_lit = pl.lit(start).str.strptime(pl.Date, strict=False)
        end_lit = pl.lit(end).str.strptime(pl.Date, strict=False)
        speed_df = speed_df.filter((pl.col("created_date") >= start_lit) & (pl.col("created_date") <= end_lit))

    signal_latency = calculate_signal_latency(speed_df) if not speed_df.is_empty() else 0.0
    decision_latency = calculate_decision_latency(speed_df) if not speed_df.is_empty() else 0.0
    execution_latency = calculate_execution_latency(speed_df) if not speed_df.is_empty() else 0.0
    sla = calculate_sla_compliance(speed_df, config=config) if not speed_df.is_empty() else 0.0

    transition_metrics = {
        "china_dependence": format_pct(calculate_china_dependence(dim_product), 1) if not dim_product.is_empty() else format_pct(0.0, 1),
        "lead_time_reduction": f"{calculate_lead_time_reduction(transition_df):.1f}" if not transition_df.is_empty() else "0.0",
        "transition_cost": format_currency(calculate_transition_cost(transition_df), 0) if not transition_df.is_empty() else format_currency(0.0, 0),
        "service_improvement": format_pct(calculate_service_improvement(transition_df), 1) if not transition_df.is_empty() else format_pct(0.0, 1),
    }

    return {
        "fit": {
            "wape": format_pct(metrics.get("wape", 0.0), 1),
            "bias": format_pct(metrics.get("bias", 0.0), 1),
            "impact_cost": format_currency(impact_cost, 0),
            "value_potential": format_currency(value_potential, 0),
        },
        "speed": {
            "signal_latency": format_days(signal_latency, 1),
            "decision_latency": format_days(decision_latency, 1),
            "execution_latency": format_days(execution_latency, 1),
            "sla_compliance": format_pct(sla, 1),
        },
        "transition": transition_metrics,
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


@app.route("/config", methods=["GET", "POST"])
def config():
    message = None
    errors: List[str] = []
    current_config = STATE.config or load_active_config()

    if request.method == "POST":
        action = request.form.get("action")
        if request.form.get("load_scenario"):
            scenario_id = request.form.get("scenario_id")
            if scenario_id:
                set_active_scenario(scenario_id)
                _load_config_state()
                message = "Scenario loaded."
            return render_template(
                "config.html",
                title="Configuration",
                active_page="config",
                config=STATE.config,
                scenarios=list_scenarios(),
                message=message,
                errors=errors,
            )
        if action == "reset":
            current_config = load_default_config()
            save_active_config(current_config)
            set_active_scenario(None)
            message = "Configuration reset to defaults."
        elif action == "upload":
            file = request.files.get("config_file")
            if not file or file.filename == "":
                errors.append("Please select a config file to upload.")
            else:
                try:
                    if file.filename.lower().endswith(".json"):
                        uploaded = json.load(file)
                    else:
                        content = file.read().decode("utf-8").splitlines()
                        overrides = {}
                        for line in content[1:]:
                            if not line.strip():
                                continue
                            param, value = line.split(",", 1)
                            overrides[param.strip().lower()] = value.strip()
                        uploaded = _apply_param_overrides(current_config, overrides)
                    valid, errors = validate_config(uploaded)
                    if valid:
                        current_config = uploaded
                        save_active_config(current_config)
                        message = "Configuration uploaded."
                    else:
                        errors = errors or ["Invalid configuration file."]
                except Exception as exc:
                    errors.append(f"Failed to parse config file: {exc}")
        else:
            parsed = _parse_config_form(request.form)
            valid, errors = validate_config(parsed)
            if valid:
                current_config = parsed
                save_active_config(current_config)
                message = "Configuration saved."
            scenario_name = request.form.get("scenario_name")
            if valid and scenario_name:
                scenario_desc = request.form.get("scenario_description", "")
                create_scenario(scenario_name, scenario_desc, current_config)
                message = "Configuration saved as scenario."

    STATE.config = current_config
    scenarios = list_scenarios()

    return render_template(
        "config.html",
        title="Configuration",
        active_page="config",
        config=current_config,
        scenarios=scenarios,
        message=message,
        errors=errors,
    )


@app.route("/fit-impact")
def fit_impact():
    if not _require_tables():
        return redirect(url_for("setup"))

    config = STATE.config or load_active_config()
    actuals = STATE.tables.get("FACT_ACTUALS", pl.DataFrame())
    forecasts = STATE.tables.get("FACT_FORECASTS", pl.DataFrame())
    dim_product = STATE.tables.get("DIM_PRODUCT", pl.DataFrame())
    dim_location = STATE.tables.get("DIM_LOCATION", pl.DataFrame())

    base_df = prepare_accuracy_frame(actuals, forecasts, dim_product, dim_location)
    base_df = _apply_eval_filters(base_df, config)
    segment_df = assign_segments(actuals, dim_product, config)
    if not segment_df.is_empty():
        base_df = base_df.join(segment_df, on="sku_id", how="left")

    filters = {
        "segment": request.args.get("segment", ""),
        "category": request.args.get("category", ""),
        "region": request.args.get("region", ""),
        "horizon": request.args.get("horizon", ""),
    }
    eval_cfg = (config or {}).get("evaluation", {})
    if not filters["horizon"] and eval_cfg.get("selected_horizon_weeks") and "horizon_weeks" in base_df.columns:
        horizon_val = int(eval_cfg.get("selected_horizon_weeks"))
        if base_df.filter(pl.col("horizon_weeks") == horizon_val).height > 0:
            filters["horizon"] = str(horizon_val)
    if not filters["region"] and eval_cfg.get("include_markets") not in (None, "ALL"):
        filters["region"] = str(eval_cfg.get("include_markets"))
    filtered = apply_filters(base_df, filters)

    metrics = summarize_fit_metrics(filtered)
    impact_cost = calculate_total_error_cost(filtered, config=config)

    horizon_bucket = None
    if filters.get("horizon"):
        for bucket, (low, high) in FORECAST_HORIZON_BUCKETS.items():
            if low <= int(filters["horizon"]) <= high:
                horizon_bucket = bucket
                break
    target_wape = (config.get("targets", {}) or {}).get("target_wape")
    if target_wape is None:
        target_wape = WAPE_TARGETS.get(horizon_bucket or "1-4", 0.12)
    current_wape = metrics["wape"] or 0.0001
    target_cost = impact_cost * (target_wape / current_wape)
    value_potential = calculate_value_potential(impact_cost, target_cost)

    fva_metrics = compute_fva(actuals, forecasts)
    fva_table = fva_contribution_table(fva_metrics)

    chart_payload = _fit_chart_payload(filtered, config=config)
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
    config = STATE.config or load_active_config()
    filters = {
        "exception_type": request.args.get("exception_type", ""),
        "channel": request.args.get("channel", ""),
        "scope": request.args.get("scope", ""),
    }
    eval_cfg = (config or {}).get("evaluation", {})
    if not filters["channel"] and eval_cfg.get("include_channels") not in (None, "ALL"):
        filters["channel"] = str(eval_cfg.get("include_channels"))
    filtered = _apply_speed_filters(exceptions, filters)
    start = eval_cfg.get("eval_start_week")
    end = eval_cfg.get("eval_end_week")
    if start and end and "created_date" in filtered.columns:
        start_lit = pl.lit(start).str.strptime(pl.Date, strict=False)
        end_lit = pl.lit(end).str.strptime(pl.Date, strict=False)
        filtered = filtered.filter((pl.col("created_date") >= start_lit) & (pl.col("created_date") <= end_lit))

    signal_latency = calculate_signal_latency(filtered)
    decision_latency = calculate_decision_latency(filtered)
    execution_latency = calculate_execution_latency(filtered)
    sla = calculate_sla_compliance(filtered, config=config)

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
            "signal_latency": format_days(signal_latency, 1),
            "decision_latency": format_days(decision_latency, 1),
            "execution_latency": format_days(execution_latency, 1),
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


@app.route("/compare")
def compare():
    if not _require_tables():
        return redirect(url_for("setup"))
    scenarios = list_scenarios()
    options = [
        {"id": "active", "label": "Active Config"},
        {"id": "default", "label": "Default Config"},
    ] + [{"id": s["id"], "label": s.get("name", s["id"])} for s in scenarios]

    scenario_a = request.args.get("scenario_a", "active")
    scenario_b = request.args.get("scenario_b", "default")

    config_a, label_a = _config_for_option(scenario_a)
    config_b, label_b = _config_for_option(scenario_b)

    summary_a = _compute_summary(config_a)
    summary_b = _compute_summary(config_b)

    return render_template(
        "compare.html",
        title="Scenario Compare",
        active_page="compare",
        options=options,
        scenario_a=scenario_a,
        scenario_b=scenario_b,
        label_a=label_a,
        label_b=label_b,
        summary_a=summary_a,
        summary_b=summary_b,
    )


@app.route("/govern")
def govern():
    scenarios = list_scenarios()
    return render_template("govern.html", title="Governance", active_page="govern", scenarios=scenarios)


@app.route("/api/data-requests", methods=["GET", "POST"])
def api_data_requests():
    if request.method == "POST":
        payload = request.get_json(force=True)
        entry = add_request(payload)
        return jsonify(entry)
    return jsonify(list_requests())


@app.route("/api/data-requests/<req_id>", methods=["PUT", "DELETE"])
def api_data_request(req_id: str):
    if request.method == "PUT":
        payload = request.get_json(force=True)
        updated = update_request(req_id, payload)
        return jsonify(updated or {}), 200 if updated else 404
    deleted = delete_request(req_id)
    return jsonify({"deleted": deleted})


@app.route("/api/assumptions", methods=["GET", "POST"])
def api_assumptions():
    if request.method == "POST":
        payload = request.get_json(force=True)
        scenario_id = payload.get("scenario_id")
        scenario_name = payload.get("scenario_name")
        params = payload.get("parameters", {}) or {}
        if scenario_name and not scenario_id:
            base_cfg = STATE.config or load_active_config()
            scenario = create_scenario(scenario_name, payload.get("description", ""), base_cfg)
            scenario_id = scenario.get("id")
        if scenario_id:
            scenario = get_scenario(scenario_id)
            if scenario:
                updated_params = _apply_assumption_params(scenario.get("parameters", {}), params)
                update_scenario(scenario_id, {"parameters": updated_params})
                payload["scenario_id"] = scenario_id
        entry = add_assumption(payload)
        return jsonify(entry)
    return jsonify(list_assumptions())


@app.route("/api/assumptions/<assumption_id>", methods=["PUT", "DELETE"])
def api_assumption(assumption_id: str):
    if request.method == "PUT":
        payload = request.get_json(force=True)
        updated = update_assumption(assumption_id, payload)
        return jsonify(updated or {}), 200 if updated else 404
    deleted = delete_assumption(assumption_id)
    return jsonify({"deleted": deleted})


@app.route("/api/assumptions/<assumption_id>/apply", methods=["POST"])
def api_assumption_apply(assumption_id: str):
    payload = request.get_json(force=True)
    scenario_id = payload.get("scenario_id")
    updated = update_assumption(assumption_id, {"scenario_id": scenario_id})
    return jsonify(updated or {}), 200 if updated else 404


@app.route("/api/scenarios", methods=["GET", "POST"])
def api_scenarios():
    if request.method == "POST":
        payload = request.get_json(force=True)
        scenario = create_scenario(
            payload.get("name", "Scenario"),
            payload.get("description", ""),
            payload.get("parameters", {}),
            payload.get("assumptions", []),
        )
        return jsonify(scenario)
    return jsonify(list_scenarios())


@app.route("/api/scenarios/<scenario_id>", methods=["PUT", "DELETE"])
def api_scenario(scenario_id: str):
    if request.method == "PUT":
        payload = request.get_json(force=True)
        updated = update_scenario(scenario_id, payload)
        return jsonify(updated or {}), 200 if updated else 404
    deleted = delete_scenario(scenario_id)
    return jsonify({"deleted": deleted})


@app.route("/api/scenarios/<scenario_id>/load", methods=["POST"])
def api_scenario_load(scenario_id: str):
    set_active_scenario(scenario_id)
    _load_config_state()
    return jsonify({"active_scenario": scenario_id})


@app.route("/about")
def about():
    return render_template("about.html", title="About", active_page="about")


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
