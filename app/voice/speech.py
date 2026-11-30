"""Offline Windows speech output using installed SAPI voices."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


_FEMALE_VOICE_HINTS = (
    "female", "woman", "zira", "hazel", "heera", "kalpana",
    "sabina", "aria", "jenny", "sonia", "natasha", "irina",
)


def _is_uzbek_voice(voice: object) -> bool:
    name = str(getattr(voice, "name", "")).lower()
    languages = getattr(voice, "languages", ()) or ()
    language_data = " ".join(str(item).lower() for item in languages)
    combined = f"{name} {language_data}"
    return any(token in combined for token in ("uzbek", "uz-uz", "0443", "0x443"))


def choose_preferred_voice(voices: Iterable[object]) -> object | None:
    voice_list = list(voices)
    if not voice_list:
        return None
    for voice in voice_list:
        if _is_uzbek_voice(voice):
            return voice
    for voice in voice_list:
        name = str(getattr(voice, "name", "")).lower()
        if any(hint in name for hint in _FEMALE_VOICE_HINTS):
            return voice
    return voice_list[0]


class SpeechOutput:
    """Local text-to-speech through Windows voices; no network or pygame."""

    def __init__(self, rate: int = 175, volume: float = 0.9) -> None:
        import pyttsx3

        self._engine = pyttsx3.init()
        self._engine.setProperty("rate", rate)
        self._engine.setProperty("volume", max(0.0, min(1.0, volume)))
        selected = choose_preferred_voice(self._engine.getProperty("voices") or [])
        if selected is None:
            self.voice_name = "Windows standart ovozi"
            self.uzbek_voice_available = False
        else:
            self._engine.setProperty("voice", selected.id)
            self.voice_name = str(selected.name)
            self.uzbek_voice_available = _is_uzbek_voice(selected)

    def speak(self, text: str) -> None:
        if text and text.strip():
            self._engine.say(text.strip())
            self._engine.runAndWait()


@dataclass(frozen=True)
class MicrophoneStatus:
    available: bool
    device_name: str | None
    message: str


def check_microphone() -> MicrophoneStatus:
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
