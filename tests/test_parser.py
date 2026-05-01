"""Tests for the command parser."""

from __future__ import annotations

import pytest

from assistant.core.parser import CommandParser


@pytest.fixture
def parser() -> CommandParser:
    return CommandParser()


class TestPCControlParsing:
    def test_open_app(self, parser: CommandParser) -> None:
        result = parser.parse("open Chrome")
        assert result.module == "pc_control"
        assert result.action == "open_app"
        assert result.args["app_name"] == "Chrome"

    def test_close_app(self, parser: CommandParser) -> None:
        result = parser.parse("close Spotify")
        assert result.module == "pc_control"
        assert result.action == "close_app"
        assert result.args["app_name"] == "Spotify"

    def test_kill_process(self, parser: CommandParser) -> None:
        result = parser.parse("kill Notepad")
        assert result.module == "pc_control"
        assert result.action == "kill_process"
        assert result.args["process_name"] == "Notepad"

    def test_volume_up(self, parser: CommandParser) -> None:
        result = parser.parse("volume up")
        assert result.module == "pc_control"
        assert result.action == "volume_up"

    def test_volume_down_amount(self, parser: CommandParser) -> None:
        result = parser.parse("volume down 20")
        assert result.module == "pc_control"
        assert result.action == "volume_down"
        assert result.args.get("amount") == "20"

    def test_set_volume(self, parser: CommandParser) -> None:
        result = parser.parse("set volume to 50")
        assert result.module == "pc_control"
        assert result.action == "set_volume"
        assert result.args["level"] == "50"

    def test_mute(self, parser: CommandParser) -> None:
        result = parser.parse("mute")
        assert result.module == "pc_control"
        assert result.action == "mute"

    def test_unmute(self, parser: CommandParser) -> None:
        result = parser.parse("unmute")
        assert result.module == "pc_control"
        assert result.action == "unmute"

    def test_lock_screen(self, parser: CommandParser) -> None:
        result = parser.parse("lock my screen")
        assert result.module == "pc_control"
        assert result.action == "lock_screen"

    def test_shutdown(self, parser: CommandParser) -> None:
        result = parser.parse("shut down")
        assert result.module == "pc_control"
        assert result.action == "shutdown"

    def test_restart(self, parser: CommandParser) -> None:
        result = parser.parse("restart")
        assert result.module == "pc_control"
        assert result.action == "restart"

    def test_battery_status(self, parser: CommandParser) -> None:
        result = parser.parse("battery status")
        assert result.module == "pc_control"
        assert result.action == "battery_status"

    def test_system_info(self, parser: CommandParser) -> None:
        result = parser.parse("system info")
        assert result.module == "pc_control"
        assert result.action == "system_info"

    def test_memory_info(self, parser: CommandParser) -> None:
        result = parser.parse("check memory usage")
        assert result.module == "pc_control"
        assert result.action == "memory_info"

    def test_disk_info(self, parser: CommandParser) -> None:
        result = parser.parse("disk space")
        assert result.module == "pc_control"
        assert result.action == "disk_info"

    def test_list_processes(self, parser: CommandParser) -> None:
        result = parser.parse("list running processes")
        assert result.module == "pc_control"
        assert result.action == "list_processes"


class TestFileManagementParsing:
    def test_list_dir(self, parser: CommandParser) -> None:
        result = parser.parse("show my Downloads folder")
        assert result.module == "file_manager"
        assert result.action == "list_dir"

    def test_find_files(self, parser: CommandParser) -> None:
        result = parser.parse("find pictures from last week")
        assert result.module == "file_manager"
        assert result.action == "find_files"

    def test_create_folder(self, parser: CommandParser) -> None:
        result = parser.parse("create a new folder called Work")
        assert result.module == "file_manager"
        assert result.action == "create_folder"
        assert result.args["name"] == "Work"

    def test_zip_folder(self, parser: CommandParser) -> None:
        result = parser.parse("zip my project folder")
        assert result.module == "file_manager"
        assert result.action == "zip_folder"


class TestBrowserParsing:
    def test_search_youtube(self, parser: CommandParser) -> None:
        result = parser.parse("search YouTube for cat videos")
        assert result.module == "browser"
        assert result.action == "search_youtube"
        assert result.args["query"] == "cat videos"

    def test_search_google(self, parser: CommandParser) -> None:
        result = parser.parse("search for python tutorials")
        assert result.module == "browser"
        assert result.action == "search_google"
        assert "python tutorials" in result.args["query"]

    def test_open_url(self, parser: CommandParser) -> None:
        result = parser.parse("go to gmail.com")
        assert result.module == "browser"
        assert result.action == "open_url"
        assert "gmail.com" in result.args["url"]

    def test_new_tab(self, parser: CommandParser) -> None:
        result = parser.parse("open a new tab")
        assert result.module == "browser"
        assert result.action == "new_tab"

    def test_close_tab(self, parser: CommandParser) -> None:
        result = parser.parse("close this tab")
        assert result.module == "browser"
        assert result.action == "close_tab"

    def test_go_back(self, parser: CommandParser) -> None:
        result = parser.parse("go back")
        assert result.module == "browser"
        assert result.action == "go_back"

    def test_refresh(self, parser: CommandParser) -> None:
        result = parser.parse("refresh the page")
        assert result.module == "browser"
        assert result.action == "refresh"


class TestAutomationParsing:
    def test_screenshot(self, parser: CommandParser) -> None:
        result = parser.parse("take a screenshot")
        assert result.module == "automation"
        assert result.action == "screenshot"

    def test_reminder(self, parser: CommandParser) -> None:
        result = parser.parse("remind me in 10 minutes to stand up")
        assert result.module == "automation"
        assert result.action == "set_reminder"
        assert result.args["time_value"] == "10"
        assert "minute" in result.args["time_unit"]
        assert result.args["message"] == "stand up"

    def test_timer(self, parser: CommandParser) -> None:
        result = parser.parse("set a 5-minute timer")
        assert result.module == "automation"
        assert result.action == "set_timer"
        assert result.args["duration"] == "5"

    def test_press_keys(self, parser: CommandParser) -> None:
        result = parser.parse("press Ctrl+S")
        assert result.module == "automation"
        assert result.action == "press_keys"
        assert "Ctrl+S" in result.args["keys"]


class TestRoutineParsing:
    def test_show_routines(self, parser: CommandParser) -> None:
        result = parser.parse("show my routines")
        assert result.module == "routines"
        assert result.action == "list_routines"

    def test_run_routine(self, parser: CommandParser) -> None:
        result = parser.parse("start my day")
        assert result.module == "routines"
        assert result.action == "run_routine"


class TestSystemParsing:
    def test_help(self, parser: CommandParser) -> None:
        result = parser.parse("help")
        assert result.module == "system"
        assert result.action == "help"

    def test_show_history(self, parser: CommandParser) -> None:
        result = parser.parse("show history")
        assert result.module == "system"
        assert result.action == "show_log"

    def test_unknown_command(self, parser: CommandParser) -> None:
        result = parser.parse("asdfghjkl random gibberish")
        assert result.module == "system"
        assert result.action == "unknown"

    def test_empty_input(self, parser: CommandParser) -> None:
        result = parser.parse("")
        assert result.confidence == 0.0

    def test_suggestions(self, parser: CommandParser) -> None:
        suggestions = parser.get_suggestions("open")
        assert any("open" in s.lower() for s in suggestions)

    def test_suggestions_empty(self, parser: CommandParser) -> None:
        suggestions = parser.get_suggestions("")
        assert len(suggestions) > 0


class TestSafety:
    def test_protected_paths(self) -> None:
        import os
        import tempfile

        from assistant.core.safety import SafetyManager

        with tempfile.TemporaryDirectory() as tmpdir:
            config = os.path.join(tmpdir, "safety.json")
            manager = SafetyManager(config_path=config)

            assert not manager.is_path_protected(os.path.join(tmpdir, "test.txt"))

            manager.add_protected_path(tmpdir)
            assert manager.is_path_protected(os.path.join(tmpdir, "test.txt"))

            manager.remove_protected_path(tmpdir)
            assert not manager.is_path_protected(os.path.join(tmpdir, "test.txt"))

    def test_system_paths_protected(self) -> None:
        import os
        import tempfile

        from assistant.core.safety import SafetyManager

        with tempfile.TemporaryDirectory() as tmpdir:
            config = os.path.join(tmpdir, "safety.json")
            manager = SafetyManager(config_path=config)
            assert manager.is_path_protected("/usr/bin/test")
            assert manager.is_path_protected("/etc/passwd")

    def test_confirmation_flow(self) -> None:
        import os
        import tempfile

        from assistant.core.safety import SafetyManager

        with tempfile.TemporaryDirectory() as tmpdir:
            config = os.path.join(tmpdir, "safety.json")
            manager = SafetyManager(config_path=config)

            assert manager.needs_confirmation("shutdown")
            assert manager.needs_confirmation("delete_file")
            assert not manager.needs_confirmation("open_app")

            conf_id = manager.request_confirmation("shutdown", "Shutdown the computer")
            assert conf_id in manager.get_pending_confirmations()

            result = manager.confirm(conf_id)
            assert result is not None
            assert result["action"] == "shutdown"


class TestLogger:
    def test_log_and_retrieve(self) -> None:
        import tempfile

        from assistant.core.logger import ActionLogger

        with tempfile.TemporaryDirectory() as tmpdir:
            logger = ActionLogger(log_dir=tmpdir)
            logger.log("open_app", "pc_control", "open Chrome", "Opened Chrome", success=True)
            logger.log("screenshot", "automation", "screenshot", "Screenshot saved", success=True)

            history = logger.get_history(limit=10)
            assert len(history) == 2
            assert history[0]["action"] == "open_app"
            assert history[1]["action"] == "screenshot"

    def test_filter_by_module(self) -> None:
        import tempfile

        from assistant.core.logger import ActionLogger

        with tempfile.TemporaryDirectory() as tmpdir:
            logger = ActionLogger(log_dir=tmpdir)
            logger.log("open_app", "pc_control", "open Chrome", "OK")
            logger.log("screenshot", "automation", "screenshot", "OK")
            logger.log("close_app", "pc_control", "close Chrome", "OK")

            pc_history = logger.get_history(limit=10, module="pc_control")
            assert len(pc_history) == 2
