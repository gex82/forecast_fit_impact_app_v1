from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4

from .config_manager import SCENARIOS_DIR, scenario_path


def _read_json(path: Path, default: Any | None = None) -> Any:
    if not path.exists():
        return default
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2)


def list_scenarios() -> List[Dict[str, Any]]:
    scenarios: List[Dict[str, Any]] = []
    if not SCENARIOS_DIR.exists():
        return scenarios
    for path in SCENARIOS_DIR.glob("*.json"):
        if path.name == "active.json":
            continue
        data = _read_json(path, default=None)
        if data:
            scenarios.append(data)
    scenarios.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    return scenarios


def get_scenario(scenario_id: str) -> Optional[Dict[str, Any]]:
    path = scenario_path(scenario_id)
    return _read_json(path, default=None)


def create_scenario(name: str, description: str, parameters: Dict[str, Any], assumptions: List[Dict[str, Any]] | None = None) -> Dict[str, Any]:
    scenario_id = f"scenario_{uuid4().hex[:8]}"
    payload = {
        "id": scenario_id,
        "name": name,
        "description": description,
        "created_at": datetime.utcnow().isoformat(),
        "parameters": parameters,
        "assumptions": assumptions or [],
        "status": "draft",
    }
    _write_json(scenario_path(scenario_id), payload)
    return payload


def update_scenario(scenario_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    scenario = get_scenario(scenario_id)
    if not scenario:
        return None
    scenario.update(updates)
    scenario["updated_at"] = datetime.utcnow().isoformat()
    _write_json(scenario_path(scenario_id), scenario)
    return scenario


def delete_scenario(scenario_id: str) -> bool:
    path = scenario_path(scenario_id)
    if path.exists():
        path.unlink()
        return True
    return False
