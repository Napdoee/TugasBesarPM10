"""JSON Lines logger for evaluator attempts."""

from __future__ import annotations

import json
from pathlib import Path
import threading

from backend.utils import utc_now_iso

_WRITE_LOCK = threading.Lock()


class JsonlAttemptLogger:
    """Append one JSON object per attempt to a JSONL file."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def log(self, *, attempt: int, status: str, fallback_activated: bool) -> None:
        entry = {
            "timestamp": utc_now_iso(),
            "service": "ai_evaluator",
            "attempt": attempt,
            "status": status,
            "fallback_activated": fallback_activated,
        }
        line = json.dumps(entry, ensure_ascii=False)
        with _WRITE_LOCK:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as handle:
                handle.write(line + "\n")
