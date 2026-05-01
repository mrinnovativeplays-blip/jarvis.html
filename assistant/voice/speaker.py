"""Voice output - text to speech."""

from __future__ import annotations

import threading
from typing import Any


class VoiceSpeaker:
    """Handles text-to-speech output."""

    def __init__(self) -> None:
        self._engine: Any = None
        self._available = False
        self._speaking = False
        self._lock = threading.Lock()
        self._init_tts()

    def _init_tts(self) -> None:
        """Initialize TTS engine if available."""
        try:
            import pyttsx3

            self._engine = pyttsx3.init()
            self._engine.setProperty("rate", 175)
            self._engine.setProperty("volume", 0.9)
            self._available = True
        except (ImportError, RuntimeError, OSError):
            self._available = False

    @property
    def is_available(self) -> bool:
        return self._available

    def speak(self, text: str) -> dict[str, Any]:
        """Speak text aloud."""
        if not self._available:
            return {
                "success": False,
                "message": "TTS not available. Install: pip install pyttsx3",
            }

        def _do_speak() -> None:
            with self._lock:
                self._speaking = True
                try:
                    self._engine.say(text)
                    self._engine.runAndWait()
                finally:
                    self._speaking = False

        thread = threading.Thread(target=_do_speak, daemon=True)
        thread.start()

        return {"success": True, "message": f"Speaking: {text[:50]}..."}

    def stop(self) -> None:
        """Stop speaking."""
        if self._available and self._speaking:
            try:
                self._engine.stop()
            except Exception:
                pass
            self._speaking = False

    def set_rate(self, rate: int) -> None:
        """Set speech rate (words per minute)."""
        if self._available:
            self._engine.setProperty("rate", rate)

    def set_volume(self, volume: float) -> None:
        """Set speech volume (0.0 to 1.0)."""
        if self._available:
            self._engine.setProperty("volume", max(0.0, min(1.0, volume)))
