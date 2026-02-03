from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Tuple

from .config import DATA_ROOT

CONFIG_DIR = DATA_ROOT / "config"
DEFAULT_CONFIG_PATH = CONFIG_DIR / "default.json"
ACTIVE_CONFIG_PATH = CONFIG_DIR / "active.json"
SCHEMA_PATH = CONFIG_DIR / "schema.json"
SCENARIOS_DIR = DATA_ROOT / "scenarios"
ACTIVE_SCENARIO_PATH = SCENARIOS_DIR / "active.json"


def _read_json(path: Path, default: Any | None = None) -> Any:
    if not path.exists():
        return default
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2)


def load_default_config() -> Dict[str, Any]:
    cfg = _read_json(DEFAULT_CONFIG_PATH, default={})
    return cfg or {}


def load_active_config() -> Dict[str, Any]:
    cfg = _read_json(ACTIVE_CONFIG_PATH, default=None)
    if cfg:
        return cfg
    return load_default_config()


def save_active_config(config: Dict[str, Any]) -> None:
    _write_json(ACTIVE_CONFIG_PATH, config)


def load_schema() -> Dict[str, Any]:
    return _read_json(SCHEMA_PATH, default={}) or {}


def validate_config(config: Dict[str, Any]) -> Tuple[bool, List[str]]:
    errors: List[str] = []
    schema = load_schema()

    for section, fields in schema.items():
        if section not in config:
            errors.append(f"Missing section: {section}")
            continue
        for field, ftype in fields.items():
            if field not in config[section]:
                errors.append(f"Missing {section}.{field}")
                continue
            value = config[section][field]
            if ftype in {"float", "int"}:
                if not isinstance(value, (int, float)):
                    errors.append(f"{section}.{field} must be numeric")
            if ftype == "date" and value:
                try:
                    datetime.fromisoformat(str(value))
                except ValueError:
                    errors.append(f"{section}.{field} must be ISO date")

    weights = config.get("weights", {})
    if weights:
        total = 0.0
        for key in weights:
            value = weights.get(key, 0) or 0
            try:
                total += float(value)
            except (TypeError, ValueError):
                errors.append(f"Weights.{key} must be numeric")
        if total <= 1.5:
            total *= 100
        if abs(total - 100) > 0.5:
            errors.append("Score weights must sum to 100%")

    eval_cfg = config.get("evaluation", {})
    start = eval_cfg.get("eval_start_week")
    end = eval_cfg.get("eval_end_week")
    if start and end:
        try:
            start_dt = datetime.fromisoformat(str(start))
            end_dt = datetime.fromisoformat(str(end))
            if start_dt > end_dt:
                errors.append("Eval start week must be before eval end week")
        except ValueError:
            pass

    return len(errors) == 0, errors


def merge_config(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    merged = json.loads(json.dumps(base))
    for section, values in override.items():
        if isinstance(values, dict) and section in merged:
            merged[section].update(values)
        else:
            merged[section] = values
    return merged


def set_active_scenario(scenario_id: str | None) -> None:
    if scenario_id:
        _write_json(ACTIVE_SCENARIO_PATH, {"id": scenario_id})
    else:
        if ACTIVE_SCENARIO_PATH.exists():
            ACTIVE_SCENARIO_PATH.unlink()


def get_active_scenario_id() -> str | None:
    payload = _read_json(ACTIVE_SCENARIO_PATH, default=None)
    if payload and isinstance(payload, dict):
        return payload.get("id")
    return None


def scenario_path(scenario_id: str) -> Path:
    return SCENARIOS_DIR / f"{scenario_id}.json"
