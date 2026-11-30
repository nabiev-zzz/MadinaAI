from pathlib import Path

from app.core.settings import PROJECT_ROOT, Settings
from app.voice.speech import SpeechOutput, check_microphone


class MadinaAssistant:
    """Safe bootstrap for the voice-first assistant."""

    def __init__(self) -> None:
        self.settings = Settings.load()

    def run(self) -> None:
        print("MADINA AI — ovozli yordamchi")
        print(f"Til: {self.settings.language}")
        print(f"Uyg'onish so'zi: {self.settings.wake_word}")
        print("Holat: ovoz qurilmalari tekshirilmoqda")

        try:
            speech = SpeechOutput(
                rate=self.settings.tts_rate,
                volume=self.settings.tts_volume,
            )
            print(f"Ovoz: {speech.voice_name}")
            speech.speak("Assalomu alaykum. Madina ishga tushdi.")
        except Exception as exc:
            speech = None
            print(f"Ovoz chiqarish ishga tushmadi: {exc}")

        microphone = check_microphone()
        print(f"Mikrofon: {microphone.message}")
        if microphone.device_name:
            print(f"Mikrofon qurilmasi: {microphone.device_name}")

        model_path = Path(self.settings.vosk_model_path)
        if not model_path.is_absolute():
            model_path = PROJECT_ROOT / model_path

        if not model_path.is_dir():
            message = (
                "O'zbekcha nutqni tanish modeli hali o'rnatilmagan. "
                "Hozircha ovozli buyruqlarni tinglash yoqilmagan."
            )
            print(f"\n{message}")
            print(f"Kutilgan model manzili: {model_path}")
            if speech is not None:
                try:
                    speech.speak(message)
                except Exception as exc:
                    print(f"Ovozli xabar berilmadi: {exc}")
            print("\nMikrofon hozircha faqat tekshirildi; yozib olish boshlanmadi.")
            return

        print("\nNutq modeli papkasi topildi, ammo STT ulanishi hali faollashtirilmagan.")
        print("Keyingi qadamda modelni tekshirib, xavfsiz tinglash rejimini qo'shamiz.")
