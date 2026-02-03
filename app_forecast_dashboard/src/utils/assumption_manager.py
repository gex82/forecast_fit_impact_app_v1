from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4

from .config import DATA_ROOT

ASSUMPTIONS_PATH = DATA_ROOT / "assumptions.json"


def _read_json(default: Any) -> Any:
    if not ASSUMPTIONS_PATH.exists():
        return default
    with ASSUMPTIONS_PATH.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _write_json(data: Any) -> None:
    ASSUMPTIONS_PATH.parent.mkdir(parents=True, exist_ok=True)
    with ASSUMPTIONS_PATH.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2)


def list_assumptions() -> List[Dict[str, Any]]:
    return _read_json(default=[])


def add_assumption(payload: Dict[str, Any]) -> Dict[str, Any]:
    assumptions = list_assumptions()
    entry = {
        "id": f"assump_{uuid4().hex[:8]}",
        "text": payload.get("text"),
        "owner": payload.get("owner"),
        "review_date": payload.get("review_date"),
        "scenario_id": payload.get("scenario_id"),
        "parameters": payload.get("parameters", {}),
        "created_at": datetime.utcnow().isoformat(),
    }
    assumptions.append(entry)
    _write_json(assumptions)
    return entry


def update_assumption(assumption_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    assumptions = list_assumptions()
    for entry in assumptions:
        if entry.get("id") == assumption_id:
            entry.update(updates)
            entry["updated_at"] = datetime.utcnow().isoformat()
            _write_json(assumptions)
            return entry
    return None


def delete_assumption(assumption_id: str) -> bool:
    assumptions = list_assumptions()
    updated = [a for a in assumptions if a.get("id") != assumption_id]
    if len(updated) != len(assumptions):
        _write_json(updated)
        return True
    return False
