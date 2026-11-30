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
    tts_voice: str = "uz-UZ-MadinaNeural"
    ai_provider: str = "gemini"
    ai_fallbacks: tuple[str, ...] = ("openrouter",)
    ai_timeout: int = 25
    ai_max_tokens: int = 700
    gemini_model: str = "gemini-2.5-flash"
    groq_model: str = "openai/gpt-oss-20b"
    openrouter_model: str = "openai/gpt-oss-20b"
    deepseek_model: str = "deepseek-flash"

    @classmethod
    def load(cls) -> "Settings":
        fallbacks = tuple(
            item.strip().lower()
            for item in os.getenv("MADINA_AI_FALLBACKS", "openrouter").split(",")
            if item.strip()
        )
        return cls(
            language=os.getenv("MADINA_LANGUAGE", "uz"),
            wake_word=os.getenv("MADINA_WAKE_WORD", "madina").strip().lower(),
            vosk_model_path=os.getenv(
                "MADINA_VOSK_MODEL", "models/vosk-model-small-uz-0.22"
            ),
            tts_rate=max(80, min(300, int(os.getenv("MADINA_TTS_RATE", "175")))),
            tts_volume=max(0.0, min(1.0, float(os.getenv("MADINA_TTS_VOLUME", "0.9")))),
            tts_voice=os.getenv("MADINA_TTS_VOICE", "uz-UZ-MadinaNeural").strip(),
            ai_provider=os.getenv("MADINA_AI_PROVIDER", "gemini").strip().lower(),
            ai_fallbacks=fallbacks,
            ai_timeout=max(5, min(90, int(os.getenv("MADINA_AI_TIMEOUT", "25")))),
            ai_max_tokens=max(64, min(4096, int(os.getenv("MADINA_AI_MAX_TOKENS", "700")))),
            gemini_model=os.getenv("MADINA_GEMINI_MODEL", "gemini-2.5-flash").strip(),
            groq_model=os.getenv("MADINA_GROQ_MODEL", "openai/gpt-oss-20b").strip(),
            openrouter_model=os.getenv("MADINA_OPENROUTER_MODEL", "openai/gpt-oss-20b").strip(),
            deepseek_model=os.getenv("MADINA_DEEPSEEK_MODEL", "deepseek-flash").strip(),
        )
