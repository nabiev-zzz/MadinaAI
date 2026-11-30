from datetime import datetime
from pathlib import Path
from typing import Callable

from app.core.settings import PROJECT_ROOT, Settings
from app.voice.listener import SpeechInput, contains_wake_word
from app.voice.speech import SpeechOutput, check_microphone


class MadinaAssistant:
    """Voice-first assistant with safe visual clock and calendar panels."""

    def __init__(self, ui_event: Callable[[str, str], None] | None = None) -> None:
        self.settings = Settings.load()
        self.speech: SpeechOutput | None = None
        self.awaiting_command = False
        self.ui_event = ui_event or (lambda _event, _detail="": None)

    def _say(self, message: str) -> None:
        print(f"Madina: {message}")
        if self.speech is not None:
            try:
                self.speech.speak(message)
            except Exception as exc:
                print(f"Ovozli javob berilmadi: {exc}")

    @staticmethod
    def _normalize_command(phrase: str) -> str:
        return " ".join(phrase.lower().strip().replace("'", "").replace("ʻ", "").replace("’", "").split())

    def _handle_phrase(self, phrase: str) -> bool:
        print(f"Siz: {phrase}")
        normalized = self._normalize_command(phrase)
        if not self.awaiting_command:
            if contains_wake_word(phrase, self.settings.wake_word):
                self.awaiting_command = True
                self._say("Eshitaman.")
            return True

        self.awaiting_command = False
        if normalized in {"toxta", "toxtat", "chiq", "yakunla", "xayr"}:
            self._say("Xayr. Tinglashni to'xtatdim.")
            return False
        if normalized in {"salom", "assalomu alaykum"}:
            self._say("Va alaykum assalom!")
        elif any(p in normalized for p in ("soat nechi", "soat nechchi", "vaqtni ayt", "soatni korsat")):
            now = datetime.now()
            self.ui_event("clock", "")
            self._say(f"Hozir soat {now.hour:02d}:{now.minute:02d}.")
        elif any(p in normalized for p in ("kalendarni korsat", "kalendarni och", "kalendar")):
            self.ui_event("calendar", "")
            now = datetime.now()
            self._say(f"{now.year}-yil, {now.month}-oy kalendarini ko'rsatdim.")
        elif any(p in normalized for p in ("oynani yop", "ekranni tozala", "yashir")):
            self.ui_event("hide", "")
            self._say("Oynani yopdim.")
        else:
            self._say("Bu buyruq hali ulanmagan. Yangi imkoniyatlarni bosqichma-bosqich qo'shamiz.")
        return True

    def run(self) -> None:
        print("MADINA AI — ovozli yordamchi")
        print(f"Til: {self.settings.language}")
        print(f"Uyg'onish so'zi: {self.settings.wake_word}")
        try:
            self.speech = SpeechOutput(rate=self.settings.tts_rate, volume=self.settings.tts_volume)
            print(f"Mahalliy ovoz: {self.speech.voice_name}")
            if not self.speech.uzbek_voice_available:
                print("ESLATMA: O'zbekcha Windows ovozi topilmadi; talaffuz o'zbekcha bo'lmasligi mumkin.")
        except Exception as exc:
            print(f"Ovoz chiqarish ishga tushmadi: {exc}")

        microphone = check_microphone()
        print(f"Mikrofon: {microphone.message}")
        if microphone.device_name:
            print(f"Mikrofon qurilmasi: {microphone.device_name}")
        if not microphone.available:
            self.ui_event("status", "Mikrofon topilmadi")
            return

        model_path = Path(self.settings.vosk_model_path)
        if not model_path.is_absolute():
            model_path = PROJECT_ROOT / model_path
        if not model_path.is_dir():
            print(f"O'zbekcha nutq modeli topilmadi: {model_path}")
            self.ui_event("status", "O'zbekcha nutq modeli topilmadi")
            return
        try:
            speech_input = SpeechInput(model_path)
            self._say("Madina tayyor. Meni Madina deb chaqiring.")
            self.ui_event("status", "Sizni tinglayapman")
            speech_input.listen(self._handle_phrase)
        except KeyboardInterrupt:
            print("Tinglash to'xtatildi.")
        except Exception as exc:
            print(f"Mikrofon tinglashda xatolik: {exc}")
            self.ui_event("status", "Mikrofon xatosi")
        finally:
            self.ui_event("status", "Madina to'xtadi")
