"""Example plugin - demonstrates how to create plugins for the Desktop Assistant.

To create a plugin:
1. Create a .py file in ~/.desktop-assistant/plugins/ (or the project's plugins/ folder)
2. Define a class with: name, description, commands attributes and an execute() method
3. The assistant will auto-discover and load it on startup

This example adds a "weather" command that returns mock weather data.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any


class WeatherPlugin:
    """Example plugin that provides weather information."""

    name = "weather"
    description = "Get weather information (demo plugin)"
    commands = ["weather", "temperature", "forecast"]

    def execute(self, action: str, args: dict[str, Any]) -> dict[str, Any]:
        """Execute a weather action."""
        if action == "weather":
            return {
                "success": True,
                "message": "Current weather: 72°F (22°C), Partly Cloudy",
                "data": {
                    "temperature_f": 72,
                    "temperature_c": 22,
                    "condition": "Partly Cloudy",
                    "humidity": 45,
                    "wind": "8 mph NW",
                    "updated": datetime.now().isoformat(),
                },
            }
        elif action == "forecast":
            return {
                "success": True,
                "message": "3-day forecast: Today 72°F, Tomorrow 68°F, Day 3 75°F",
                "data": {
                    "forecast": [
                        {"day": "Today", "high": 72, "low": 58, "condition": "Partly Cloudy"},
                        {"day": "Tomorrow", "high": 68, "low": 55, "condition": "Rainy"},
                        {"day": "Day 3", "high": 75, "low": 60, "condition": "Sunny"},
                    ]
                },
            }
        return {"success": False, "message": f"Unknown weather action: {action}"}
