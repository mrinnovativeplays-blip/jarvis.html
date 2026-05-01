"""Voice input - speech recognition."""

from __future__ import annotations

from typing import Any


class VoiceListener:
    """Handles voice input using speech recognition."""

    def __init__(self) -> None:
        self._recognizer: Any = None
        self._microphone: Any = None
        self._is_listening = False
        self._available = False
        self._init_speech()

    def _init_speech(self) -> None:
        """Initialize speech recognition if available."""
        try:
            import speech_recognition as sr

            self._recognizer = sr.Recognizer()
            self._microphone = sr.Microphone()
            self._available = True

            # Adjust for ambient noise
            with self._microphone as source:
                self._recognizer.adjust_for_ambient_noise(source, duration=0.5)
        except (ImportError, OSError):
            self._available = False

    @property
    def is_available(self) -> bool:
        return self._available

    def listen(self, timeout: int = 5) -> dict[str, Any]:
        """Listen for voice input and return transcribed text."""
        if not self._available:
            return {
                "success": False,
                "message": "Voice input not available. Install: pip install SpeechRecognition pyaudio",
            }

        import speech_recognition as sr

        try:
            self._is_listening = True
            with self._microphone as source:
                audio = self._recognizer.listen(source, timeout=timeout, phrase_time_limit=10)

            # Try Google Speech Recognition (free, no API key)
            try:
                text = self._recognizer.recognize_google(audio)
                return {"success": True, "text": text, "engine": "google"}
            except sr.UnknownValueError:
                return {"success": False, "message": "Could not understand audio"}
            except sr.RequestError:
                # Fallback to sphinx (offline)
                try:
                    text = self._recognizer.recognize_sphinx(audio)
                    return {"success": True, "text": text, "engine": "sphinx"}
                except Exception:
                    return {"success": False, "message": "Speech recognition service unavailable"}
        except Exception as e:
            return {"success": False, "message": f"Listening error: {e}"}
        finally:
            self._is_listening = False

    def stop(self) -> None:
        """Stop listening."""
        self._is_listening = False
