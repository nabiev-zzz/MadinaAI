"""Offline Uzbek speech input using Vosk and sounddevice.

Audio is processed locally. No recording is saved and no audio is sent online.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Callable


def normalize_text(text: str) -> str:
    """Normalize recognized text for simple wake-word matching."""
    return " ".join(re.findall(r"[\w']+", text.lower(), flags=re.UNICODE))


def contains_wake_word(text: str, wake_word: str = "madina") -> bool:
    words = normalize_text(text).split()
    return wake_word.strip().lower() in words


class SpeechInput:
    """Blocking microphone listener backed by a local Vosk model."""

    def __init__(self, model_path: str | Path, sample_rate: int = 16000) -> None:
        from vosk import Model

        self.model_path = Path(model_path)
        if not self.model_path.is_dir():
            raise FileNotFoundError(f"Nutq modeli topilmadi: {self.model_path}")
        self.sample_rate = sample_rate
        self._model = Model(str(self.model_path))

    def listen(self, on_text: Callable[[str], bool | None]) -> None:
        """Listen continuously until interrupted; emit completed phrases."""
        import sounddevice as sd
        from vosk import KaldiRecognizer

        recognizer = KaldiRecognizer(self._model, self.sample_rate)
        print("Mikrofon tinglayapti. To'xtatish uchun Ctrl+C bosing.")
        with sd.RawInputStream(
            samplerate=self.sample_rate,
            blocksize=8000,
            dtype="int16",
            channels=1,
        ) as stream:
            while True:
                audio, overflowed = stream.read(4000)
                if overflowed:
                    print("Ogohlantirish: mikrofon buferi to'lib qoldi.")
                if recognizer.AcceptWaveform(bytes(audio)):
                    result = json.loads(recognizer.Result())
                    phrase = str(result.get("text", "")).strip()
                    if phrase:
                        if on_text(phrase) is False:\n                            return
