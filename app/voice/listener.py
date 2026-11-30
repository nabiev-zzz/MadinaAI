"""Offline Uzbek speech input with a short, bounded microphone queue."""
from __future__ import annotations

import json
import queue
import re
import threading
from pathlib import Path
from typing import Callable


def normalize_text(text: str) -> str:
    return " ".join(re.findall(r"[\w']+", text.lower(), flags=re.UNICODE))


def correct_recognized_text(text: str) -> str:
    """Correct a small, explicit Uzbek/English tech-word vocabulary after Vosk."""
    corrections = {
        "reda retud": "repository",
        "reda ret": "repository",
        "repozitori": "repository",
        "repozitoriy": "repository",
        "repozitory": "repository",
        "repa retory": "repository",
        "git hab": "github",
        "git hub": "github",
        "pley rayt": "playwright",
        "play write": "playwright",
    }
    result = text
    for spoken, canonical in corrections.items():
        result = re.sub(
            rf"(?<!\\w){re.escape(spoken)}(?!\\w)",
            canonical,
            result,
            flags=re.IGNORECASE,
        )
    return result


def contains_wake_word(text: str, wake_word: str = "madina") -> bool:
    return wake_word.strip().lower() in normalize_text(text).split()


class SpeechInput:
    def __init__(
        self,
        model_path: str | Path,
        sample_rate: int = 16000,
        blocksize: int = 8000,
        buffer_blocks: int = 12,
    ) -> None:
        from vosk import Model, SetLogLevel

        # Vosk/Kaldi initialization logs are diagnostic noise for normal use.
        SetLogLevel(-1)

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

        audio_queue: queue.Queue[bytes] = queue.Queue(maxsize=max(24, self.buffer_blocks))
        device_overflow = threading.Event()
        processing = threading.Event()

        def audio_callback(indata, frames, time_info, status) -> None:
            if processing.is_set():
                return
            if status and getattr(status, "input_overflow", False):
                device_overflow.set()
            chunk = bytes(indata)
            try:
                audio_queue.put_nowait(chunk)
            except queue.Full:
                # Keep the newest audio without flooding the console.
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
            latency="high",
            callback=audio_callback,
        ):
            while True:
                try:
                    chunk = audio_queue.get(timeout=1.0)
                except queue.Empty:
                    continue

                if device_overflow.is_set():
                    print("Mikrofon oqimida qisqa uzilish bo'ldi; tinglash davom etmoqda.")
                    device_overflow.clear()

                if recognizer.AcceptWaveform(chunk):
                    result = json.loads(recognizer.Result())
                    phrase = str(result.get("text", "")).strip()
                    if phrase:
                        # Pause capture while Madina thinks/speaks so old audio
                        # cannot pile up and overflow the bounded queue.
                        processing.set()
                        try:
                            while True:
                                try:
                                    audio_queue.get_nowait()
                                except queue.Empty:
                                    break
                            keep_listening = on_text(correct_recognized_text(phrase))
                        finally:
                            while True:
                                try:
                                    audio_queue.get_nowait()
                                except queue.Empty:
                                    break
                            recognizer.Reset()
                            processing.clear()
                        if keep_listening is False:
                            return
