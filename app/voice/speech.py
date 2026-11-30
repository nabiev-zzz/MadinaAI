"""Uzbek neural speech output with a local Windows SAPI fallback."""
from __future__ import annotations

import array
import asyncio
import os
import tempfile
import threading
from dataclasses import dataclass
from pathlib import Path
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


def edge_rate(rate: int) -> str:
    """Convert the legacy SAPI words-per-minute setting to Edge TTS percent."""
    percent = round((max(80, min(300, rate)) / 175 - 1) * 100)
    percent = max(-50, min(50, percent))
    return f"{percent:+d}%"


def edge_volume(volume: float) -> str:
    percent = round((max(0.0, min(1.0, volume)) - 1.0) * 100)
    return f"{percent:+d}%"


class SpeechOutput:
    """Speak with Microsoft's Uzbek neural voice, falling back to local SAPI.

    Neural speech requires internet access. Speech text is sent to Microsoft's
    speech service for synthesis. If that service is unavailable, the local
    Windows voice is used when one is installed.
    """

    def __init__(
        self,
        rate: int = 175,
        volume: float = 0.9,
        voice: str = "uz-UZ-MadinaNeural",
    ) -> None:
        self.rate = rate
        self.volume = max(0.0, min(1.0, volume))
        self.voice = voice.strip() or "uz-UZ-MadinaNeural"
        self._lock = threading.Lock()
        self._edge_available = self._has_edge_dependencies()
        self._engine = None
        self._fallback_voice_name = "Windows standart ovozi"
        self._fallback_is_uzbek = False
        self.last_error: str | None = None
        self.last_engine = ""

        try:
            import pyttsx3

            self._engine = pyttsx3.init()
            self._engine.setProperty("rate", rate)
            self._engine.setProperty("volume", self.volume)
            selected = choose_preferred_voice(self._engine.getProperty("voices") or [])
            if selected is not None:
                self._engine.setProperty("voice", selected.id)
                self._fallback_voice_name = str(selected.name)
                self._fallback_is_uzbek = _is_uzbek_voice(selected)
        except Exception:
            self._engine = None

        if self._edge_available:
            self.voice_name = f"Microsoft Neural ({self.voice})"
            self.uzbek_voice_available = self.voice.lower().startswith("uz-uz-")
        else:
            self.voice_name = self._fallback_voice_name
            self.uzbek_voice_available = self._fallback_is_uzbek

    @staticmethod
    def _has_edge_dependencies() -> bool:
        try:
            import edge_tts  # noqa: F401
            import miniaudio  # noqa: F401
            import sounddevice  # noqa: F401
            return True
        except ImportError:
            return False

    async def _save_neural_audio(self, text: str, path: str) -> None:
        import edge_tts

        communicate = edge_tts.Communicate(
            text,
            voice=self.voice,
            rate=edge_rate(self.rate),
            volume=edge_volume(self.volume),
        )
        await communicate.save(path)

    def _speak_neural(self, text: str) -> None:
        import miniaudio
        import sounddevice as sd

        handle, path = tempfile.mkstemp(prefix="madina_tts_", suffix=".mp3")
        os.close(handle)
        try:
            asyncio.run(self._save_neural_audio(text, path))
            decoded = miniaudio.decode_file(
                path,
                output_format=miniaudio.SampleFormat.SIGNED16,
                nchannels=1,
                sample_rate=24000,
            )
            samples = decoded.samples
            if self.volume < 0.999:
                samples = array.array(
                    samples.typecode,
                    (
                        max(-32768, min(32767, round(sample * self.volume)))
                        for sample in samples
                    ),
                )
            sd.play(samples, samplerate=decoded.sample_rate, blocking=True)
        finally:
            try:
                Path(path).unlink(missing_ok=True)
            except OSError:
                pass

    def speak(self, text: str) -> None:
        phrase = text.strip()
        if not phrase:
            return

        with self._lock:
            if self._edge_available:
                try:
                    self._speak_neural(phrase)
                    self.last_engine = "edge-neural"
                    self.last_error = None
                    return
                except Exception as exc:
                    self.last_error = type(exc).__name__

            if self._engine is not None:
                self._engine.say(phrase)
                self._engine.runAndWait()
                self.last_engine = "windows-sapi"
                return

            detail = self.last_error or "speech engine unavailable"
            raise RuntimeError(f"Ovoz tizimi ishlamadi: {detail}")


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
