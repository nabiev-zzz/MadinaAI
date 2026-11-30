"""Small, deterministic Uzbek voice-command parser."""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class VoiceCommand:
    name: str
    seconds: int = 0


def normalize_command(text: str) -> str:
    text = text.lower().strip()
    for char in ("'", "ʻ", "’", "`"):
        text = text.replace(char, "")
    return " ".join(text.split())


_NUMBER_WORDS = {
    "bir": 1, "ikki": 2, "uch": 3, "tort": 4, "besh": 5,
    "olti": 6, "yetti": 7, "sakkiz": 8, "toqqiz": 9, "on": 10,
}


def parse_voice_command(text: str) -> VoiceCommand:
    value = normalize_command(text)
    if any(p in value for p in ("soat nechi", "soat nechchi", "vaqtni ayt", "soatni korsat")):
        return VoiceCommand("clock")
    if any(p in value for p in ("kalendar", "oylik jadval")):
        return VoiceCommand("calendar")
    if any(p in value for p in ("bugun sana", "bugungi sana", "qaysi kun", "hafta kuni")):
        return VoiceCommand("date")
    if any(p in value for p in ("oynani yop", "ekranni tozala", "panelni yashir", "yashir")):
        return VoiceCommand("hide")
    if any(p in value for p in ("taymerni bekor", "taymerni toxta", "taymerni toxtat")):
        return VoiceCommand("timer_cancel")
    if "taymer" in value or "minutdan keyin eslat" in value:
        number_match = re.search(r"\b(\d{1,3})\b", value)
        amount = int(number_match.group(1)) if number_match else 0
        if amount == 0:
            for word, number in _NUMBER_WORDS.items():
                if re.search(rf"\b{word}\b", value):
                    amount = number
                    break
        if amount > 0:
            seconds = amount * (60 if "daqiqa" in value or "minut" in value else 1)
            return VoiceCommand("timer_start", seconds)
        return VoiceCommand("timer_help")
    if value in {"salom", "assalomu alaykum"}:
        return VoiceCommand("greeting")
    if value in {"toxta", "toxtat", "chiq", "yakunla", "xayr"}:
        return VoiceCommand("exit")
    return VoiceCommand("unknown")
