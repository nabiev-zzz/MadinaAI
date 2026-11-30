from datetime import datetime
from pathlib import Path
from typing import Callable

from app.core.ai_clients import AIClient
from app.core.commands import normalize_command, parse_voice_command
from app.core.settings import PROJECT_ROOT, Settings
from app.voice.listener import SpeechInput, contains_wake_word
from app.voice.speech import SpeechOutput, check_microphone


class MadinaAssistant:
    """Voice-first assistant with a visual HUD and local utility commands."""

    def __init__(self, ui_event: Callable[[str, str], None] | None = None) -> None:
        self.settings = Settings.load()
        self.ai = AIClient(self.settings)
        self.speech: SpeechOutput | None = None
        self.awaiting_command = False
        self.telegram_flow: dict[str, str] | None = None
        self.ui_event = ui_event or (lambda _event, _detail="": None)

    def _say(self, message: str) -> None:
        """Speak every user-facing response; the HUD follows the speech state."""
        if not message or not message.strip():
            return
        self.ui_event("state", "speaking")
        print(f"Madina: {message}")
        if self.speech is None:
            print("Ovozli javob mavjud emas: nutq tizimi ishga tushmagan.")
        else:
            try:
                self.speech.speak(message)
                if self.speech.last_engine == "windows-sapi" and self.speech.last_error:
                    print(
                        "Neural ovozga ulanilmadi; mahalliy ovoz ishlatildi: "
                        + self.speech.last_error
                    )
            except Exception as exc:
                print(f"Ovozli javob berilmadi: {type(exc).__name__}: {exc}")
        self.ui_event("state", "listening")

    def notify_timer_finished(self) -> None:
        """Speak when the dashboard timer reaches zero."""
        self._say("Taymer vaqti tugadi.")

    def _execute(self, phrase: str) -> bool:
        command = parse_voice_command(phrase)
        now = datetime.now()
        if command.name == "exit":
            self._say("Xayr. Tinglashni to'xtatdim.")
            return False
        if command.name == "greeting":
            self._say("Va alaykum assalom, azizim. Qalaysan? Nima yordam beray?")
        elif command.name == "clock":
            self.ui_event("panel", "clock")
            self._say(f"Hozir soat {now.hour:02d}:{now.minute:02d}.")
        elif command.name == "date":
            days = ["dushanba", "seshanba", "chorshanba", "payshanba", "juma", "shanba", "yakshanba"]
            months = ["yanvar", "fevral", "mart", "aprel", "may", "iyun", "iyul", "avgust", "sentabr", "oktabr", "noyabr", "dekabr"]
            self.ui_event("panel", "date")
            self._say(f"Bugun {now.day}-{months[now.month - 1]}, {now.year}-yil. {days[now.weekday()]} kuni.")
        elif command.name == "calendar":
            self.ui_event("panel", "calendar")
            self._say(f"{now.year}-yil {now.month}-oy kalendarini ochdim.")
        elif command.name == "hide":
            self.ui_event("panel", "hide")
            self._say("Qo'shimcha oynani yashirdim.")
        elif command.name == "telegram_send_start":
            self.telegram_flow = {"stage": "contact"}
            self._say("Albatta, jonim. Kimga xabar yuboramiz? Kontakt ismini ayt.")
        elif command.name == "telegram_contact_start":
            self.telegram_flow = {"stage": "wait_chat", "contact": command.argument}
            try:
                from app.integrations.telegram_desktop import search_telegram_contact
                search_telegram_contact(command.argument)
                self._say(
                    f"{command.argument} kontaktini Telegramdan qidiryapman. "
                    "Natijalar ichidan aynan kerakli odamni tanla, chat ochilgach 'tayyor' de."
                )
            except Exception as exc:
                # Keep the flow alive so the user can recover manually.
                self._say(
                    f"Telegramni avtomatik qidira olmadim, jonim. {exc} "
                    "Telegramni o'zing ochib, qidiruvga kontakt ismini yoz. "
                    "Kerakli chatni ochganingdan keyin 'tayyor' de."
                )
        elif command.name in {"open_app", "open_folder", "web_search", "open_website", "calculate", "system_info", "battery"}:
            from app.computer.actions import perform_local_action
            try:
                result = perform_local_action(command.name, command.argument)
            except Exception as exc:
                result = f"Amal bajarilmadi: {exc}"
            self._say(result)
        elif command.name == "timer_start":
            self.ui_event("timer_start", str(command.seconds))
            minutes, seconds = divmod(command.seconds, 60)
            if minutes:
                self._say(f"{minutes} daqiqalik taymerni ishga tushirdim.")
            else:
                self._say(f"{seconds} soniyalik taymerni ishga tushirdim.")
        elif command.name == "timer_cancel":
            self.ui_event("timer_cancel", "")
            self._say("Taymer bekor qilindi.")
        elif command.name == "timer_help":
            self._say("Taymer uchun, masalan, besh daqiqalik taymer deying.")
        else:
            available = self.ai.configured_providers()
            if available:
                self.ui_event("ai_provider", self.settings.ai_provider)
                self._say(self.ai.ask(phrase))
            else:
                self._say(
                    "Bu savol uchun AI kerak. Provayder kalitlarini .env fayliga "
                    "xavfsiz kiritganingizdan keyin javob bera olaman."
                )
        return True

    def _handle_telegram_phrase(self, phrase: str) -> bool:
        """Advance the Telegram compose flow; sending always needs explicit approval."""
        value = normalize_command(phrase)
        flow = self.telegram_flow or {}
        stage = flow.get("stage")

        if value in {"bekor", "bekor qil", "yoq", "yoq kerak emas"}:
            self.telegram_flow = None
            self._say("Mayli, jonim. Xabar yuborishni bekor qildim.")
            return True

        if stage == "contact":
            flow["contact"] = phrase.strip()
            flow["stage"] = "wait_chat"
            try:
                from app.integrations.telegram_desktop import search_telegram_contact
                search_telegram_contact(flow["contact"])
                self._say(
                    f"{flow['contact']} kontaktini Telegramdan qidirdim. "
                    "Natijalar ichidan aynan kerakli odamni tanla, chat ochilgach 'tayyor' de."
                )
            except Exception as exc:
                # Preserve the selected contact and wait_chat stage for manual recovery.
                self._say(
                    f"Kontaktni avtomatik qidira olmadim, jonim. {exc} "
                    "Telegramda kontaktni qo'lda qidirib, chatni och. Keyin 'tayyor' de."
                )
            return True

        if stage == "wait_chat":
            if value not in {"tayyor", "ochdim", "chat ochiq", "ha tayyor"}:
                self._say("Avval Telegramda kerakli kontakt suhbatini och, keyin 'tayyor' deb ay.")
                return True
            flow["stage"] = "message"
            self._say(f"{flow.get('contact', 'Kontakt')} uchun nima deb yozay?")
            return True

        if stage == "message":
            flow["message"] = phrase.strip()
            flow["stage"] = "confirm"
            self._say(
                f"Xabar matni: {flow['message']}. Shu xabarni Telegramdagi "
                f"{flow.get('contact', 'tanlangan kontakt')} suhbatiga yuboraymi? "
                "'Ha yubor' desang yuboraman, 'bekor' desang to'xtataman."
            )
            return True

        if stage == "confirm":
            if value not in {"ha yubor", "tasdiqlayman", "jonat"}:
                self._say("Yuborish uchun aniq 'ha yubor' deb ayt. Bekor qilish uchun 'bekor' de.")
                return True
            from app.integrations.telegram_desktop import send_telegram_message
            try:
                send_telegram_message(flow.get("message", ""))
            except Exception as exc:
                self._say(f"Xabar yuborilmadi, jonim. {exc}")
                self.telegram_flow = None
                return True
            contact = flow.get("contact", "kontakt")
            self.telegram_flow = None
            self._say(f"Xabaringni {contact} ga Telegram orqali yubordim.")
            return True

        self.telegram_flow = None
        return True

    def _handle_phrase(self, phrase: str) -> bool:
        if self.telegram_flow:
            return self._handle_telegram_phrase(phrase)
        print(f"Siz: {phrase}")
        if not self.awaiting_command:
            if contains_wake_word(phrase, self.settings.wake_word):
                self.awaiting_command = True
                self.ui_event("state", "awake")
                remainder = normalize_command(phrase).replace(self.settings.wake_word, "", 1).strip()
                if remainder:
                    self.awaiting_command = False
                    self.ui_event("state", "thinking")
                    return self._execute(remainder)
                self._say("Ha, jonim, eshitaman.")
                return True

            direct_command = parse_voice_command(phrase)
            if direct_command.name in {
                "clock", "date", "calendar", "timer_start", "timer_cancel", "timer_help", "hide",
                "battery", "system_info", "calculate", "web_search", "open_app", "open_folder", "open_website", "telegram_send_start", "telegram_contact_start"
            }:
                self.ui_event("state", "thinking")
                return self._execute(phrase)
            return True

        self.awaiting_command = False
        self.ui_event("state", "thinking")
        return self._execute(phrase)

    def run(self) -> None:
        print("MADINA AI — ovozli yordamchi")
        print(f"Til: {self.settings.language}")
        print(f"Uyg'onish so'zi: {self.settings.wake_word}")
        print("AI provayderlari: " + (", ".join(self.ai.configured_providers()) or "kalitlar sozlanmagan"))
        try:
            self.speech = SpeechOutput(
                rate=self.settings.tts_rate,
                volume=self.settings.tts_volume,
                voice=self.settings.tts_voice,
            )
            print(f"Ovoz tizimi: {self.speech.voice_name}")
            if not self.speech.uzbek_voice_available:
                print("ESLATMA: Neural o'zbek ovozi tayyor emas; Windows mahalliy ovozi zaxirada.")
        except Exception as exc:
            print(f"Ovoz chiqarish ishga tushmadi: {exc}")

        microphone = check_microphone()
        print(f"Mikrofon: {microphone.message}")
        if microphone.device_name:
            print(f"Mikrofon qurilmasi: {microphone.device_name}")
        if not microphone.available:
            self.ui_event("state", "error")
            return

        model_path = Path(self.settings.vosk_model_path)
        if not model_path.is_absolute():
            model_path = PROJECT_ROOT / model_path
        if not model_path.is_dir():
            print(f"O'zbekcha nutq modeli topilmadi: {model_path}")
            self.ui_event("state", "error")
            return
        try:
            speech_input = SpeechInput(model_path)
            self._say("Men tayyorman, jonim. 'Madina' deb chaqirsang, darrov eshitaman.")
            self.ui_event("state", "listening")
            speech_input.listen(self._handle_phrase)
        except KeyboardInterrupt:
            print("Tinglash to'xtatildi.")
        except Exception as exc:
            print(f"Mikrofon tinglashda xatolik: {exc}")
            self.ui_event("state", "error")
        finally:
            self.ui_event("state", "offline")
