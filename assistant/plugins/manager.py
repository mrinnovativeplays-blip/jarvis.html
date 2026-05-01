"""Plugin manager - load and manage user plugins."""

from __future__ import annotations

import importlib.util
import inspect
from pathlib import Path
from typing import Any, Protocol


class PluginInterface(Protocol):
    """Interface that plugins must implement."""

    name: str
    description: str
    commands: list[str]

    def execute(self, action: str, args: dict[str, Any]) -> dict[str, Any]: ...


class PluginManager:
    """Discovers, loads, and manages plugins."""

    def __init__(self, plugin_dirs: list[str] | None = None) -> None:
        default_dir = str(Path.home() / ".desktop-assistant" / "plugins")
        self._plugin_dirs = plugin_dirs or [default_dir]
        self._plugins: dict[str, Any] = {}

        for d in self._plugin_dirs:
            Path(d).mkdir(parents=True, exist_ok=True)

        self._discover_plugins()

    def _discover_plugins(self) -> None:
        """Scan plugin directories for plugins."""
        for plugin_dir in self._plugin_dirs:
            plugin_path = Path(plugin_dir)
            if not plugin_path.exists():
                continue

            for py_file in plugin_path.glob("*.py"):
                if py_file.name.startswith("_"):
                    continue
                self._load_plugin(py_file)

    def _load_plugin(self, path: Path) -> bool:
        """Load a single plugin file."""
        try:
            spec = importlib.util.spec_from_file_location(path.stem, str(path))
            if spec is None or spec.loader is None:
                return False

            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

            # Find plugin classes
            for attr_name in dir(module):
                attr = getattr(module, attr_name)
                if (
                    inspect.isclass(attr)
                    and hasattr(attr, "name")
                    and hasattr(attr, "execute")
                    and attr_name != "PluginInterface"
                ):
                    instance = attr()
                    self._plugins[instance.name.lower()] = {
                        "instance": instance,
                        "name": instance.name,
                        "description": getattr(instance, "description", ""),
                        "commands": getattr(instance, "commands", []),
                        "path": str(path),
                    }
            return True
        except Exception:
            return False

    def get_plugin(self, name: str) -> Any | None:
        """Get a plugin by name."""
        info = self._plugins.get(name.lower())
        return info["instance"] if info else None

    def list_plugins(self) -> list[dict[str, Any]]:
        """List all loaded plugins."""
        return [
            {
                "name": info["name"],
                "description": info["description"],
                "commands": info["commands"],
                "path": info["path"],
            }
            for info in self._plugins.values()
        ]

    def execute_plugin(self, plugin_name: str, action: str, args: dict[str, Any]) -> dict[str, Any]:
        """Execute a plugin action."""
        plugin = self.get_plugin(plugin_name)
        if not plugin:
            return {"success": False, "message": f"Plugin '{plugin_name}' not found"}
        try:
            return plugin.execute(action, args)
        except Exception as e:
            return {"success": False, "message": f"Plugin error: {e}"}

    def reload_plugins(self) -> dict[str, Any]:
        """Reload all plugins."""
        self._plugins.clear()
        self._discover_plugins()
        return {
            "success": True,
            "message": f"Reloaded {len(self._plugins)} plugins",
            "data": {"plugins": self.list_plugins()},
        }

    def get_all_commands(self) -> list[dict[str, str]]:
        """Get all commands from all plugins."""
        commands = []
        for info in self._plugins.values():
            for cmd in info["commands"]:
                commands.append({
                    "command": cmd,
                    "plugin": info["name"],
                    "description": info["description"],
                })
        return commands
