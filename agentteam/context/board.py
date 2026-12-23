"""The shared ticket board: one JSON file per run, saved after every step."""

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


class Board:
    def __init__(self, path: Path, data: dict[str, Any]) -> None:
        self.path = path
        self.data = data

    @classmethod
    def create(cls, path: Path, ticket_id: str, model: str) -> "Board":
        board = cls(path, {"ticket": ticket_id, "model": model, "status": "running", "steps": []})
        board.save()
        return board

    @classmethod
    def load(cls, path: Path) -> "Board":
        return cls(path, json.loads(path.read_text()))

    def log(self, step: str, round_number: int, **details: Any) -> None:
        entry = {"time": datetime.now(UTC).isoformat(timespec="seconds"), "step": step}
        self.data["steps"].append({**entry, "round": round_number, **details})
        self.save()

    def set_status(self, status: str, reason: str = "") -> None:
        self.data["status"] = status
        self.data["reason"] = reason
        self.save()

    def save(self) -> None:
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(json.dumps(self.data, indent=2) + "\n")
        temporary.replace(self.path)
