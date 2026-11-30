"""Uzbek neural speech output with an honest offline fallback policy."""
from __future__ import annotations

import asyncio
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


_FEMALE_VOICE_HINTS = (
    "female", "woman", "zira", "hazel", "heera", "kalpana",
    "sabina", "aria", "jenny", "sonia", "natasha", "irina",
)


def choose_preferred_voice(voices: Iterable[object]) -> object | None:
    voice_list = list(voices)
    for voice in voice_list:
        name = str(getattr(voice, "name", "")).lower()
        if any(hint in name for hint in _FEMALE_VOICE_HINTS):
            return voice
    return voice_list[0] if voice_list else None


class SpeechOutput:
    """Microsoft Uzbek neural TTS. Text is sent online for synthesis."""

    def __init__(
        self,
        rate: int = 175,
        volume: float = 0.9,
        voice: str = "uz-UZ-MadinaNeural",
    ) -> None:
        self.voice = voice
        self.voice_name = "Microsoft Madina — o'zbekcha ayol ovozi"
        self.rate = rate
        self.volume = max(0.0, min(1.0, volume))
        self._mixer_ready = False

    def speak(self, text: str) -> None:
        if not text.strip():
            return
        import edge_tts
        import pygame

        async def synthesize(path: str) -> None:
            communicate = edge_tts.Communicate(
                text,
                self.voice,
                rate=f"{self.rate - 175:+d}%",
            )
            await communicate.save(path)

        with tempfile.TemporaryDirectory(prefix="madina_tts_") as folder:
            audio_path = str(Path(folder) / "speech.mp3")
            asyncio.run(synthesize(audio_path))
            if not self._mixer_ready:
                pygame.mixer.init()
                self._mixer_ready = True
            pygame.mixer.music.set_volume(self.volume)
            pygame.mixer.music.load(audio_path)
            pygame.mixer.music.play()
            while pygame.mixer.music.get_busy():
                time.sleep(0.05)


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
