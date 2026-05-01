# Desktop Assistant

A personal AI desktop assistant with a modern web UI. Control your PC, manage files, browse the web, automate tasks, and build custom routines — all through natural language commands (text or voice).

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green)
![License](https://img.shields.io/badge/License-MIT-yellow)

## Features

### PC Control
- Open/close applications by name
- Volume control (up, down, mute, set level)
- Lock screen, shutdown, restart (with confirmation)
- System info: CPU, RAM, disk, battery, processes

### File Management
- List directory contents
- Move, copy, rename, delete files (with safety confirmations)
- Find files by name or type
- Create folders, zip/unzip archives
- Read text file contents

### Browser Control
- Search Google, YouTube
- Navigate to URLs
- Tab management (new, close, back, forward, refresh)
- Bookmark management

### Automation
- Take screenshots
- Clipboard operations (copy/paste)
- Set reminders with desktop notifications
- Set countdown timers
- Simulate keyboard shortcuts and text input

### Routines & Habits
- Save multi-step command sequences as named routines
- Run routines with a single command
- Schedule routines (every N minutes, daily, weekly)
- Automatic habit detection from usage patterns
- "Start My Day" style one-command workflows

### Safety & Security
- Dangerous actions require explicit confirmation
- Protected folders that the assistant won't touch
- System paths are always protected
- Full action logging for transparency
- Never deletes or modifies without asking

### Plugin System
- Drop Python files in `~/.desktop-assistant/plugins/`
- Auto-discovered on startup
- Reload without restart
- Example weather plugin included

### Voice Control
- Voice input via Web Speech API (in browser)
- Server-side speech recognition (optional, with SpeechRecognition)
- Text-to-speech responses (optional, with pyttsx3)

## Quick Start

### Prerequisites
- Python 3.10+
- pip

### Installation

```bash
# Clone the repository
git clone https://github.com/YOUR_USERNAME/desktop-assistant.git
cd desktop-assistant

# Install dependencies
pip install -e .

# (Optional) Install voice support
pip install -e ".[voice]"

# (Optional) Install dev tools
pip install -e ".[dev]"
```

### Running

```bash
# Start the assistant
desktop-assistant

# Or run directly
python -m assistant.main
```

The assistant starts a web server at **http://localhost:8765**. Open it in your browser to use the full UI.

### Using the Assistant

**Web UI:**
- Open http://localhost:8765 in your browser
- Type commands in the command bar or click quick action buttons
- Use Alt+Space to focus the command input from anywhere
- Click the microphone button for voice input

**Example Commands:**
```
open Chrome
system info
show my Downloads folder
find pictures
move all PDFs from Downloads to Documents
search YouTube for cat videos
take a screenshot
remind me in 10 minutes to stand up
set a 5-minute timer
press Ctrl+S
help
```

**Routines:**
```
save routine called "Start My Day"
  → open Chrome
  → go to gmail.com
  → open slack

run Start My Day
schedule "Start My Day" every day
show routines
```

## Architecture

```
desktop-assistant/
├── assistant/
│   ├── main.py              # Entry point
│   ├── server.py            # FastAPI server + WebSocket
│   ├── core/
│   │   ├── engine.py        # Main orchestrator
│   │   ├── parser.py        # NL command parser (regex-based)
│   │   ├── safety.py        # Safety manager
│   │   └── logger.py        # Action logger
│   ├── modules/
│   │   ├── pc_control.py    # App/volume/power/system control
│   │   ├── file_manager.py  # File operations
│   │   ├── browser.py       # Browser control
│   │   ├── automation.py    # Screenshots/clipboard/timers
│   │   └── routines.py      # Routine & habit management
│   ├── voice/
│   │   ├── listener.py      # Speech recognition
│   │   └── speaker.py       # Text-to-speech
│   └── plugins/
│       └── manager.py       # Plugin loader
├── frontend/
│   ├── index.html           # Main UI
│   ├── styles.css           # Styles
│   └── favicon.svg          # App icon
├── plugins/
│   └── example_plugin.py    # Example plugin
├── tests/
│   └── test_parser.py       # Parser + safety + logger tests
├── pyproject.toml            # Project config
└── README.md
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | Web UI |
| GET | `/api/status` | Assistant status |
| POST | `/api/command` | Execute a command |
| POST | `/api/confirm` | Confirm/deny pending action |
| GET | `/api/help` | Help information |
| GET | `/api/history` | Action history |
| GET | `/api/suggestions?q=...` | Command suggestions |
| GET | `/api/routines` | List routines |
| POST | `/api/routines` | Save routine |
| POST | `/api/routines/{name}/run` | Run routine |
| DELETE | `/api/routines/{name}` | Delete routine |
| GET | `/api/system/info` | System info |
| GET | `/api/system/processes` | Running processes |
| GET | `/api/system/battery` | Battery status |
| GET | `/api/system/memory` | Memory info |
| GET | `/api/system/disk` | Disk info |
| GET | `/api/safety/protected` | Protected paths |
| POST | `/api/safety/protect` | Add protected path |
| GET | `/api/plugins` | List plugins |
| WS | `/ws` | WebSocket for real-time commands |

## Creating Plugins

Create a `.py` file in `~/.desktop-assistant/plugins/`:

```python
class MyPlugin:
    name = "my_plugin"
    description = "Description of what it does"
    commands = ["command1", "command2"]

    def execute(self, action: str, args: dict) -> dict:
        if action == "command1":
            return {"success": True, "message": "Done!"}
        return {"success": False, "message": f"Unknown: {action}"}
```

The assistant auto-discovers and loads it.

## Development

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest tests/ -v

# Lint
ruff check assistant/ tests/

# Format
ruff format assistant/ tests/
```

## Platform Support

| Feature | Linux | macOS | Windows |
|---------|-------|-------|---------|
| App control | Yes | Yes | Yes |
| Volume | Yes (amixer) | Yes (osascript) | Yes (PowerShell) |
| Lock screen | Yes | Yes | Yes |
| File management | Yes | Yes | Yes |
| Browser | Yes | Yes | Yes |
| Screenshots | Yes (scrot/gnome) | Yes | Yes |
| Clipboard | Yes (xclip) | Yes (pbcopy) | Yes (clip) |
| Key simulation | Yes (xdotool) | Yes | Partial |
| Voice (browser) | Chrome | Chrome | Chrome |
| Notifications | Yes (notify-send) | Yes | Partial |

## License

MIT License - see [LICENSE](LICENSE) for details.
