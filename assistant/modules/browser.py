"""Browser control module - search, navigate, manage tabs."""

from __future__ import annotations

import platform
import subprocess
import urllib.parse
import webbrowser
from typing import Any


class BrowserModule:
    """Controls web browser: search, navigate, open/close tabs, bookmarks."""

    def __init__(self) -> None:
        self._platform = platform.system().lower()

    def _open_in_browser(self, url: str) -> dict[str, Any]:
        """Open a URL in the default browser."""
        try:
            webbrowser.open(url)
            return {"success": True, "message": f"Opened: {url}", "data": {"url": url}}
        except Exception as e:
            return {"success": False, "message": f"Failed to open browser: {e}"}

    def search_google(self, query: str) -> dict[str, Any]:
        """Search Google for a query."""
        encoded = urllib.parse.quote_plus(query)
        url = f"https://www.google.com/search?q={encoded}"
        result = self._open_in_browser(url)
        if result["success"]:
            result["message"] = f"Searching Google for: {query}"
        return result

    def search_youtube(self, query: str) -> dict[str, Any]:
        """Search YouTube for a query."""
        encoded = urllib.parse.quote_plus(query)
        url = f"https://www.youtube.com/results?search_query={encoded}"
        result = self._open_in_browser(url)
        if result["success"]:
            result["message"] = f"Searching YouTube for: {query}"
        return result

    def open_url(self, url: str) -> dict[str, Any]:
        """Open a specific URL."""
        cleaned = url.strip()
        if not cleaned.startswith(("http://", "https://")):
            cleaned = "https://" + cleaned
        return self._open_in_browser(cleaned)

    def new_tab(self) -> dict[str, Any]:
        """Open a new browser tab."""
        try:
            webbrowser.open_new_tab("about:blank")
            return {"success": True, "message": "Opened new tab"}
        except Exception as e:
            return {"success": False, "message": f"Failed to open new tab: {e}"}

    def close_tab(self) -> dict[str, Any]:
        """Close the current browser tab using keyboard shortcut."""
        return self._send_browser_shortcut("close_tab", "Closed current tab")

    def go_back(self) -> dict[str, Any]:
        """Go back in browser history."""
        return self._send_browser_shortcut("go_back", "Went back")

    def go_forward(self) -> dict[str, Any]:
        """Go forward in browser history."""
        return self._send_browser_shortcut("go_forward", "Went forward")

    def refresh(self) -> dict[str, Any]:
        """Refresh the current page."""
        return self._send_browser_shortcut("refresh", "Refreshed page")

    def bookmark(self) -> dict[str, Any]:
        """Bookmark the current page."""
        return self._send_browser_shortcut("bookmark", "Bookmarked current page")

    def open_bookmarks(self) -> dict[str, Any]:
        """Open bookmarks manager."""
        return self._send_browser_shortcut("open_bookmarks", "Opened bookmarks")

    def _send_browser_shortcut(self, action: str, success_msg: str) -> dict[str, Any]:
        """Send a keyboard shortcut to the browser."""
        shortcut_map = {
            "close_tab": "ctrl+w",
            "go_back": "alt+Left",
            "go_forward": "alt+Right",
            "refresh": "F5",
            "bookmark": "ctrl+d",
            "open_bookmarks": "ctrl+shift+o",
            "new_tab": "ctrl+t",
        }

        shortcut = shortcut_map.get(action, "")
        if not shortcut:
            return {"success": False, "message": f"Unknown browser action: {action}"}

        try:
            if self._platform == "linux":
                subprocess.run(
                    ["xdotool", "key", shortcut.replace("ctrl", "ctrl").replace("alt", "alt")],
                    capture_output=True,
                    timeout=5,
                )
            elif self._platform == "darwin":
                keys = shortcut.replace("ctrl", "command")
                script = f'tell application "System Events" to keystroke "{keys}"'
                subprocess.run(["osascript", "-e", script], capture_output=True, timeout=5)
            elif self._platform == "windows":
                # Use PowerShell with WScript.Shell
                ps_keys = shortcut.replace("ctrl+", "^").replace("alt+", "%")
                subprocess.run(
                    ["powershell", "-c", f'(New-Object -ComObject WScript.Shell).SendKeys("{ps_keys}")'],
                    capture_output=True,
                    timeout=5,
                )
            return {"success": True, "message": success_msg}
        except subprocess.TimeoutExpired:
            return {"success": False, "message": f"Timeout sending shortcut for: {action}"}
        except FileNotFoundError:
            return {"success": False, "message": "Required tool not found for browser control (install xdotool on Linux)"}
        except Exception as e:
            return {"success": False, "message": f"Failed: {e}"}

    def execute(self, action: str, args: dict[str, Any]) -> dict[str, Any]:
        """Execute a browser action."""
        method_map: dict[str, Any] = {
            "search_google": lambda: self.search_google(args.get("query", "")),
            "search_youtube": lambda: self.search_youtube(args.get("query", "")),
            "open_url": lambda: self.open_url(args.get("url", "")),
            "new_tab": lambda: self.new_tab(),
            "close_tab": lambda: self.close_tab(),
            "go_back": lambda: self.go_back(),
            "go_forward": lambda: self.go_forward(),
            "refresh": lambda: self.refresh(),
            "bookmark": lambda: self.bookmark(),
            "open_bookmarks": lambda: self.open_bookmarks(),
        }

        handler = method_map.get(action)
        if handler:
            return handler()
        return {"success": False, "message": f"Unknown browser action: {action}"}
