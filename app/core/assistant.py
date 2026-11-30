from pathlib import Path

from app.core.settings import PROJECT_ROOT, Settings
from app.voice.listener import SpeechInput, contains_wake_word
from app.voice.speech import SpeechOutput, check_microphone


class MadinaAssistant:
    """Local, wake-word-controlled voice assistant foundation."""

    def __init__(self) -> None:
        self.settings = Settings.load()
        self.speech: SpeechOutput | None = None
        self.awaiting_command = False

    def _say(self, message: str) -> None:
        print(f"Madina: {message}")
        if self.speech is not None:
            try:
                self.speech.speak(message)
            except Exception as exc:
                print(f"Ovozli javob berilmadi: {exc}")

    def _handle_phrase(self, phrase: str) -> bool:
        print(f"Siz: {phrase}")
        if not self.awaiting_command:
            if contains_wake_word(phrase, self.settings.wake_word):
                self.awaiting_command = True
                self._say("Eshitaman. Qanday yordam beray?")
            return True

        self.awaiting_command = False
        normalized = phrase.lower().strip().replace("'", "").replace("ʻ", "")
        if normalized in {"toxta", "toxtat", "chiq", "yakunla", "xayr"}:
            self._say("Xayr. Madina tinglashni to'xtatdi.")
            return False
        if normalized in {"salom", "assalomu alaykum"}:
            self._say("Va alaykum assalom!")
        else:
            self._say("Gappingizni eshitdim, lekin bu buyruq hali bajarishga ulanmagan.")
            print("Tanishilgan matn:", phrase)
        return True

    def run(self) -> None:
        print("MADINA AI — ovozli yordamchi")
        print(f"Til: {self.settings.language}")
        print(f"Uyg'onish so'zi: {self.settings.wake_word}")

        try:
            self.speech = SpeechOutput(
                rate=self.settings.tts_rate,
                volume=self.settings.tts_volume,
            )
            print(f"Mahalliy ovoz: {self.speech.voice_name}")
            if not self.speech.uzbek_voice_available:
                print(
                    "ESLATMA: Windows'da o'zbekcha offline ovoz topilmadi. "
                    "Mahalliy ovoz ishlatiladi, ammo talaffuz sof o'zbekcha bo'lmasligi mumkin."
                )
        except Exception as exc:
            print(f"Ovoz chiqarish ishga tushmadi: {exc}")

        microphone = check_microphone()
        print(f"Mikrofon: {microphone.message}")
        if microphone.device_name:
            print(f"Mikrofon qurilmasi: {microphone.device_name}")
        if not microphone.available:
            return

        model_path = Path(self.settings.vosk_model_path)
        if not model_path.is_absolute():
            model_path = PROJECT_ROOT / model_path
        if not model_path.is_dir():
            print(f"O'zbekcha nutq modeli topilmadi: {model_path}")
            return

        try:
            speech_input = SpeechInput(model_path)
        except Exception as exc:
            print(f"Nutq modelini yuklab bo'lmadi: {exc}")
            return

        self._say("Madina tayyor. Meni Madina deb chaqiring.")
        try:
            speech_input.listen(self._handle_phrase)
        except KeyboardInterrupt:
            print("\nTinglash foydalanuvchi tomonidan to'xtatildi.")
        except Exception as exc:
            print(f"Mikrofon tinglashda xatolik: {exc}")
        finally:
            print("MADINA AI to'xtadi.")
