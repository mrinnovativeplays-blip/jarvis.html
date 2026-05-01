"""Natural language command parser for the desktop assistant."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ParsedCommand:
    """Represents a parsed user command."""

    module: str
    action: str
    args: dict[str, Any] = field(default_factory=dict)
    raw_text: str = ""
    confidence: float = 1.0


class CommandParser:
    """Parses natural language commands into structured actions."""

    def __init__(self) -> None:
        self._patterns: list[tuple[re.Pattern[str], str, str, list[str]]] = []
        self._register_patterns()

    def _register_patterns(self) -> None:
        """Register all command patterns.

        IMPORTANT: Order matters! More specific patterns must come before
        generic catch-all patterns (e.g. 'close tab' before 'close <app>').
        """
        patterns = [
            # ---- High-priority specific matches (before generic catch-alls) ----

            # System (must be before file_manager's "show" catch-all)
            (r"^help$", "system", "help", []),
            (r"(?:show\s+)?(?:action\s+)?(?:history|log)$", "system", "show_log", []),
            (r"(?:show\s+)?settings?$", "system", "show_settings", []),
            (r"(?:show\s+)?(?:protected|safe)\s+(?:folders?|paths?)", "system", "show_protected", []),
            (r"^protect\s+(.+)", "system", "protect_path", ["path"]),
            (r"^unprotect\s+(.+)", "system", "unprotect_path", ["path"]),

            # Routines (must be before generic "show" and "run/start")
            (r"(?:show|list)\s+(?:my\s+)?routines?$", "routines", "list_routines", []),
            (r"(?:save|create)\s+routine\s+(?:called\s+)?['\"]?(.+?)['\"]?(?:\s+as\s+(.+))?$", "routines", "save_routine", ["name", "steps"]),
            (r"delete\s+routine\s+['\"]?(.+?)['\"]?$", "routines", "delete_routine", ["name"]),
            (r"schedule\s+['\"]?(.+?)['\"]?\s+(?:every\s+)?(.+)", "routines", "schedule_routine", ["name", "schedule"]),
            (r"(?:start|begin)\s+(?:my\s+)?(?:day|morning)$", "routines", "run_routine", ["name"]),

            # Browser (specific commands before generic open/close)
            (r"search\s+(?:youtube|yt)\s+(?:for\s+)?(.+)", "browser", "search_youtube", ["query"]),
            (r"search\s+(?:google\s+)?(?:for\s+)?(.+)", "browser", "search_google", ["query"]),
            (r"(?:go\s+to|visit|navigate\s+to|open)\s+(https?://\S+|[\w.-]+\.(?:com|org|net|io|dev|ai|co|me)\S*)", "browser", "open_url", ["url"]),
            (r"(?:open\s+)?(?:a\s+)?new\s+tab", "browser", "new_tab", []),
            (r"close\s+(?:this\s+)?tab$", "browser", "close_tab", []),
            (r"^go\s+back$", "browser", "go_back", []),
            (r"^go\s+forward$", "browser", "go_forward", []),
            (r"refresh(?:\s+(?:the\s+)?page)?$", "browser", "refresh", []),
            (r"bookmark\s+(?:this\s+)?(?:page)?$", "browser", "bookmark", []),
            (r"(?:open|show)\s+(?:my\s+)?bookmarks?$", "browser", "open_bookmarks", []),

            # PC Control (volume/mute must have unmute before mute)
            (r"volume\s+up(?:\s+(\d+))?", "pc_control", "volume_up", ["amount"]),
            (r"volume\s+down(?:\s+(\d+))?", "pc_control", "volume_down", ["amount"]),
            (r"(?:set\s+)?volume\s+(?:to\s+)?(\d+)", "pc_control", "set_volume", ["level"]),
            (r"^unmute(?:\s+volume)?$", "pc_control", "unmute", []),
            (r"^mute(?:\s+volume)?$", "pc_control", "mute", []),
            (r"lock\s+(?:my\s+)?(?:screen|computer|pc)", "pc_control", "lock_screen", []),
            (r"shut\s*down|power\s+off", "pc_control", "shutdown", []),
            (r"^(?:restart|reboot)$", "pc_control", "restart", []),
            (r"(?:check\s+)?(?:battery|power)\s*(?:status|level)?$", "pc_control", "battery_status", []),
            (r"(?:check\s+)?(?:system|pc)\s*(?:info|status|stats)$", "pc_control", "system_info", []),
            (r"(?:check\s+)?(?:memory|ram)\s*(?:usage)?$", "pc_control", "memory_info", []),
            (r"(?:check\s+)?(?:disk|storage)\s*(?:space|usage)?$", "pc_control", "disk_info", []),
            (r"(?:list|show)\s+(?:running\s+)?(?:processes|apps|programs)$", "pc_control", "list_processes", []),
            (r"kill\s+(.+)", "pc_control", "kill_process", ["process_name"]),

            # Automation
            (r"(?:take\s+(?:a\s+)?)?screenshot", "automation", "screenshot", []),
            (r"(?:copy|clip)\s+(?:this\s+)?(?:text\s+)?(.+?)(?:\s+to\s+clipboard)?$", "automation", "copy_to_clipboard", ["text"]),
            (r"^paste$", "automation", "paste", []),
            (r"remind\s+me\s+(?:in\s+)?(\d+)\s+(minutes?|hours?|seconds?)\s+(?:to\s+)?(.+)", "automation", "set_reminder", ["time_value", "time_unit", "message"]),
            (r"(?:set\s+)?(?:a\s+)?(\d+)[\s-]*(minute|hour|second)\s+timer", "automation", "set_timer", ["duration", "unit"]),
            (r"(?:set\s+)?timer\s+(?:for\s+)?(\d+)\s+(minutes?|hours?|seconds?)", "automation", "set_timer", ["duration", "unit"]),
            (r"press\s+(.+)", "automation", "press_keys", ["keys"]),
            (r"type\s+'([^']+)'|type\s+\"([^\"]+)\"|type\s+(.+?)(?:\s+in\s+.+)?$", "automation", "type_text", ["text1", "text2", "text3"]),

            # File Management (generic "show/list" catch-all must be LAST)
            (r"move\s+(?:all\s+)?(.+?)\s+(?:from\s+)?(.+?)\s+to\s+(.+)", "file_manager", "move_files", ["pattern", "source", "destination"]),
            (r"copy\s+(.+?)\s+to\s+(.+)", "file_manager", "copy_file", ["source", "destination"]),
            (r"find\s+(.+?)(?:\s+from\s+(.+))?$", "file_manager", "find_files", ["pattern", "location"]),
            (r"create\s+(?:a\s+)?(?:new\s+)?folder\s+(?:called\s+)?(.+)", "file_manager", "create_folder", ["name"]),
            (r"rename\s+(.+?)\s+to\s+(.+)", "file_manager", "rename", ["old_name", "new_name"]),
            (r"delete\s+(.+)", "file_manager", "delete_file", ["path"]),
            (r"zip\s+(?:my\s+)?(.+?)(?:\s+folder)?$", "file_manager", "zip_folder", ["path"]),
            (r"unzip\s+(.+)", "file_manager", "unzip", ["path"]),
            (r"(?:read|show\s+contents?\s+of)\s+(.+)", "file_manager", "read_file", ["path"]),
            (r"(?:file|folder)\s+(?:size|info)\s+(?:of\s+)?(.+)", "file_manager", "file_info", ["path"]),

            # ---- Generic catch-alls (LAST) ----
            (r"^open\s+(.+)", "pc_control", "open_app", ["app_name"]),
            (r"^close\s+(.+)", "pc_control", "close_app", ["app_name"]),
            (r"(?:run|start|execute)\s+(?:routine\s+)?['\"]?(.+?)['\"]?$", "routines", "run_routine", ["name"]),
            (r"(?:show|list|ls)\s+(?:my\s+)?(.+?)(?:\s+folder)?$", "file_manager", "list_dir", ["path"]),
        ]

        for pattern_str, module, action, arg_names in patterns:
            self._patterns.append(
                (re.compile(pattern_str, re.IGNORECASE), module, action, arg_names)
            )

    def parse(self, text: str) -> ParsedCommand:
        """Parse a natural language command into a structured command."""
        text = text.strip()
        if not text:
            return ParsedCommand(module="system", action="help", raw_text=text, confidence=0.0)

        for pattern, module, action, arg_names in self._patterns:
            match = pattern.search(text)
            if match:
                args: dict[str, Any] = {}
                groups = match.groups()
                for i, name in enumerate(arg_names):
                    if i < len(groups) and groups[i] is not None:
                        args[name] = groups[i].strip()

                # Handle type_text special case (multiple capture groups)
                if action == "type_text":
                    typed = args.get("text1") or args.get("text2") or args.get("text3", "")
                    args = {"text": typed}

                return ParsedCommand(
                    module=module,
                    action=action,
                    args=args,
                    raw_text=text,
                    confidence=0.9,
                )

        # Fallback: try AI parsing or return unknown
        return ParsedCommand(
            module="system",
            action="unknown",
            args={"text": text},
            raw_text=text,
            confidence=0.3,
        )

    def get_suggestions(self, partial: str) -> list[str]:
        """Get command suggestions based on partial input."""
        suggestions = [
            "open Chrome",
            "close Spotify",
            "volume up",
            "volume down",
            "mute",
            "lock my screen",
            "shut down",
            "system info",
            "battery status",
            "show my Downloads folder",
            "move all PDFs from Downloads to Documents",
            "find pictures from last week",
            "create a new folder called Work",
            "zip my project folder",
            "search YouTube for cat videos",
            "go to gmail.com",
            "take a screenshot",
            "remind me in 10 minutes to stand up",
            "set a 5-minute timer",
            "start my day",
            "show routines",
            "show history",
            "help",
        ]
        if not partial:
            return suggestions[:10]
        lower = partial.lower()
        return [s for s in suggestions if lower in s.lower()][:10]
