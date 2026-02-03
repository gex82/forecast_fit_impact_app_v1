from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4

from .config import DATA_ROOT

REQUESTS_PATH = DATA_ROOT / "requests.json"


def _read_json(default: Any) -> Any:
    if not REQUESTS_PATH.exists():
        return default
    with REQUESTS_PATH.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _write_json(data: Any) -> None:
    REQUESTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    with REQUESTS_PATH.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2)


def list_requests() -> List[Dict[str, Any]]:
    return _read_json(default=[])


def add_request(payload: Dict[str, Any]) -> Dict[str, Any]:
    requests = list_requests()
    entry = {
        "id": f"req_{uuid4().hex[:8]}",
        "requester": payload.get("requester"),
        "details": payload.get("details"),
        "due_date": payload.get("due_date"),
        "status": payload.get("status", "open"),
        "created_at": datetime.utcnow().isoformat(),
    }
    requests.append(entry)
    _write_json(requests)
    return entry


def update_request(req_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    requests = list_requests()
    for entry in requests:
        if entry.get("id") == req_id:
            entry.update(updates)
            entry["updated_at"] = datetime.utcnow().isoformat()
            _write_json(requests)
            return entry
    return None


def delete_request(req_id: str) -> bool:
    requests = list_requests()
    updated = [r for r in requests if r.get("id") != req_id]
    if len(updated) != len(requests):
        _write_json(updated)
        return True
    return False
