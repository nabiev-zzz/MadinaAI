"""Offline Uzbek speech input with a short, bounded microphone queue."""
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
    def __init__(
        self,
        model_path: str | Path,
        sample_rate: int = 16000,
        blocksize: int = 4000,
        buffer_blocks: int = 12,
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
        device_overflow = False
        dropped_chunks = 0

        def audio_callback(indata, frames, time_info, status) -> None:
            nonlocal device_overflow, dropped_chunks
            if status and getattr(status, "input_overflow", False):
                device_overflow = True
            chunk = bytes(indata)
            try:
                audio_queue.put_nowait(chunk)
            except queue.Full:
                try:
                    audio_queue.get_nowait()
                    dropped_chunks += 1
                except queue.Empty:
                    pass
                try:
                    audio_queue.put_nowait(chunk)
                except queue.Full:
                    dropped_chunks += 1

        recognizer = KaldiRecognizer(self._model, self.sample_rate)
        print("Mikrofon tinglayapti. To'xtatish uchun Ctrl+C bosing.")
        with sd.RawInputStream(
            samplerate=self.sample_rate,
            blocksize=self.blocksize,
            dtype="int16",
            channels=1,
            latency="high",
            callback=audio_callback,
        ):
            while True:
                try:
                    chunk = audio_queue.get(timeout=1.0)
                except queue.Empty:
                    continue

                if device_overflow:
                    print("Ogohlantirish: mikrofon qurilmasi audio bo'lagini yo'qotdi.")
                    device_overflow = False
                if dropped_chunks:
                    print(f"{dropped_chunks} ta kechikkan audio bo'lagi tashlab yuborildi.")
                    dropped_chunks = 0

                if recognizer.AcceptWaveform(chunk):
                    result = json.loads(recognizer.Result())
                    phrase = str(result.get("text", "")).strip()
                    if phrase:
                        keep_listening = on_text(phrase)
                        while True:
                            try:
                                audio_queue.get_nowait()
                            except queue.Empty:
                                break
                        if keep_listening is False:
                            return
