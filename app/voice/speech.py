"""Local text-to-speech and microphone capability checks.

This module does not record audio or send anything to the network.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


_FEMALE_VOICE_HINTS = (
    "female", "woman", "zira", "hazel", "heera", "kalpana",
    "sabina", "aria", "jenny", "sonia", "natasha", "irina",
    "elena", "anna",
)


def choose_preferred_voice(voices: Iterable[object]) -> object | None:
    """Choose a likely female system voice, otherwise return the first voice."""
    voice_list = list(voices)
    for voice in voice_list:
        name = str(getattr(voice, "name", "")).lower()
        if any(hint in name for hint in _FEMALE_VOICE_HINTS):
            return voice
    return voice_list[0] if voice_list else None


class SpeechOutput:
    """Windows system TTS wrapper using pyttsx3."""

    def __init__(self, rate: int = 175, volume: float = 0.9) -> None:
        import pyttsx3

        self._engine = pyttsx3.init()
        self._engine.setProperty("rate", rate)
        self._engine.setProperty("volume", max(0.0, min(1.0, volume)))
        voices = self._engine.getProperty("voices") or []
        selected = choose_preferred_voice(voices)
        if selected is not None:
            self._engine.setProperty("voice", selected.id)
        self.voice_name = getattr(selected, "name", "Tizim ovozi")

    def speak(self, text: str) -> None:
        if not text.strip():
            return
        self._engine.say(text)
        self._engine.runAndWait()


@dataclass(frozen=True)
class MicrophoneStatus:
    available: bool
    device_name: str | None
    message: str


def check_microphone() -> MicrophoneStatus:
    """Check for a default input device; this does not start recording."""
    try:
        import sounddevice as sd

        devices = sd.query_devices()
        default_input = sd.default.device[0]
        if default_input is not None and int(default_input) >= 0:
            device = devices[int(default_input)]
            if int(device.get("max_input_channels", 0)) > 0:
                name = str(device.get("name", "Noma'lum mikrofon"))
                return MicrophoneStatus(True, name, "Mikrofon topildi.")
        for device in devices:
            if int(device.get("max_input_channels", 0)) > 0:
                name = str(device.get("name", "Noma'lum mikrofon"))
                return MicrophoneStatus(True, name, "Mikrofon topildi.")
        return MicrophoneStatus(False, None, "Kirish mikrofoni topilmadi.")
    except Exception as exc:
        return MicrophoneStatus(False, None, f"Mikrofonni tekshirib bo'lmadi: {exc}")
