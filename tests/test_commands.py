import unittest

from app.core.commands import parse_voice_command


class VoiceCommandTests(unittest.TestCase):
    def test_clock(self):
        self.assertEqual(parse_voice_command("soat nechi bo'ldi").name, "clock")

    def test_clock_necha_boldi(self):
        self.assertEqual(parse_voice_command("soat necha bo'ldi").name, "clock")

    def test_calendar(self):
        self.assertEqual(parse_voice_command("kalendarni ko'rsat").name, "calendar")

    def test_uzbek_word_timer(self):
        command = parse_voice_command("besh daqiqalik taymer")
        self.assertEqual(command.name, "timer_start")
        self.assertEqual(command.seconds, 300)

    def test_numeric_timer(self):
        command = parse_voice_command("10 daqiqalik taymer")
        self.assertEqual(command.seconds, 600)

    def test_cancel_timer(self):
        self.assertEqual(parse_voice_command("taymerni bekor qil").name, "timer_cancel")

    def test_clock_without_wake_word(self):
        self.assertEqual(parse_voice_command("soat nechi boldi").name, "clock")

    def test_battery(self):
        self.assertEqual(parse_voice_command("batareya qancha").name, "battery")

    def test_calculator(self):
        command = parse_voice_command("hisobla 25 * 4")
        self.assertEqual(command.name, "calculate")
        self.assertEqual(command.argument, "25 * 4")

    def test_music_play_with_named_song(self):
        command = parse_voice_command("Madina, musiqa qo'yib ber Imagine Dragons Believer")
        self.assertEqual(command.name, "music_play")
        self.assertEqual(command.argument, "Imagine Dragons Believer")

    def test_music_play_with_muzika_variant(self):
        command = parse_voice_command("muzika qo'yib ber")
        self.assertEqual(command.name, "music_play")

    def test_movie_search_generic(self):
        command = parse_voice_command("Madina, kino topib ber")
        self.assertEqual(command.name, "movie_search")
        self.assertEqual(command.argument, "")

    def test_movie_search_named_title(self):
        command = parse_voice_command("Interstellar filmini topib ber")
        self.assertEqual(command.name, "movie_search")
        self.assertEqual(command.argument, "Interstellar")

    def test_music_play_default_choice(self):
        command = parse_voice_command("musiqa qo'yib ber, o'zing bilasan")
        self.assertEqual(command.name, "music_play")
        self.assertEqual(command.argument, "")

    def test_music_next_previous_commands(self):
        self.assertEqual(parse_voice_command("keyingisi").name, "music_next")
        self.assertEqual(parse_voice_command("keyingi qo'shiq").name, "music_next")
        self.assertEqual(parse_voice_command("oldingisi").name, "music_previous")
        self.assertEqual(parse_voice_command("oldingi qo'shiq").name, "music_previous")

    def test_language_music_commands(self):
        self.assertEqual(parse_voice_command("o'zbekcha musiqa qo'y").argument, "Uzbek music songs")
        self.assertEqual(parse_voice_command("inglizcha musiqa qo'y").argument, "English music songs")
        self.assertEqual(parse_voice_command("ruscha musiqa qo'y").argument, "Russian music songs")

    def test_music_stop(self):
        self.assertEqual(parse_voice_command("musiqani to'xtat").name, "music_stop")

    def test_music_resume_without_repeating_music_word(self):
        self.assertEqual(parse_voice_command("davom et").name, "music_resume")

    def test_close_chrome(self):
        self.assertEqual(parse_voice_command("Chromeni yop").name, "browser_close")

    def test_close_youtube_tab(self):
        self.assertEqual(parse_voice_command("YouTubni yop").name, "browser_close_tab")
        self.assertEqual(parse_voice_command("YouTube ni berkit").name, "browser_close_tab")

    def test_close_chrome_spacing_variants(self):
        self.assertEqual(parse_voice_command("Chrome ni yop").name, "browser_close")
        self.assertEqual(parse_voice_command("Google Chromeni yop").name, "browser_close")

    def test_open_browser(self):
        command = parse_voice_command("brauzerni och")
        self.assertEqual(command.name, "browser_open")

    def test_browser_search(self):
        command = parse_voice_command("brauzerda qidir suniy intellekt")
        self.assertEqual(command.name, "browser_search")
        self.assertEqual(command.argument, "suniy intellekt")

    def test_browser_navigate(self):
        command = parse_voice_command("saytga kir https://example.com")
        self.assertEqual(command.name, "browser_navigate")
        self.assertEqual(command.argument, "https://example.com")

    def test_browser_read_page(self):
        self.assertEqual(parse_voice_command("sahifani oqib ber").name, "browser_read")

    def test_browser_click_link(self):
        command = parse_voice_command("havolani och Yangiliklar")
        self.assertEqual(command.name, "browser_click_link")
        self.assertEqual(command.argument, "Yangiliklar")

    def test_browser_fill_field(self):
        command = parse_voice_command("brauzerda maydon Ism ga Faxriyor yoz")
        self.assertEqual(command.name, "browser_fill")
        self.assertEqual(command.argument, "Ism|Faxriyor")

    def test_open_github(self):
        command = parse_voice_command("githubni och")
        self.assertEqual(command.name, "open_website")
        self.assertEqual(command.argument, "github")

    def test_open_telegram(self):
        command = parse_voice_command("telegramni och")
        self.assertEqual(command.name, "open_website")
        self.assertEqual(command.argument, "telegram")

    def test_start_telegram_message(self):
        self.assertEqual(parse_voice_command("telegramga xabar yubor").name, "telegram_send_start")

    def test_telegram_contact_request_with_contact_suffix(self):
        command = parse_voice_command("telegramda davron jigar kontaktni och")
        self.assertEqual(command.name, "telegram_contact_start")
        self.assertEqual(command.argument, "davron jigar")

    def test_telegram_contact_request_with_speech_recognition_variant(self):
        command = parse_voice_command("telegramda davron jigar kontaktli yakir")
        self.assertEqual(command.name, "telegram_contact_start")
        self.assertEqual(command.argument, "davron jigar")

    def test_open_downloads(self):
        command = parse_voice_command("yuklamalarni och")
        self.assertEqual(command.name, "open_folder")
        self.assertEqual(command.argument, "yuklamalar")

    def test_github_list_repositories(self):
        self.assertEqual(parse_voice_command("github repolarim").name, "github_list")

    def test_github_repository_info(self):
        command = parse_voice_command("github nabiev-zzz/MadinaAI haqida")
        self.assertEqual(command.name, "github_info")
        self.assertEqual(command.argument, "nabiev-zzz/MadinaAI")

    def test_github_repository_tree(self):
        command = parse_voice_command("github nabiev-zzz/MadinaAI fayllarini ko'rsat")
        self.assertEqual(command.name, "github_tree")

    def test_github_read_file(self):
        command = parse_voice_command("github nabiev-zzz/MadinaAI fayl README.md ni och")
        self.assertEqual(command.name, "github_read_file")
        self.assertEqual(command.argument, "nabiev-zzz/MadinaAI|README.md")

    def test_github_edit_file(self):
        command = parse_voice_command("github nabiev-zzz/MadinaAI fayl app/main.py ni o'zgartir xatoni tuzat")
        self.assertEqual(command.name, "github_edit_file")
        self.assertEqual(command.argument, "nabiev-zzz/MadinaAI|app/main.py|xatoni tuzat")

    def test_github_open_repository(self):
        command = parse_voice_command("github nabiev-zzz/MadinaAI ni och")
        self.assertEqual(command.name, "github_open")
        self.assertEqual(command.argument, "nabiev-zzz/MadinaAI")


    def test_telegram_user_account_login(self):
        self.assertEqual(
            parse_voice_command("telegram akkauntimga ulan").name,
            "telegram_user_login",
        )

    def test_telegram_user_dialogs(self):
        self.assertEqual(
            parse_voice_command("telegram chatlarimni ko'rsat").name,
            "telegram_user_dialogs",
        )

    def test_telegram_user_contacts(self):
        self.assertEqual(
            parse_voice_command("telegram kontaktlarimni ko'rsat").name,
            "telegram_user_contacts",
        )


if __name__ == "__main__":
    unittest.main()
