"""Routines module - habit learning, shortcuts, and scheduling."""

from __future__ import annotations

import json
import threading
from datetime import datetime
from pathlib import Path
from typing import Any, Callable


class RoutinesModule:
    """Manages routines: save, run, schedule, and learn from habits."""

    def __init__(self, execute_callback: Callable[[str], dict[str, Any]] | None = None) -> None:
        self._config_dir = Path.home() / ".desktop-assistant"
        self._config_dir.mkdir(parents=True, exist_ok=True)
        self._routines_file = self._config_dir / "routines.json"
        self._habits_file = self._config_dir / "habits.json"
        self._routines: dict[str, dict[str, Any]] = {}
        self._habits: list[dict[str, Any]] = []
        self._scheduled_jobs: dict[str, threading.Event] = {}
        self._execute_callback = execute_callback
        self._action_history: list[dict[str, str]] = []
        self._load()

    def _load(self) -> None:
        if self._routines_file.exists():
            try:
                self._routines = json.loads(self._routines_file.read_text())
            except json.JSONDecodeError:
                self._routines = {}
        if self._habits_file.exists():
            try:
                self._habits = json.loads(self._habits_file.read_text())
            except json.JSONDecodeError:
                self._habits = []

    def _save(self) -> None:
        self._routines_file.write_text(json.dumps(self._routines, indent=2))

    def _save_habits(self) -> None:
        self._habits_file.write_text(json.dumps(self._habits, indent=2))

    def save_routine(self, name: str, steps: str | list[str] | None = None) -> dict[str, Any]:
        """Save a new routine."""
        clean_name = name.strip().lower()

        if isinstance(steps, str) and steps:
            step_list = [s.strip() for s in steps.split(",") if s.strip()]
        elif isinstance(steps, list):
            step_list = steps
        else:
            # Save from recent action history
            if len(self._action_history) >= 2:
                step_list = [h["command"] for h in self._action_history[-5:]]
            else:
                return {
                    "success": False,
                    "message": "No steps provided and no recent actions to save.",
                }

        self._routines[clean_name] = {
            "name": name.strip(),
            "steps": step_list,
            "created": datetime.now().isoformat(),
            "run_count": 0,
            "last_run": None,
        }
        self._save()
        return {
            "success": True,
            "message": f"Routine '{name}' saved with {len(step_list)} steps",
            "data": {"name": clean_name, "steps": step_list},
        }

    def run_routine(self, name: str) -> dict[str, Any]:
        """Run a saved routine."""
        clean_name = name.strip().lower()

        # Handle special names
        name_aliases = {
            "my day": "start my day",
            "morning": "start my day",
            "day": "start my day",
        }
        clean_name = name_aliases.get(clean_name, clean_name)

        routine = self._routines.get(clean_name)
        if not routine:
            # Try partial match
            for key, val in self._routines.items():
                if clean_name in key or key in clean_name:
                    routine = val
                    clean_name = key
                    break

        if not routine:
            return {
                "success": False,
                "message": f"Routine '{name}' not found. Use 'show routines' to see available routines.",
            }

        results: list[dict[str, Any]] = []
        for step in routine["steps"]:
            if self._execute_callback:
                result = self._execute_callback(step)
                results.append({"step": step, "result": result})
            else:
                results.append({"step": step, "result": {"message": "Step queued"}})

        routine["run_count"] = routine.get("run_count", 0) + 1
        routine["last_run"] = datetime.now().isoformat()
        self._save()

        return {
            "success": True,
            "message": f"Routine '{routine['name']}' completed ({len(routine['steps'])} steps)",
            "data": {"routine": clean_name, "results": results},
        }

    def list_routines(self) -> dict[str, Any]:
        """List all saved routines."""
        if not self._routines:
            return {"success": True, "message": "No routines saved yet. Say 'save routine' to create one."}

        routine_list = []
        for key, val in self._routines.items():
            routine_list.append({
                "name": val.get("name", key),
                "steps": val["steps"],
                "run_count": val.get("run_count", 0),
                "last_run": val.get("last_run"),
            })

        summary = ", ".join(r["name"] for r in routine_list)
        return {
            "success": True,
            "message": f"Routines: {summary}",
            "data": {"routines": routine_list},
        }

    def delete_routine(self, name: str) -> dict[str, Any]:
        """Delete a routine."""
        clean_name = name.strip().lower()
        if clean_name in self._routines:
            del self._routines[clean_name]
            self._save()
            # Cancel scheduled job if any
            if clean_name in self._scheduled_jobs:
                self._scheduled_jobs[clean_name].set()
                del self._scheduled_jobs[clean_name]
            return {"success": True, "message": f"Routine '{name}' deleted"}
        return {"success": False, "message": f"Routine '{name}' not found"}

    def schedule_routine(self, name: str, schedule: str) -> dict[str, Any]:
        """Schedule a routine to run periodically."""
        clean_name = name.strip().lower()
        if clean_name not in self._routines:
            return {"success": False, "message": f"Routine '{name}' not found"}

        # Parse schedule string (e.g., "every friday at 5pm", "every 30 minutes", "daily at 9am")
        self._routines[clean_name]["schedule"] = schedule
        self._save()

        # Cancel existing schedule
        if clean_name in self._scheduled_jobs:
            self._scheduled_jobs[clean_name].set()

        stop_event = threading.Event()
        self._scheduled_jobs[clean_name] = stop_event

        interval = self._parse_schedule_interval(schedule)
        if interval <= 0:
            return {
                "success": False,
                "message": f"Could not parse schedule: '{schedule}'. Try 'every 30 minutes' or 'daily at 9am'.",
            }

        def _run_scheduled() -> None:
            while not stop_event.is_set():
                stop_event.wait(interval)
                if not stop_event.is_set():
                    self.run_routine(name)

        thread = threading.Thread(target=_run_scheduled, daemon=True)
        thread.start()

        return {
            "success": True,
            "message": f"Routine '{name}' scheduled: {schedule}",
            "data": {"name": clean_name, "schedule": schedule, "interval_seconds": interval},
        }

    def _parse_schedule_interval(self, schedule: str) -> int:
        """Parse a schedule string into an interval in seconds."""
        s = schedule.lower().strip()

        import re

        # "every N minutes/hours"
        match = re.search(r"every\s+(\d+)\s+(second|minute|hour|day|week)", s)
        if match:
            value = int(match.group(1))
            unit = match.group(2)
            multiplier = {
                "second": 1,
                "minute": 60,
                "hour": 3600,
                "day": 86400,
                "week": 604800,
            }
            return value * multiplier.get(unit, 60)

        # "daily"
        if "daily" in s:
            return 86400
        # "hourly"
        if "hourly" in s:
            return 3600
        # "weekly"
        if "weekly" in s:
            return 604800

        return 0

    def record_action(self, command: str) -> None:
        """Record an action for habit detection."""
        self._action_history.append({
            "command": command,
            "timestamp": datetime.now().isoformat(),
            "hour": datetime.now().hour,
        })

        # Keep last 200 actions
        if len(self._action_history) > 200:
            self._action_history = self._action_history[-200:]

    def detect_habits(self) -> list[dict[str, Any]]:
        """Detect repeated patterns in user behavior."""
        if len(self._action_history) < 10:
            return []

        # Group actions by hour
        hourly_sequences: dict[int, list[list[str]]] = {}
        for entry in self._action_history:
            hour = entry["hour"]
            if hour not in hourly_sequences:
                hourly_sequences[hour] = []

        # Find repeated sequences of 2-5 commands
        detected: list[dict[str, Any]] = []
        commands = [h["command"] for h in self._action_history]

        for length in range(2, min(6, len(commands))):
            sequences: dict[str, int] = {}
            for i in range(len(commands) - length + 1):
                seq = tuple(commands[i : i + length])
                key = " → ".join(seq)
                sequences[key] = sequences.get(key, 0) + 1

            for seq_str, count in sequences.items():
                if count >= 3:
                    detected.append({
                        "sequence": seq_str,
                        "count": count,
                        "suggested_name": f"routine_{len(detected) + 1}",
                    })

        return detected

    def execute(self, action: str, args: dict[str, Any]) -> dict[str, Any]:
        """Execute a routine action."""
        method_map: dict[str, Any] = {
            "save_routine": lambda: self.save_routine(
                args.get("name", ""),
                args.get("steps"),
            ),
            "run_routine": lambda: self.run_routine(args.get("name", "")),
            "list_routines": lambda: self.list_routines(),
            "delete_routine": lambda: self.delete_routine(args.get("name", "")),
            "schedule_routine": lambda: self.schedule_routine(
                args.get("name", ""),
                args.get("schedule", ""),
            ),
        }

        handler = method_map.get(action)
        if handler:
            return handler()
        return {"success": False, "message": f"Unknown routine action: {action}"}
