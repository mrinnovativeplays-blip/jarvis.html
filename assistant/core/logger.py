"""Action logging system for the desktop assistant."""

from __future__ import annotations

import json
import threading
from datetime import datetime
from pathlib import Path
from typing import Any


class ActionLogger:
    """Logs all assistant actions for transparency and auditability."""

    def __init__(self, log_dir: str | None = None) -> None:
        self.log_dir = Path(log_dir) if log_dir else Path.home() / ".desktop-assistant" / "logs"
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._log_file = self.log_dir / f"actions_{datetime.now().strftime('%Y-%m-%d')}.jsonl"
        self._history: list[dict[str, Any]] = []
        self._load_today()

    def _load_today(self) -> None:
        if self._log_file.exists():
            for line in self._log_file.read_text().strip().split("\n"):
                if line:
                    try:
                        self._history.append(json.loads(line))
                    except json.JSONDecodeError:
                        pass

    def log(
        self,
        action: str,
        module: str,
        command: str,
        result: str,
        success: bool = True,
        details: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        entry = {
            "timestamp": datetime.now().isoformat(),
            "action": action,
            "module": module,
            "command": command,
            "result": result,
            "success": success,
            "details": details or {},
        }
        with self._lock:
            self._history.append(entry)
            with open(self._log_file, "a") as f:
                f.write(json.dumps(entry) + "\n")
        return entry

    def get_history(self, limit: int = 50, module: str | None = None) -> list[dict[str, Any]]:
        history = self._history
        if module:
            history = [h for h in history if h["module"] == module]
        return history[-limit:]

    def get_action_patterns(self) -> list[dict[str, Any]]:
        """Analyze action history to find repeated patterns."""
        if len(self._history) < 5:
            return []

        sequences: dict[str, int] = {}
        for i in range(len(self._history) - 2):
            seq = tuple(h["action"] for h in self._history[i : i + 3])
            key = " -> ".join(seq)
            sequences[key] = sequences.get(key, 0) + 1

        patterns = [
            {"sequence": k, "count": v} for k, v in sequences.items() if v >= 2
        ]
        return sorted(patterns, key=lambda x: x["count"], reverse=True)

    def clear_old_logs(self, days: int = 30) -> int:
        cutoff = datetime.now().timestamp() - (days * 86400)
        removed = 0
        for log_file in self.log_dir.glob("actions_*.jsonl"):
            if log_file.stat().st_mtime < cutoff:
                log_file.unlink()
                removed += 1
        return removed
