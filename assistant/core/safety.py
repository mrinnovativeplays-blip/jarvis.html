"""Safety manager for the desktop assistant."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class SafetyManager:
    """Manages safety rules, protected paths, and confirmation requirements."""

    DANGEROUS_ACTIONS = frozenset({
        "shutdown",
        "restart",
        "delete_file",
        "delete_folder",
        "format_drive",
        "kill_process",
        "empty_trash",
        "move_system_file",
    })

    SYSTEM_PATHS = frozenset({
        "/bin",
        "/sbin",
        "/usr",
        "/etc",
        "/var",
        "/boot",
        "/sys",
        "/proc",
        "/dev",
        "C:\\Windows",
        "C:\\Program Files",
        "C:\\Program Files (x86)",
    })

    def __init__(self, config_path: str | None = None) -> None:
        self._config_path = (
            Path(config_path)
            if config_path
            else Path.home() / ".desktop-assistant" / "safety.json"
        )
        self._config_path.parent.mkdir(parents=True, exist_ok=True)
        self._protected_paths: set[str] = set()
        self._pending_confirmations: dict[str, dict[str, Any]] = {}
        self._confirmation_counter = 0
        self._load_config()

    def _load_config(self) -> None:
        if self._config_path.exists():
            data = json.loads(self._config_path.read_text())
            self._protected_paths = set(data.get("protected_paths", []))
        else:
            self._protected_paths = set()
            self._save_config()

    def _save_config(self) -> None:
        data = {"protected_paths": list(self._protected_paths)}
        self._config_path.write_text(json.dumps(data, indent=2))

    def needs_confirmation(self, action: str) -> bool:
        return action in self.DANGEROUS_ACTIONS

    def is_path_protected(self, path: str) -> bool:
        resolved = Path(path).resolve()
        for protected in self._protected_paths | self.SYSTEM_PATHS:
            protected_resolved = Path(protected).resolve()
            try:
                resolved.relative_to(protected_resolved)
                return True
            except ValueError:
                continue
        return False

    def add_protected_path(self, path: str) -> bool:
        resolved = str(Path(path).resolve())
        self._protected_paths.add(resolved)
        self._save_config()
        return True

    def remove_protected_path(self, path: str) -> bool:
        resolved = str(Path(path).resolve())
        self._protected_paths.discard(resolved)
        self._save_config()
        return True

    def get_protected_paths(self) -> list[str]:
        return sorted(self._protected_paths)

    def request_confirmation(self, action: str, description: str, details: dict[str, Any] | None = None) -> str:
        self._confirmation_counter += 1
        conf_id = f"confirm_{self._confirmation_counter}"
        self._pending_confirmations[conf_id] = {
            "action": action,
            "description": description,
            "details": details or {},
        }
        return conf_id

    def confirm(self, confirmation_id: str) -> dict[str, Any] | None:
        return self._pending_confirmations.pop(confirmation_id, None)

    def deny(self, confirmation_id: str) -> bool:
        return self._pending_confirmations.pop(confirmation_id, None) is not None

    def get_pending_confirmations(self) -> dict[str, dict[str, Any]]:
        return dict(self._pending_confirmations)

    def check_action(self, action: str, path: str | None = None) -> dict[str, Any]:
        """Check if an action is safe to perform. Returns status and any required confirmation."""
        if path and self.is_path_protected(path):
            return {
                "allowed": False,
                "reason": f"Path '{path}' is protected. This action is blocked.",
                "requires_confirmation": False,
            }

        if self.needs_confirmation(action):
            conf_id = self.request_confirmation(
                action,
                f"Action '{action}' requires your confirmation before proceeding.",
                {"path": path} if path else {},
            )
            return {
                "allowed": False,
                "reason": "This action requires confirmation.",
                "requires_confirmation": True,
                "confirmation_id": conf_id,
            }

        return {"allowed": True, "reason": "", "requires_confirmation": False}
