from pathlib import Path

from app.computer.word_writer import WordWriter
from app.core.settings import PROJECT_ROOT, Settings
from app.voice.listener import SpeechInput, contains_wake_word
from app.voice.speech import SpeechOutput, check_microphone


class MadinaAssistant:
    """Local, wake-word-controlled voice assistant with offline Word dictation."""

    def __init__(self) -> None:
        self.settings = Settings.load()
        self.speech: SpeechOutput | None = None
        self.awaiting_command = False
        self.dictation_mode = False
        self.word_writer = WordWriter()

    def _say(self, message: str) -> None:
        print(f"Madina: {message}")
        if self.speech is not None:
            try:
                self.speech.speak(message)
            except Exception as exc:
                print(f"Ovozli javob berilmadi: {exc}")

    @staticmethod
    def _normalize_command(phrase: str) -> str:
        return (
            phrase.lower().strip()
            .replace("'", "")
            .replace("ʻ", "")
            .replace("’", "")
        )

    def _handle_phrase(self, phrase: str) -> bool:
        print(f"Siz: {phrase}")
        normalized = self._normalize_command(phrase)

        # In dictation mode, every recognized phrase is appended to the open DOCX.
        if self.dictation_mode:
            if normalized in {
                "yozishni toxta", "yozishni toxtat", "dictation stop",
                "yozishni yakunla", "bas",
            }:
                self.dictation_mode = False
                path = self.word_writer.save()
                self._say("Yozish to'xtatildi. Hujjat saqlandi.")
                print(f"Word hujjati: {path}")
                return True

            try:
                path = self.word_writer.append_text(phrase)
                print(f"Hujjatga yozildi: {phrase}")
                print(f"Saqlandi: {path}")
            except Exception as exc:
                self.dictation_mode = False
                self._say("Hujjatga yozishda xatolik yuz berdi.")
                print(f"Word xatosi: {exc}")
            return True

        if not self.awaiting_command:
            if contains_wake_word(phrase, self.settings.wake_word):
                self.awaiting_command = True
                self._say("Eshitaman. Qanday yordam beray?")
            return True

        self.awaiting_command = False

        if normalized in {"toxta", "toxtat", "chiq", "yakunla", "xayr"}:
            self._say("Xayr. Madina tinglashni to'xtatdi.")
            return False

        if normalized in {"salom", "assalomu alaykum"}:
            self._say("Va alaykum assalom!")
            return True

        if normalized in {
            "wordni och", "word och", "word dasturini och",
            "wordda yangi hujjat yarat", "yangi word hujjat yarat",
        }:
            try:
                path = self.word_writer.create_document(open_in_word=True)
                self._say("Word hujjatini yaratdim. Yozishni boshlash uchun Madina deb, keyin yozishni boshla deng.")
                print(f"Yangi hujjat: {path}")
            except Exception as exc:
                self._say("Word hujjatini yaratib bo'lmadi.")
                print(f"Word xatosi: {exc}")
            return True

        if normalized in {"yozishni boshla", "matn yozishni boshla", "diktovkani boshla"}:
            try:
                if self.word_writer.path is None:
                    path = self.word_writer.create_document(open_in_word=True)
                    print(f"Yangi hujjat: {path}")
                self.dictation_mode = True
                self._say("Diktovka boshlandi. Gapiring. Tugatish uchun yozishni to'xta deng.")
            except Exception as exc:
                self._say("Diktovkani boshlay olmadim.")
                print(f"Word xatosi: {exc}")
            return True

        if normalized in {"hujjatni saqla", "wordni saqla", "saqla"}:
            try:
                path = self.word_writer.save()
                self._say("Hujjat saqlandi.")
                print(f"Word hujjati: {path}")
            except Exception as exc:
                self._say("Hozircha saqlanadigan hujjat yo'q.")
                print(f"Word xatosi: {exc}")
            return True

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
            if self.dictation_mode:
                try:
                    self.word_writer.save()
                    print("Ochiq Word hujjati avtomatik saqlandi.")
                except Exception:
                    pass
            print("MADINA AI to'xtadi.")
