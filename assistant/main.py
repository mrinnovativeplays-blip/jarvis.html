"""Main entry point for the desktop assistant."""

from __future__ import annotations

import uvicorn

from assistant.server import create_app


def main() -> None:
    """Start the assistant server."""
    app = create_app()
    uvicorn.run(app, host="0.0.0.0", port=8765, log_level="info")


if __name__ == "__main__":
    main()
