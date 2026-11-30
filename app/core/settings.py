import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    language: str = "uz"
    wake_word: str = "madina"
    vosk_model_path: str = "models/vosk-model-small-uz-0.22"
    tts_rate: int = 175
    tts_volume: float = 0.9

    @classmethod
    def load(cls) -> "Settings":
        return cls(
            language=os.getenv("MADINA_LANGUAGE", "uz"),
            wake_word=os.getenv("MADINA_WAKE_WORD", "madina").strip().lower(),
            vosk_model_path=os.getenv(
                "MADINA_VOSK_MODEL", "models/vosk-model-small-uz-0.22"
            ),
            tts_rate=int(os.getenv("MADINA_TTS_RATE", "175")),
            tts_volume=float(os.getenv("MADINA_TTS_VOLUME", "0.9")),
        )
