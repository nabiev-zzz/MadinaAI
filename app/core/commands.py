"""Uzbek voice-command parser for MADINA AI."""
from __future__ import annotations
import re
from dataclasses import dataclass

@dataclass(frozen=True)
class VoiceCommand:
    name: str
    seconds: int = 0
    argument: str = ""

def normalize_command(text: str) -> str:
    text = text.lower().strip()
    for char in ("'", "ʻ", "’", "`"):
        text = text.replace(char, "")
    return " ".join(text.split())

_NUMBER_WORDS = {"bir":1,"ikki":2,"uch":3,"tort":4,"besh":5,"olti":6,"yetti":7,"sakkiz":8,"toqqiz":9,"on":10}

def parse_voice_command(text: str) -> VoiceCommand:
    value = normalize_command(text)
    raw_value = " ".join(text.strip().split()).replace("’", "'").replace("ʻ", "'")
    # Explicit movie/film search, independent of previous conversation context.
    movie_request = re.sub(r"^madina[\s,:-]*", "", raw_value, flags=re.IGNORECASE)
    if any(token in value for token in ("kino", "film", "serial")) and any(
        token in value for token in ("top", "qidir", "izla", "ochib ber")
    ):
        movie_query = re.sub(
            r"\s+(?:(?:kino|film|serial)(?:ni|ini)?\s+)?(?:topib ber|top|qidirib ber|qidir|izlab ber|izla|ochib ber)$",
            "",
            movie_request,
            flags=re.IGNORECASE,
        ).strip(" ,.!?")
        movie_query = re.sub(r"^(?:menga|iltimos)\s+", "", movie_query, flags=re.IGNORECASE).strip()
        if normalize_command(movie_query) in {
            "", "kino", "film", "serial", "eng yaxshi kino", "yaxshi kino",
            "birorta kino", "biror kino", "eng yaxshi film", "yaxshi film",
        }:
            movie_query = ""
        return VoiceCommand("movie_search", argument=movie_query)

    # Browser and YouTube close commands.
    if any(token in value for token in (
        "chromeni yop", "chrome ni yop", "google chromeni yop",
        "brauzerni yop", "brauzer oynasini yop", "chromeni berkit",
        "chrome ni berkit", "brauzerni berkit",
    )):
        return VoiceCommand("browser_close")
    if any(token in value for token in (
        "youtubni yop", "youtube ni yop", "youtube ni berkit",
        "youtube sahifasini yop", "yutubni yop", "yutubni berkit",
    )):
        return VoiceCommand("browser_close_tab")

    # Track navigation and language-specific music requests.
    if any(token in value for token in (
        "keyingisi", "keyingisini", "keyingisiga", "keyingisiga otkaz",
        "keyingi qoshiq", "keyingi musiqaga", "keyingi musiqa",
        "navbatdagisi", "navbatdagi qoshiq", "oldinga ot", "otqiz",
    )):
        return VoiceCommand("music_next")
    if any(token in value for token in (
        "oldingisi", "oldingi qoshiq", "oldingi musiqa", "avvalgi qoshiq",
        "orqaga qayt", "ortga qayt", "ortga qaytar", "oldingisiga qayt",
    )):
        return VoiceCommand("music_previous")

    language_queries = (
        (("ozbekcha", "uzbekcha", "ozbek musiqasi", "uzbek musiqasi"), "Uzbek music songs"),
        (("inglizcha", "ingliz musiqasi", "english music"), "English music songs"),
        (("ruscha", "rus musiqasi", "russian music"), "Russian music songs"),
        (("turkcha", "turk musiqasi", "turkish music"), "Turkish music songs"),
        (("koreyscha", "koreys musiqasi", "korean music"), "Korean music songs"),
    )
    for phrases, search_query in language_queries:
        if any(phrase in value for phrase in phrases) and any(
            verb in value for verb in ("qoy", "qoyib ber", "musiqa", "ashula", "qoshiq", "eshittir", "top")
        ):
            return VoiceCommand("music_play", argument=search_query)

    # Music transport controls: resume/pause/stop can be spoken without repeating "musiqa".
    if any(token in value for token in ("davom et", "davom ettir", "qayta boshla", "qayta qoy")):
        return VoiceCommand("music_resume")
    if any(token in value for token in ("musiqani toxtat", "muzikani toxtat", "qoshiqni toxtat", "qoshigni toxtat", "youtubeni toxtat", "pauza qil")):
        return VoiceCommand("music_stop")
    if value in {"toxtat", "toxta", "pauza"}:
        return VoiceCommand("music_stop")

    # Music transport controls must be checked before music-play intent.
    if any(token in value for token in ("musiqa", "muzika", "qoshiq", "qoshig", "youtube")) and any(
        token in value for token in ("toxtat", "toxta", "pauza", "davom et")
    ):
        if any(token in value for token in ("davom et", "davom ettir")):
            return VoiceCommand("music_pause", argument="resume")
        return VoiceCommand("music_stop")

    # Broad music intent. Uzbek suffixes have several spoken/spelled variants:
    # qo'shig'ini -> qoshigini, qo'shiqni -> qoshiqni after apostrophe normalization.
    music_request = re.sub(r"^madina[\s,:-]*", "", value)
    music_nouns = ("musiqa", "muzika", "qoshiq", "qoshig", "kuy", "ashula", "music")
    music_actions = ("qoy", "eshit", "tingla", "top", "tanla", "ijro", "youtube")
    if any(token in music_request for token in music_nouns) and any(
        token in music_request for token in music_actions
    ):
        if any(marker in music_request for marker in ("ozing bilasan", "farqi yoq", "o zing tanla", "biror nima")):
            return VoiceCommand("music_play", argument="")

        # Strip the command phrase even when it appears before the requested title.
        music_query_source = re.sub(r"^madina[\s,:-]*", "", raw_value, flags=re.IGNORECASE)
        for char in ("'", "ʻ", "’", "`"):
            music_query_source = music_query_source.replace(char, "")
        query = music_query_source.strip(" ,.!?")
        query = re.sub(
            r"^(?:(?:musiqa|muzika|qoshiq|qoshig|kuy|ashula|music)(?:ni|ni)?\s+)?"
            r"(?:qoyib\s+ber|qoyvor|qoy|eshittir|eshit|tinglat|tingla|"
            r"topib\s+ber|top|tanla|ijro\s+et|youtube\s+da\s+qoy)\s*",
            "",
            query,
            flags=re.IGNORECASE,
        ).strip(" ,.!?")
        query = re.sub(
            r"\s+(?:qoyib\s+ber|qoyvor|qoy|eshittir|eshit|tinglat|tingla|"
            r"topib\s+ber|top|tanla|ijro\s+et|youtube\s+da\s+qoy)$",
            "",
            query,
            flags=re.IGNORECASE,
        ).strip(" ,.!?")
        query = re.sub(
            r"\s+(?:musiqa(?:ni)?|muzika(?:ni)?|qoshiq(?:ni|ini|i)?|"
            r"qoshig(?:ni|ini|i)?|kuy(?:ni)?|ashula(?:ni)?)$",
            "",
            query,
            flags=re.IGNORECASE,
        ).strip(" ,.!?")
        query = re.sub(
            r"^(?:menga\s+)?(?:musiqa|muzika|qoshiq|qoshig|kuy|ashula|music)\s+",
            "",
            query,
            flags=re.IGNORECASE,
        ).strip(" ,.!?")
        if normalize_command(query) in {"ozing bilasan", "farqi yoq", "o zing tanla", ""}:
            query = ""
        return VoiceCommand("music_play", argument=query)
    # Visible browser control commands.
    if value in {"brauzerni och", "brauzerni ishga tushir", "internetni och"}:
        return VoiceCommand("browser_open", argument="https://www.google.com")
    if value in {"sahifani oqib ber", "saytni oqib ber", "joriy sahifani oqi", "sahifa matnini oqi"}:
        return VoiceCommand("browser_read")
    if value.startswith(("brauzerda qidir ", "google dan qidir ", "google orqali qidir ")):
        query = re.sub(r"^(brauzerda qidir|google dan qidir|google orqali qidir)\s+", "", value)
        return VoiceCommand("browser_search", argument=query)
    if value.startswith(("saytga kir ", "brauzerda och ", "saytni och ")):
        target = re.sub(r"^(saytga kir|brauzerda och|saytni och)\s+", "", raw_value, flags=re.IGNORECASE)
        return VoiceCommand("browser_navigate", argument=target.strip())
    if value.startswith(("havolani och ", "brauzerda havolani och ")):
        target = re.sub(r"^(brauzerda havolani och|havolani och)\s+", "", raw_value, flags=re.IGNORECASE)
        return VoiceCommand("browser_click_link", argument=target.strip())
    if value.startswith("brauzerda maydon "):
        match = re.match(r"^brauzerda maydon (.+?) ga (.+?) yoz$", raw_value, re.IGNORECASE)
        if match:
            return VoiceCommand("browser_fill", argument=f"{match.group(1).strip()}|{match.group(2).strip()}")

    # GitHub voice commands: repository discovery, inspection and safe file editing.
    if value in {"github repolarim", "githubdagi repolarim", "github repositorylarim", "githubdagi repositorylarim", "github repolarimni korsat", "github repositorylarimni korsat"}:
        return VoiceCommand("github_list")
    if value.startswith("github "):
        match = re.match(r"^github\s+(?:repozitoriy\s+|repo\s+)?([a-z0-9_.-]+/[a-z0-9_.-]+)\s+(?:haqida|malumot(?:\s+ber)?)$", raw_value, re.IGNORECASE)
        if match:
            return VoiceCommand("github_info", argument=match.group(1))
        match = re.match(r"^github\s+([a-z0-9_.-]+/[a-z0-9_.-]+)\s+(?:ni\s+)?och$", raw_value, re.IGNORECASE)
        if match:
            return VoiceCommand("github_open", argument=match.group(1))
        match = re.match(r"^github\s+([a-z0-9_.-]+/[a-z0-9_.-]+)\s+(?:fayllar(?:ini)?|fayl tuzilmasi|papkalar(?:ni)?)\s*(?:ko'?rsat|och)?$", raw_value, re.IGNORECASE)
        if match:
            return VoiceCommand("github_tree", argument=match.group(1))
        match = re.match(r"^github\s+([a-z0-9_.-]+/[a-z0-9_.-]+)\s+fayl\s+(.+?)\s+(?:ni\s+)?(?:och|oqib ber)$", raw_value, re.IGNORECASE)
        if match:
            return VoiceCommand("github_read_file", argument=f"{match.group(1)}|{match.group(2).strip()}")
        match = re.match(r"^github\s+([a-z0-9_.-]+/[a-z0-9_.-]+)\s+fayl\s+(.+?)\s+ni\s+o'?zgartir\s+(.+)$", raw_value, re.IGNORECASE)
        if match:
            return VoiceCommand("github_edit_file", argument=f"{match.group(1)}|{match.group(2).strip()}|{match.group(3).strip()}")

    # Telegram user-account integration (separate from Telegram Desktop automation).
    if value in {
        "telegram akkauntimga ulan", "telegram akkauntga ulan",
        "telegram akkauntimga ulanish", "telegram akkauntga ulanish",
    }:
        return VoiceCommand("telegram_user_login")
    if value in {
        "telegram chatlarimni korsat", "telegramdagi chatlarimni korsat",
        "telegram chatlar royxatini korsat", "telegramdagi chatlar royxatini korsat",
    }:
        return VoiceCommand("telegram_user_dialogs")
    if value in {
        "telegram kontaktlarimni korsat", "telegramdagi kontaktlarimni korsat",
        "telegram kontaktlar royxatini korsat",
    }:
        return VoiceCommand("telegram_user_contacts")

    # Telegram user-account operations (Telethon, independent of Desktop automation).
    if value in {"telegram yangi xabarlarni tingla", "telegram xabarlarni tingla", "telegram kiruvchi xabarlarni tingla"}:
        return VoiceCommand("telegram_user_listen_start")
    if value in {"telegram xabarlarni tinglashni toxtat", "telegram tinglashni toxtat", "telegram yangi xabarlarni toxtat"}:
        return VoiceCommand("telegram_user_listen_stop")
    if value in {"telegram akkauntdan xabar yubor", "telegram akkauntimdan xabar yubor", "telegram user akkauntdan xabar yubor"}:
        return VoiceCommand("telegram_user_send_start")
    history_match = re.match(
        r"^telegram\\s+(?:chat\\s+)?([@a-z0-9_+-]+)\\s+(?:chat\\s+)?(?:tarixini|xabarlarini)\\s+(?:oqi|korsat|oqib ber)$",
        value,
    )
    if history_match:
        return VoiceCommand("telegram_user_history", argument=history_match.group(1))
    search_match = re.match(
        r"^telegram\\s+(?:chat\\s+)?([@a-z0-9_+-]+)\\s+(?:ichida|da)\\s+(.+?)\\s+(?:qidir|izla)$",
        value,
    )
    if search_match:
        return VoiceCommand(
            "telegram_user_search",
            argument=f"{search_match.group(1)}|{search_match.group(2).strip()}",
        )

    # Start Telegram message flow even when no contact is named yet.
    if value in {"telegramga xabar yubor", "telegramdan xabar yubor", "telegramda xabar yubor", "telegramga xabar jonat"}:
        return VoiceCommand("telegram_send_start")
    # Natural Uzbek requests to find a Telegram contact.
    if value.startswith(("telegramda ", "telegramdan ")) and any(
        token in value for token in ("kontakt", "top", "qidir", "och", "yoz", "xabar")
    ):
        contact = re.sub(r"^(telegramda|telegramdan)\s+", "", value)
        contact = re.sub(
            r"\s+(kontakt(ni|ni)?|kontaktli yakir|kontaktdan|topib ber|top|qidir|ochib ber|och|unga yoz|xabar yoz|xabar yubor).*$",
            "",
            contact,
        ).strip(" ,.!?")
        if contact:
            return VoiceCommand("telegram_contact_start", argument=contact)
    if any(p in value for p in ("soat necha", "soat nechi", "soat nechchi", "soat nechta", "vaqtni ayt", "vaqt necha", "soatni korsat")):
        return VoiceCommand("clock")
    if any(p in value for p in ("kalendar", "oylik jadval")): return VoiceCommand("calendar")
    if any(p in value for p in ("bugun sana", "bugungi sana", "qaysi kun", "hafta kuni")): return VoiceCommand("date")
    if any(p in value for p in ("oynani yop", "ekranni tozala", "panelni yashir", "yashir")): return VoiceCommand("hide")
    if any(p in value for p in ("taymerni bekor", "taymerni toxta", "taymerni toxtat")): return VoiceCommand("timer_cancel")
    if "taymer" in value or "minutdan keyin eslat" in value:
        m=re.search(r"\b(\d{1,3})\b",value); amount=int(m.group(1)) if m else 0
        if not amount:
            for word,num in _NUMBER_WORDS.items():
                if re.search(rf"\b{word}\b",value): amount=num; break
        if amount>0: return VoiceCommand("timer_start", amount*(60 if "daqiqa" in value or "minut" in value else 1))
        return VoiceCommand("timer_help")
    if any(p in value for p in ("batareya", "zaryad qancha", "quvvat qancha")): return VoiceCommand("battery")
    if any(p in value for p in ("kompyuter haqida", "tizim malumoti", "noutbuk malumoti")): return VoiceCommand("system_info")
    if value.startswith(("hisobla ", "hisoblab ber ", "necha boladi ")):
        expr=re.sub(r"^(hisobla|hisoblab ber|necha boladi)\s+","",value)
        return VoiceCommand("calculate", argument=expr)
    if value.startswith(("internetdan qidir ", "google da qidir ", "qidir ")):
        return VoiceCommand("web_search", argument=re.sub(r"^(internetdan qidir|google da qidir|qidir)\s+","",value))
    for prefix in ("bloknotni och","notepadni och","kalkulyatorni och","kalkulyator och","fayl menejerini och","sozlamalarni och","paintni och","vazifalar menejerini och"):
        if value.startswith(prefix):
            key=prefix.replace("ni och","").replace("ni och","").replace(" och","")
            return VoiceCommand("open_app", argument={"bloknot":"bloknot","notepad":"notepad","kalkulyator":"kalkulyator","fayl menejeri":"fayl menejeri","sozlamalar":"sozlamalar","paint":"paint","vazifalar menejeri":"vazifalar menejeri"}.get(key,key))
    for name in ("ish stoli","yuklamalar","hujjatlar","rasmlar"):
        if f"{name}ni och" in value or f"{name}ni korsat" in value: return VoiceCommand("open_folder", argument=name)
    for site in ("youtube","google","github","telegram","railway"):
        if f"{site}ni och" in value or f"{site} saytini och" in value: return VoiceCommand("open_website", argument=site)
    if value in {"salom","assalomu alaykum"}: return VoiceCommand("greeting")
    if value in {"toxta","toxtat","chiq","yakunla","xayr"}: return VoiceCommand("exit")
    return VoiceCommand("unknown")
