"""Core assistant engine - orchestrates all modules and handles commands."""

from __future__ import annotations

from typing import Any

from assistant.core.logger import ActionLogger
from assistant.core.parser import CommandParser, ParsedCommand
from assistant.core.safety import SafetyManager
from assistant.modules.automation import AutomationModule
from assistant.modules.browser import BrowserModule
from assistant.modules.file_manager import FileManagerModule
from assistant.modules.pc_control import PCControlModule
from assistant.modules.routines import RoutinesModule
from assistant.plugins.manager import PluginManager
from assistant.voice.listener import VoiceListener
from assistant.voice.speaker import VoiceSpeaker


class AssistantEngine:
    """Main engine that processes commands and delegates to modules."""

    def __init__(self) -> None:
        self.parser = CommandParser()
        self.logger = ActionLogger()
        self.safety = SafetyManager()

        # Initialize modules
        self.pc_control = PCControlModule()
        self.file_manager = FileManagerModule()
        self.browser = BrowserModule()
        self.automation = AutomationModule()
        self.routines = RoutinesModule(execute_callback=self.process_command_text)
        self.plugins = PluginManager()

        # Voice (optional)
        self.voice_listener = VoiceListener()
        self.voice_speaker = VoiceSpeaker()

        self._modules: dict[str, Any] = {
            "pc_control": self.pc_control,
            "file_manager": self.file_manager,
            "browser": self.browser,
            "automation": self.automation,
            "routines": self.routines,
        }

    def process_command_text(self, text: str) -> dict[str, Any]:
        """Process a text command and return the result."""
        parsed = self.parser.parse(text)
        return self.execute_command(parsed)

    def execute_command(self, command: ParsedCommand) -> dict[str, Any]:
        """Execute a parsed command."""
        # Record for habit detection
        self.routines.record_action(command.raw_text)

        # Handle system commands
        if command.module == "system":
            return self._handle_system_command(command)

        # Check safety for ALL actions (not just ones with path args)
        path = command.args.get("path") or command.args.get("source")
        safety_check = self.safety.check_action(command.action, path)
        if not safety_check["allowed"] and not safety_check.get("requires_confirmation"):
            self.logger.log(
                command.action, command.module, command.raw_text,
                safety_check["reason"], success=False,
            )
            return {
                "success": False,
                "message": safety_check["reason"],
                "type": "safety_blocked",
            }
        if safety_check.get("requires_confirmation"):
            self.logger.log(
                command.action, command.module, command.raw_text,
                "Requires confirmation", success=True,
            )
            return {
                "success": True,
                "message": safety_check["reason"],
                "type": "confirmation_required",
                "confirmation_id": safety_check.get("confirmation_id"),
            }

        # Execute module action
        module = self._modules.get(command.module)
        if module:
            try:
                result = module.execute(command.action, command.args)

                # If a module returns requires_confirmation, register it
                # through the safety manager to get a proper confirmation_id
                if result.get("requires_confirmation"):
                    conf_id = self.safety.request_confirmation(
                        command.action,
                        result.get("message", ""),
                    )
                    self.logger.log(
                        command.action, command.module, command.raw_text,
                        result["message"], success=True,
                    )
                    return {
                        **result,
                        "type": "confirmation_required",
                        "confirmation_id": conf_id,
                    }

                self.logger.log(
                    command.action, command.module, command.raw_text,
                    result.get("message", ""), success=result.get("success", True),
                )

                # Speak result if voice is available
                if self.voice_speaker.is_available:
                    msg = result.get("message", "")
                    if msg and len(msg) < 200:
                        self.voice_speaker.speak(msg)

                return {**result, "type": "result"}
            except Exception as e:
                error_msg = f"Error in {command.module}.{command.action}: {e}"
                self.logger.log(
                    command.action, command.module, command.raw_text,
                    error_msg, success=False,
                )
                return {"success": False, "message": error_msg, "type": "error"}

        return {
            "success": False,
            "message": f"Unknown module: {command.module}",
            "type": "error",
        }

    def confirm_action(self, confirmation_id: str) -> dict[str, Any]:
        """Confirm a pending dangerous action."""
        confirmed = self.safety.confirm(confirmation_id)
        if confirmed:
            action = confirmed["action"]
            # Execute the confirmed action
            if action == "shutdown":
                return self.pc_control.shutdown_execute()
            elif action == "restart":
                return self.pc_control.restart_execute()
            elif action == "delete_file":
                path = confirmed.get("details", {}).get("path", "")
                return self.file_manager.delete_execute(path)
            elif action == "kill_process":
                name = confirmed.get("details", {}).get("process_name", "")
                return self.pc_control.kill_process(name)
            return {"success": True, "message": f"Action '{action}' confirmed and executed"}
        return {"success": False, "message": "No pending confirmation found"}

    def deny_action(self, confirmation_id: str) -> dict[str, Any]:
        """Deny a pending action."""
        if self.safety.deny(confirmation_id):
            return {"success": True, "message": "Action cancelled"}
        return {"success": False, "message": "No pending confirmation found"}

    def _handle_system_command(self, command: ParsedCommand) -> dict[str, Any]:
        """Handle system-level commands."""
        if command.action == "help":
            return self._get_help()
        elif command.action == "show_log":
            history = self.logger.get_history(limit=20)
            return {
                "success": True,
                "message": f"Last {len(history)} actions",
                "data": {"history": history},
                "type": "result",
            }
        elif command.action == "show_settings":
            return {
                "success": True,
                "message": "Settings",
                "data": {
                    "voice_available": self.voice_listener.is_available,
                    "tts_available": self.voice_speaker.is_available,
                    "plugins": self.plugins.list_plugins(),
                    "protected_paths": self.safety.get_protected_paths(),
                },
                "type": "result",
            }
        elif command.action == "show_protected":
            paths = self.safety.get_protected_paths()
            return {
                "success": True,
                "message": f"Protected paths: {', '.join(paths) if paths else 'None'}",
                "data": {"paths": paths},
                "type": "result",
            }
        elif command.action == "protect_path":
            path = command.args.get("path", "")
            self.safety.add_protected_path(path)
            return {"success": True, "message": f"Protected: {path}", "type": "result"}
        elif command.action == "unprotect_path":
            path = command.args.get("path", "")
            self.safety.remove_protected_path(path)
            return {"success": True, "message": f"Unprotected: {path}", "type": "result"}
        elif command.action == "unknown":
            suggestions = self.parser.get_suggestions(command.args.get("text", ""))
            return {
                "success": False,
                "message": f"I didn't understand that. Try: {', '.join(suggestions[:5])}",
                "data": {"suggestions": suggestions},
                "type": "unknown",
            }

        return {"success": False, "message": "Unknown command", "type": "error"}

    def _get_help(self) -> dict[str, Any]:
        """Get help information."""
        categories = {
            "PC Control": [
                "open <app>", "close <app>", "kill <process>",
                "volume up/down", "mute/unmute", "set volume to <0-100>",
                "lock screen", "shutdown", "restart",
                "battery status", "system info", "memory info", "disk info",
                "list processes",
            ],
            "File Management": [
                "show <folder>", "move <pattern> from <src> to <dst>",
                "copy <src> to <dst>", "find <pattern>",
                "create folder <name>", "rename <old> to <new>",
                "delete <path>", "zip <path>", "unzip <path>",
                "read <file>", "file info <path>",
            ],
            "Browser": [
                "search <query>", "search YouTube for <query>",
                "go to <url>", "new tab", "close tab",
                "go back", "go forward", "refresh",
                "bookmark", "open bookmarks",
            ],
            "Automation": [
                "screenshot", "copy <text> to clipboard", "paste",
                "remind me in <N> minutes to <task>",
                "set <N>-minute timer",
                "press <keys>", "type '<text>'",
            ],
            "Routines": [
                "save routine <name>", "run <routine>",
                "show routines", "delete routine <name>",
                "schedule <routine> every <interval>",
            ],
            "System": [
                "help", "show history", "settings",
                "protect <path>", "unprotect <path>",
            ],
        }

        return {
            "success": True,
            "message": "Available commands by category",
            "data": {"categories": categories},
            "type": "help",
        }

    def get_status(self) -> dict[str, Any]:
        """Get current assistant status."""
        return {
            "voice_input": self.voice_listener.is_available,
            "voice_output": self.voice_speaker.is_available,
            "plugins_loaded": len(self.plugins.list_plugins()),
            "pending_confirmations": len(self.safety.get_pending_confirmations()),
            "active_timers": len(self.automation.get_active_timers()),
            "active_reminders": len(self.automation.get_active_reminders()),
            "routines_count": len(self.routines._routines),
            "actions_today": len(self.logger.get_history(limit=1000)),
        }
