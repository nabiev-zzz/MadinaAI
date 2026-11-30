"""Buffered offline Uzbek speech input using Vosk and sounddevice.

Audio is processed locally. No recording is saved and no audio is sent online.
"""
from __future__ import annotations

import json
import queue
import re
from pathlib import Path
from typing import Callable


def normalize_text(text: str) -> str:
    return " ".join(re.findall(r"[\w']+", text.lower(), flags=re.UNICODE))


def contains_wake_word(text: str, wake_word: str = "madina") -> bool:
    return wake_word.strip().lower() in normalize_text(text).split()


class SpeechInput:
    """Vosk listener with a separate audio callback and bounded buffer."""

    def __init__(
        self,
        model_path: str | Path,
        sample_rate: int = 16000,
        blocksize: int = 1024,
        buffer_blocks: int = 100,
    ) -> None:
        from vosk import Model

        self.model_path = Path(model_path)
        if not self.model_path.is_dir():
            raise FileNotFoundError(f"Nutq modeli topilmadi: {self.model_path}")
        self.sample_rate = sample_rate
        self.blocksize = blocksize
        self.buffer_blocks = buffer_blocks
        self._model = Model(str(self.model_path))

    def listen(self, on_text: Callable[[str], bool | None]) -> None:
        import sounddevice as sd
        from vosk import KaldiRecognizer

        audio_queue: queue.Queue[bytes] = queue.Queue(maxsize=self.buffer_blocks)
        overflow_reported = False

        def audio_callback(indata, frames, time_info, status) -> None:
            nonlocal overflow_reported
            if status and not overflow_reported:
                print(f"Mikrofon holati: {status}")
                overflow_reported = True
            chunk = bytes(indata)
            try:
                audio_queue.put_nowait(chunk)
            except queue.Full:
                # Discard the oldest delayed audio instead of blocking PortAudio.
                try:
                    audio_queue.get_nowait()
                except queue.Empty:
                    pass
                try:
                    audio_queue.put_nowait(chunk)
                except queue.Full:
                    pass

        recognizer = KaldiRecognizer(self._model, self.sample_rate)
        print("Mikrofon tinglayapti. To'xtatish uchun Ctrl+C bosing.")
        with sd.RawInputStream(
            samplerate=self.sample_rate,
            blocksize=self.blocksize,
            dtype="int16",
            channels=1,
            callback=audio_callback,
        ):
            while True:
                chunk = audio_queue.get()
                if recognizer.AcceptWaveform(chunk):
                    result = json.loads(recognizer.Result())
                    phrase = str(result.get("text", "")).strip()
                    if phrase:
                        should_continue = on_text(phrase)
                        # Ignore buffered audio captured while the assistant was speaking.
                        while True:
                            try:
                                audio_queue.get_nowait()
                            except queue.Empty:
                                break
                        if should_continue is False:
                            return
