"""Automation module - screenshots, clipboard, reminders, timers, key simulation."""

from __future__ import annotations

import platform
import subprocess
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any


class AutomationModule:
    """Handles automation: screenshots, clipboard, reminders, timers, key presses."""

    def __init__(self) -> None:
        self._platform = platform.system().lower()
        self._timers: dict[str, dict[str, Any]] = {}
        self._reminders: list[dict[str, Any]] = []
        self._timer_counter = 0
        self._reminder_counter = 0
        self._screenshot_dir = Path.home() / "Screenshots"
        self._screenshot_dir.mkdir(exist_ok=True)
        self._active_reminders: list[dict[str, Any]] = []

    def screenshot(self) -> dict[str, Any]:
        """Take a screenshot."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"screenshot_{timestamp}.png"
        filepath = self._screenshot_dir / filename

        try:
            if self._platform == "linux":
                # Try scrot, then gnome-screenshot, then import (ImageMagick)
                for cmd in [
                    ["scrot", str(filepath)],
                    ["gnome-screenshot", "-f", str(filepath)],
                    ["import", "-window", "root", str(filepath)],
                ]:
                    try:
                        result = subprocess.run(cmd, capture_output=True, timeout=10)
                        if result.returncode == 0:
                            break
                    except FileNotFoundError:
                        continue
            elif self._platform == "darwin":
                subprocess.run(["screencapture", str(filepath)], capture_output=True, timeout=10)
            elif self._platform == "windows":
                # Use PowerShell to take screenshot
                ps_script = f"""
                Add-Type -AssemblyName System.Windows.Forms
                [System.Windows.Forms.Screen]::PrimaryScreen | ForEach-Object {{
                    $bitmap = New-Object System.Drawing.Bitmap($_.Bounds.Width, $_.Bounds.Height)
                    $graphics = [System.Drawing.Graphics]::FromImage($bitmap)
                    $graphics.CopyFromScreen($_.Bounds.Location, [System.Drawing.Point]::Empty, $_.Bounds.Size)
                    $bitmap.Save('{filepath}')
                }}
                """
                subprocess.run(["powershell", "-c", ps_script], capture_output=True, timeout=10)

            if filepath.exists():
                return {
                    "success": True,
                    "message": f"Screenshot saved: {filepath}",
                    "data": {"path": str(filepath)},
                }
            return {"success": False, "message": "Screenshot failed - no screenshot tool available"}
        except Exception as e:
            return {"success": False, "message": f"Screenshot failed: {e}"}

    def copy_to_clipboard(self, text: str) -> dict[str, Any]:
        """Copy text to clipboard."""
        try:
            if self._platform == "linux":
                process = subprocess.Popen(
                    ["xclip", "-selection", "clipboard"],
                    stdin=subprocess.PIPE,
                )
                process.communicate(text.encode())
            elif self._platform == "darwin":
                process = subprocess.Popen(["pbcopy"], stdin=subprocess.PIPE)
                process.communicate(text.encode())
            elif self._platform == "windows":
                process = subprocess.Popen(["clip"], stdin=subprocess.PIPE)
                process.communicate(text.encode())
            return {"success": True, "message": f"Copied to clipboard: {text[:50]}{'...' if len(text) > 50 else ''}"}
        except FileNotFoundError:
            return {"success": False, "message": "Clipboard tool not found (install xclip on Linux)"}
        except Exception as e:
            return {"success": False, "message": f"Failed to copy: {e}"}

    def paste(self) -> dict[str, Any]:
        """Paste from clipboard."""
        try:
            if self._platform == "linux":
                result = subprocess.run(
                    ["xclip", "-selection", "clipboard", "-o"],
                    capture_output=True,
                    text=True,
                    timeout=5,
                )
                content = result.stdout
            elif self._platform == "darwin":
                result = subprocess.run(["pbpaste"], capture_output=True, text=True, timeout=5)
                content = result.stdout
            elif self._platform == "windows":
                result = subprocess.run(
                    ["powershell", "-c", "Get-Clipboard"],
                    capture_output=True,
                    text=True,
                    timeout=5,
                )
                content = result.stdout
            else:
                return {"success": False, "message": "Unsupported platform"}
            return {
                "success": True,
                "message": f"Clipboard: {content[:100]}{'...' if len(content) > 100 else ''}",
                "data": {"content": content},
            }
        except Exception as e:
            return {"success": False, "message": f"Failed to paste: {e}"}

    def set_reminder(self, time_value: str, time_unit: str, message: str) -> dict[str, Any]:
        """Set a reminder."""
        try:
            value = int(time_value)
        except ValueError:
            return {"success": False, "message": f"Invalid time value: {time_value}"}

        unit = time_unit.lower().rstrip("s")
        multiplier = {"second": 1, "minute": 60, "hour": 3600}.get(unit, 60)
        delay_seconds = value * multiplier

        self._reminder_counter += 1
        reminder_id = f"reminder_{self._reminder_counter}"

        reminder_info = {
            "id": reminder_id,
            "message": message,
            "delay_seconds": delay_seconds,
            "set_at": datetime.now().isoformat(),
            "fires_at": datetime.fromtimestamp(time.time() + delay_seconds).isoformat(),
            "fired": False,
        }
        self._active_reminders.append(reminder_info)

        def _fire_reminder() -> None:
            time.sleep(delay_seconds)
            reminder_info["fired"] = True
            # Send notification
            self._send_notification(f"Reminder: {message}")

        thread = threading.Thread(target=_fire_reminder, daemon=True)
        thread.start()

        return {
            "success": True,
            "message": f"Reminder set: '{message}' in {value} {time_unit}",
            "data": reminder_info,
        }

    def set_timer(self, duration: str, unit: str) -> dict[str, Any]:
        """Set a countdown timer."""
        try:
            value = int(duration)
        except ValueError:
            return {"success": False, "message": f"Invalid duration: {duration}"}

        unit_clean = unit.lower().rstrip("s")
        multiplier = {"second": 1, "minute": 60, "hour": 3600}.get(unit_clean, 60)
        delay_seconds = value * multiplier

        self._timer_counter += 1
        timer_id = f"timer_{self._timer_counter}"

        timer_info = {
            "id": timer_id,
            "duration_seconds": delay_seconds,
            "started_at": datetime.now().isoformat(),
            "ends_at": datetime.fromtimestamp(time.time() + delay_seconds).isoformat(),
            "finished": False,
        }
        self._timers[timer_id] = timer_info

        def _timer_done() -> None:
            time.sleep(delay_seconds)
            timer_info["finished"] = True
            self._send_notification(f"Timer done! ({value} {unit})")

        thread = threading.Thread(target=_timer_done, daemon=True)
        thread.start()

        return {
            "success": True,
            "message": f"Timer set for {value} {unit}",
            "data": timer_info,
        }

    def press_keys(self, keys: str) -> dict[str, Any]:
        """Simulate key presses."""
        try:
            if self._platform == "linux":
                # Convert common key names to xdotool format
                key_map = {
                    "ctrl": "ctrl",
                    "alt": "alt",
                    "shift": "shift",
                    "enter": "Return",
                    "tab": "Tab",
                    "escape": "Escape",
                    "esc": "Escape",
                    "space": "space",
                    "backspace": "BackSpace",
                    "delete": "Delete",
                    "home": "Home",
                    "end": "End",
                    "pageup": "Prior",
                    "pagedown": "Next",
                    "up": "Up",
                    "down": "Down",
                    "left": "Left",
                    "right": "Right",
                }

                # Parse key combination like "Ctrl+S"
                parts = [p.strip().lower() for p in keys.split("+")]
                xdotool_keys = []
                for part in parts:
                    xdotool_keys.append(key_map.get(part, part))

                key_str = "+".join(xdotool_keys)
                subprocess.run(["xdotool", "key", key_str], capture_output=True, timeout=5)
            elif self._platform == "darwin":
                script = f'tell application "System Events" to keystroke "{keys}"'
                subprocess.run(["osascript", "-e", script], capture_output=True, timeout=5)

            return {"success": True, "message": f"Pressed: {keys}"}
        except FileNotFoundError:
            return {"success": False, "message": "Key simulation tool not found (install xdotool on Linux)"}
        except Exception as e:
            return {"success": False, "message": f"Failed to press keys: {e}"}

    def type_text(self, text: str) -> dict[str, Any]:
        """Type text in the active window."""
        try:
            if self._platform == "linux":
                subprocess.run(
                    ["xdotool", "type", "--clearmodifiers", text],
                    capture_output=True,
                    timeout=10,
                )
            elif self._platform == "darwin":
                escaped = text.replace('"', '\\"')
                script = f'tell application "System Events" to keystroke "{escaped}"'
                subprocess.run(["osascript", "-e", script], capture_output=True, timeout=10)

            return {"success": True, "message": f"Typed: {text[:50]}{'...' if len(text) > 50 else ''}"}
        except Exception as e:
            return {"success": False, "message": f"Failed to type: {e}"}

    def _send_notification(self, message: str) -> None:
        """Send a desktop notification."""
        try:
            if self._platform == "linux":
                subprocess.run(
                    ["notify-send", "Desktop Assistant", message],
                    capture_output=True,
                    timeout=5,
                )
            elif self._platform == "darwin":
                script = f'display notification "{message}" with title "Desktop Assistant"'
                subprocess.run(["osascript", "-e", script], capture_output=True, timeout=5)
        except Exception:
            pass

    def get_active_timers(self) -> list[dict[str, Any]]:
        """Get list of active timers."""
        return [t for t in self._timers.values() if not t["finished"]]

    def get_active_reminders(self) -> list[dict[str, Any]]:
        """Get list of active reminders."""
        return [r for r in self._active_reminders if not r["fired"]]

    def execute(self, action: str, args: dict[str, Any]) -> dict[str, Any]:
        """Execute an automation action."""
        method_map: dict[str, Any] = {
            "screenshot": lambda: self.screenshot(),
            "copy_to_clipboard": lambda: self.copy_to_clipboard(args.get("text", "")),
            "paste": lambda: self.paste(),
            "set_reminder": lambda: self.set_reminder(
                args.get("time_value", "5"),
                args.get("time_unit", "minutes"),
                args.get("message", "Reminder!"),
            ),
            "set_timer": lambda: self.set_timer(
                args.get("duration", "5"),
                args.get("unit", "minutes"),
            ),
            "press_keys": lambda: self.press_keys(args.get("keys", "")),
            "type_text": lambda: self.type_text(args.get("text", "")),
        }

        handler = method_map.get(action)
        if handler:
            return handler()
        return {"success": False, "message": f"Unknown automation action: {action}"}
