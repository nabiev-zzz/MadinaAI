from pathlib import Path

from app.core.settings import Settings


class MadinaAssistant:
    """Safe bootstrap for the voice-first assistant."""

    def __init__(self) -> None:
        self.settings = Settings.load()

    def run(self) -> None:
        print("MADINA AI — ovozli yordamchi")
        print(f"Til: {self.settings.language}")
        print(f"Uyg'onish so'zi: {self.settings.wake_word}")
        print("Holat: boshlang'ich sozlash")

        model_path = Path(self.settings.vosk_model_path)
        if not model_path.is_dir():
            print("\nOvozli tanish hali ishga tushmadi: Vosk modeli topilmadi.")
            print(f"Kutilgan manzil: {model_path.resolve()}")
            print("Keyingi qadamda mos o'zbekcha STT modelini tekshirib, o'rnatamiz.")
            return

        print("\nNutq modeli topildi. Mikrofon va uyg'onish modulini keyingi bosqichda ulaymiz.")
