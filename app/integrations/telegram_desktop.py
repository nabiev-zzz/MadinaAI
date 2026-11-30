"""User-confirmed Telegram Desktop actions for Windows."""
from __future__ import annotations

import os
import shutil
import webbrowser
from pathlib import Path


def open_telegram() -> str:
    """Open the installed Telegram Desktop app, with a web fallback."""
    candidates = [
        Path(os.environ.get("APPDATA", "")) / "Telegram Desktop" / "Telegram.exe",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Telegram Desktop" / "Telegram.exe",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Telegram Desktop" / "Telegram.exe",
        Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Telegram Desktop" / "Telegram.exe",
    ]
    located = shutil.which("Telegram.exe")
    if located:
        candidates.insert(0, Path(located))
    for executable in candidates:
        if executable.is_file():
            os.startfile(str(executable))
            return "Telegram Desktop dasturini ochdim."
    try:
        os.startfile("tg://")
        return "Telegram Desktop dasturini ochishga buyruq berdim."
    except OSError:
        webbrowser.open("https://web.telegram.org/")
        return "Telegram Desktop topilmadi, Telegram Web sahifasini ochdim."


def send_telegram_message(message: str) -> None:
    """Paste and send text only when Telegram is the active foreground window."""
    text = message.strip()
    if not text:
        raise ValueError("Xabar matni bo'sh.")
    try:
        import pyautogui
        import pygetwindow
        import pyperclip
    except ImportError as exc:
        raise RuntimeError(
            "Telegram orqali yuborish uchun pyautogui, pygetwindow va pyperclip paketlari kerak."
        ) from exc

    active = pygetwindow.getActiveWindow()
    title = (getattr(active, "title", "") or "").lower()
    if "telegram" not in title:
        raise RuntimeError(
            "Telegram oynasi faol emas. Kerakli kontakt chatini ochib, Telegram oynasini oldinga chiqaring."
        )

    pyperclip.copy(text)
    pyautogui.hotkey("ctrl", "v")
    pyautogui.press("enter")


def search_telegram_contact(contact: str) -> None:
    """Search Telegram Desktop for a contact; leave result selection to the user."""
    name = contact.strip()
    if not name:
        raise ValueError("Kontakt ismi aytilmadi.")
    try:
        import pyautogui
        import pygetwindow
        import pyperclip
    except ImportError as exc:
        raise RuntimeError("Telegram boshqaruvi uchun kerakli paketlar o'rnatilmagan.") from exc

    active = pygetwindow.getActiveWindow()
    title = (getattr(active, "title", "") or "").lower()
    if "telegram" not in title:
        open_telegram()
        pyautogui.sleep(2)
        active = pygetwindow.getActiveWindow()
        title = (getattr(active, "title", "") or "").lower()
    if "telegram" not in title:
        raise RuntimeError("Telegram oynasi ochilmadi yoki faol emas.")

    pyautogui.hotkey("ctrl", "k")
    pyautogui.sleep(0.4)
    pyperclip.copy(name)
    pyautogui.hotkey("ctrl", "v")
    pyautogui.sleep(1.2)
