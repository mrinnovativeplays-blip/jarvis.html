"""PC control module - manage applications, volume, system power, and system info."""

from __future__ import annotations

import platform
import shutil
import subprocess
from typing import Any

import psutil


class PCControlModule:
    """Controls PC operations: apps, volume, power, system info."""

    def __init__(self) -> None:
        self._platform = platform.system().lower()

    def open_app(self, app_name: str) -> dict[str, Any]:
        """Open an application by name."""
        app = app_name.strip().lower()
        app_map: dict[str, list[str]] = {}

        if self._platform == "linux":
            app_map = {
                "chrome": ["google-chrome"],
                "google chrome": ["google-chrome"],
                "firefox": ["firefox"],
                "terminal": ["gnome-terminal"],
                "files": ["nautilus"],
                "file manager": ["nautilus"],
                "calculator": ["gnome-calculator"],
                "text editor": ["gedit"],
                "settings": ["gnome-control-center"],
                "spotify": ["spotify"],
                "code": ["code"],
                "vscode": ["code"],
                "visual studio code": ["code"],
                "slack": ["slack"],
                "discord": ["discord"],
                "vlc": ["vlc"],
                "gimp": ["gimp"],
                "libreoffice": ["libreoffice"],
            }
        elif self._platform == "windows":
            app_map = {
                "chrome": ["start", "chrome"],
                "google chrome": ["start", "chrome"],
                "firefox": ["start", "firefox"],
                "notepad": ["notepad"],
                "calculator": ["calc"],
                "explorer": ["explorer"],
                "file manager": ["explorer"],
                "cmd": ["cmd"],
                "terminal": ["wt"],
                "paint": ["mspaint"],
                "settings": ["start", "ms-settings:"],
                "spotify": ["start", "spotify:"],
                "code": ["code"],
                "vscode": ["code"],
                "task manager": ["taskmgr"],
                "word": ["start", "winword"],
                "excel": ["start", "excel"],
                "powerpoint": ["start", "powerpnt"],
            }
        elif self._platform == "darwin":
            app_map = {
                "chrome": ["open", "-a", "Google Chrome"],
                "google chrome": ["open", "-a", "Google Chrome"],
                "firefox": ["open", "-a", "Firefox"],
                "safari": ["open", "-a", "Safari"],
                "terminal": ["open", "-a", "Terminal"],
                "finder": ["open", "-a", "Finder"],
                "calculator": ["open", "-a", "Calculator"],
                "spotify": ["open", "-a", "Spotify"],
                "code": ["open", "-a", "Visual Studio Code"],
                "vscode": ["open", "-a", "Visual Studio Code"],
                "slack": ["open", "-a", "Slack"],
                "discord": ["open", "-a", "Discord"],
            }

        cmd = app_map.get(app)
        if not cmd:
            # Try launching directly
            executable = shutil.which(app_name.strip())
            if executable:
                cmd = [executable]
            elif self._platform == "linux":
                cmd = [app_name.strip()]
            elif self._platform == "darwin":
                cmd = ["open", "-a", app_name.strip()]
            elif self._platform == "windows":
                cmd = ["start", "", app_name.strip()]
            else:
                cmd = [app_name.strip()]

        try:
            subprocess.Popen(
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
            return {"success": True, "message": f"Opened {app_name}"}
        except FileNotFoundError:
            return {"success": False, "message": f"Could not find application: {app_name}"}
        except Exception as e:
            return {"success": False, "message": f"Failed to open {app_name}: {e}"}

    def close_app(self, app_name: str) -> dict[str, Any]:
        """Close an application by name."""
        app = app_name.strip().lower()
        killed = False
        for proc in psutil.process_iter(["name", "pid"]):
            try:
                proc_name = (proc.info["name"] or "").lower()
                if app in proc_name:
                    proc.terminate()
                    killed = True
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue

        if killed:
            return {"success": True, "message": f"Closed {app_name}"}
        return {"success": False, "message": f"No running process found for: {app_name}"}

    def kill_process(self, process_name: str) -> dict[str, Any]:
        """Force kill a process by name."""
        name = process_name.strip().lower()
        killed_pids: list[int] = []
        for proc in psutil.process_iter(["name", "pid"]):
            try:
                proc_name = (proc.info["name"] or "").lower()
                if name in proc_name:
                    proc.kill()
                    killed_pids.append(proc.info["pid"])
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue

        if killed_pids:
            return {
                "success": True,
                "message": f"Killed {process_name} (PIDs: {killed_pids})",
            }
        return {"success": False, "message": f"No process found: {process_name}"}

    def volume_up(self, amount: str | None = None) -> dict[str, Any]:
        """Increase system volume."""
        step = int(amount) if amount else 10
        return self._set_volume_relative(step)

    def volume_down(self, amount: str | None = None) -> dict[str, Any]:
        """Decrease system volume."""
        step = int(amount) if amount else 10
        return self._set_volume_relative(-step)

    def set_volume(self, level: str) -> dict[str, Any]:
        """Set volume to a specific level (0-100)."""
        target = max(0, min(100, int(level)))
        return self._set_volume_absolute(target)

    def mute(self) -> dict[str, Any]:
        """Mute system audio."""
        try:
            if self._platform == "linux":
                subprocess.run(["amixer", "set", "Master", "mute"], capture_output=True)
            elif self._platform == "darwin":
                subprocess.run(["osascript", "-e", "set volume with output muted"], capture_output=True)
            elif self._platform == "windows":
                # Use nircmd or powershell
                subprocess.run(
                    ["powershell", "-c", "(New-Object -ComObject WScript.Shell).SendKeys([char]173)"],
                    capture_output=True,
                )
            return {"success": True, "message": "Audio muted"}
        except Exception as e:
            return {"success": False, "message": f"Failed to mute: {e}"}

    def unmute(self) -> dict[str, Any]:
        """Unmute system audio."""
        try:
            if self._platform == "linux":
                subprocess.run(["amixer", "set", "Master", "unmute"], capture_output=True)
            elif self._platform == "darwin":
                subprocess.run(["osascript", "-e", "set volume without output muted"], capture_output=True)
            return {"success": True, "message": "Audio unmuted"}
        except Exception as e:
            return {"success": False, "message": f"Failed to unmute: {e}"}

    def _set_volume_relative(self, delta: int) -> dict[str, Any]:
        try:
            if self._platform == "linux":
                sign = "+" if delta > 0 else "-"
                subprocess.run(
                    ["amixer", "set", "Master", f"{abs(delta)}%{sign}"],
                    capture_output=True,
                )
            elif self._platform == "darwin":
                subprocess.run(
                    ["osascript", "-e", f"set volume output volume ((output volume of (get volume settings)) + {delta})"],
                    capture_output=True,
                )
            direction = "up" if delta > 0 else "down"
            return {"success": True, "message": f"Volume {direction} by {abs(delta)}%"}
        except Exception as e:
            return {"success": False, "message": f"Failed to change volume: {e}"}

    def _set_volume_absolute(self, level: int) -> dict[str, Any]:
        try:
            if self._platform == "linux":
                subprocess.run(["amixer", "set", "Master", f"{level}%"], capture_output=True)
            elif self._platform == "darwin":
                subprocess.run(
                    ["osascript", "-e", f"set volume output volume {level}"],
                    capture_output=True,
                )
            return {"success": True, "message": f"Volume set to {level}%"}
        except Exception as e:
            return {"success": False, "message": f"Failed to set volume: {e}"}

    def lock_screen(self) -> dict[str, Any]:
        """Lock the screen."""
        try:
            if self._platform == "linux":
                subprocess.run(["loginctl", "lock-session"], capture_output=True)
            elif self._platform == "darwin":
                subprocess.run(
                    ["osascript", "-e", 'tell application "System Events" to keystroke "q" using {command down, control down}'],
                    capture_output=True,
                )
            elif self._platform == "windows":
                subprocess.run(["rundll32.exe", "user32.dll,LockWorkStation"], capture_output=True)
            return {"success": True, "message": "Screen locked"}
        except Exception as e:
            return {"success": False, "message": f"Failed to lock screen: {e}"}

    def shutdown(self) -> dict[str, Any]:
        """Shutdown the computer (requires confirmation)."""
        return {
            "success": True,
            "message": "Shutdown command prepared. Awaiting confirmation.",
            "requires_confirmation": True,
            "confirmation_action": "shutdown_execute",
        }

    def shutdown_execute(self) -> dict[str, Any]:
        """Actually execute shutdown after confirmation."""
        try:
            if self._platform == "linux":
                subprocess.run(["shutdown", "-h", "now"], capture_output=True)
            elif self._platform == "darwin":
                subprocess.run(["shutdown", "-h", "now"], capture_output=True)
            elif self._platform == "windows":
                subprocess.run(["shutdown", "/s", "/t", "0"], capture_output=True)
            return {"success": True, "message": "Shutting down..."}
        except Exception as e:
            return {"success": False, "message": f"Failed to shutdown: {e}"}

    def restart(self) -> dict[str, Any]:
        """Restart the computer (requires confirmation)."""
        return {
            "success": True,
            "message": "Restart command prepared. Awaiting confirmation.",
            "requires_confirmation": True,
            "confirmation_action": "restart_execute",
        }

    def restart_execute(self) -> dict[str, Any]:
        """Actually execute restart after confirmation."""
        try:
            if self._platform == "linux":
                subprocess.run(["shutdown", "-r", "now"], capture_output=True)
            elif self._platform == "darwin":
                subprocess.run(["shutdown", "-r", "now"], capture_output=True)
            elif self._platform == "windows":
                subprocess.run(["shutdown", "/r", "/t", "0"], capture_output=True)
            return {"success": True, "message": "Restarting..."}
        except Exception as e:
            return {"success": False, "message": f"Failed to restart: {e}"}

    def battery_status(self) -> dict[str, Any]:
        """Get battery status."""
        battery = psutil.sensors_battery()
        if battery is None:
            return {"success": True, "message": "No battery detected (desktop PC)", "data": {"has_battery": False}}

        status = "Charging" if battery.power_plugged else "Discharging"
        time_left = ""
        if battery.secsleft > 0 and not battery.power_plugged:
            hours = battery.secsleft // 3600
            minutes = (battery.secsleft % 3600) // 60
            time_left = f", {hours}h {minutes}m remaining"

        return {
            "success": True,
            "message": f"Battery: {battery.percent:.0f}% ({status}{time_left})",
            "data": {
                "has_battery": True,
                "percent": battery.percent,
                "plugged_in": battery.power_plugged,
                "seconds_left": battery.secsleft,
            },
        }

    def system_info(self) -> dict[str, Any]:
        """Get system information."""
        cpu_percent = psutil.cpu_percent(interval=0.5)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage("/")
        boot_time = psutil.boot_time()

        from datetime import datetime

        uptime_seconds = (datetime.now() - datetime.fromtimestamp(boot_time)).total_seconds()
        hours = int(uptime_seconds // 3600)
        minutes = int((uptime_seconds % 3600) // 60)

        return {
            "success": True,
            "message": (
                f"CPU: {cpu_percent}% | "
                f"RAM: {memory.percent}% ({memory.used // (1024**3)}/{memory.total // (1024**3)} GB) | "
                f"Disk: {disk.percent}% ({disk.used // (1024**3)}/{disk.total // (1024**3)} GB) | "
                f"Uptime: {hours}h {minutes}m"
            ),
            "data": {
                "cpu_percent": cpu_percent,
                "memory_percent": memory.percent,
                "memory_used_gb": round(memory.used / (1024**3), 1),
                "memory_total_gb": round(memory.total / (1024**3), 1),
                "disk_percent": disk.percent,
                "disk_used_gb": round(disk.used / (1024**3), 1),
                "disk_total_gb": round(disk.total / (1024**3), 1),
                "cpu_count": psutil.cpu_count(),
                "platform": platform.platform(),
                "uptime_hours": hours,
                "uptime_minutes": minutes,
            },
        }

    def memory_info(self) -> dict[str, Any]:
        """Get memory usage info."""
        memory = psutil.virtual_memory()
        swap = psutil.swap_memory()
        return {
            "success": True,
            "message": (
                f"RAM: {memory.percent}% used ({memory.used // (1024**3)}/{memory.total // (1024**3)} GB) | "
                f"Swap: {swap.percent}% used ({swap.used // (1024**3)}/{swap.total // (1024**3)} GB)"
            ),
            "data": {
                "ram_percent": memory.percent,
                "ram_used_gb": round(memory.used / (1024**3), 1),
                "ram_total_gb": round(memory.total / (1024**3), 1),
                "ram_available_gb": round(memory.available / (1024**3), 1),
                "swap_percent": swap.percent,
                "swap_used_gb": round(swap.used / (1024**3), 1),
                "swap_total_gb": round(swap.total / (1024**3), 1),
            },
        }

    def disk_info(self) -> dict[str, Any]:
        """Get disk usage info."""
        partitions = psutil.disk_partitions()
        disks: list[dict[str, Any]] = []
        for part in partitions:
            try:
                usage = psutil.disk_usage(part.mountpoint)
                disks.append({
                    "device": part.device,
                    "mountpoint": part.mountpoint,
                    "filesystem": part.fstype,
                    "total_gb": round(usage.total / (1024**3), 1),
                    "used_gb": round(usage.used / (1024**3), 1),
                    "free_gb": round(usage.free / (1024**3), 1),
                    "percent": usage.percent,
                })
            except PermissionError:
                continue

        summary = " | ".join(
            f"{d['mountpoint']}: {d['percent']}% ({d['free_gb']} GB free)"
            for d in disks
        )
        return {"success": True, "message": f"Disks: {summary}", "data": {"disks": disks}}

    def list_processes(self) -> dict[str, Any]:
        """List running processes sorted by memory usage."""
        processes: list[dict[str, Any]] = []
        for proc in psutil.process_iter(["pid", "name", "memory_percent", "cpu_percent"]):
            try:
                info = proc.info
                if info["memory_percent"] and info["memory_percent"] > 0.1:
                    processes.append({
                        "pid": info["pid"],
                        "name": info["name"],
                        "memory_percent": round(info["memory_percent"], 1),
                        "cpu_percent": round(info["cpu_percent"] or 0, 1),
                    })
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue

        processes.sort(key=lambda x: x["memory_percent"], reverse=True)
        top = processes[:20]
        summary = ", ".join(f"{p['name']} ({p['memory_percent']}%)" for p in top[:5])
        return {
            "success": True,
            "message": f"Top processes by memory: {summary}",
            "data": {"processes": top, "total_count": len(processes)},
        }

    def execute(self, action: str, args: dict[str, Any]) -> dict[str, Any]:
        """Execute a PC control action."""
        method_map: dict[str, Any] = {
            "open_app": lambda: self.open_app(args.get("app_name", "")),
            "close_app": lambda: self.close_app(args.get("app_name", "")),
            "kill_process": lambda: self.kill_process(args.get("process_name", "")),
            "volume_up": lambda: self.volume_up(args.get("amount")),
            "volume_down": lambda: self.volume_down(args.get("amount")),
            "set_volume": lambda: self.set_volume(args.get("level", "50")),
            "mute": lambda: self.mute(),
            "unmute": lambda: self.unmute(),
            "lock_screen": lambda: self.lock_screen(),
            "shutdown": lambda: self.shutdown(),
            "shutdown_execute": lambda: self.shutdown_execute(),
            "restart": lambda: self.restart(),
            "restart_execute": lambda: self.restart_execute(),
            "battery_status": lambda: self.battery_status(),
            "system_info": lambda: self.system_info(),
            "memory_info": lambda: self.memory_info(),
            "disk_info": lambda: self.disk_info(),
            "list_processes": lambda: self.list_processes(),
        }

        handler = method_map.get(action)
        if handler:
            return handler()
        return {"success": False, "message": f"Unknown PC control action: {action}"}
