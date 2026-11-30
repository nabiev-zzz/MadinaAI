"""Visible browser automation for MADINA AI using a persistent Playwright profile.

The browser is shown to the user. Form fields may be filled, but submissions,
downloads, payments, account changes and other consequential actions require
separate explicit confirmation and are intentionally not automated here.
"""
from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import quote, urlparse

from playwright.sync_api import BrowserContext, Page, sync_playwright

from app.core.settings import PROJECT_ROOT


class BrowserActionError(RuntimeError):
    """Safe browser action error."""


class BrowserController:
    def __init__(self) -> None:
        self._playwright = None
        self._context: BrowserContext | None = None
        self._page: Page | None = None
        self.profile_dir = PROJECT_ROOT / "data" / "browser_profile"

    @staticmethod
    def _url(value: str) -> str:
        value = value.strip()
        if not value:
            raise BrowserActionError("Sayt manzilini ayting.")
        if not re.match(r"^https?://", value, re.IGNORECASE):
            value = "https://" + value
        parsed = urlparse(value)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            raise BrowserActionError("Faqat http yoki https sayt manzili mumkin.")
        return value

    def _ensure_page(self) -> Page:
        if self._page and not self._page.is_closed():
            return self._page
        try:
            if self._context is None:
                self.profile_dir.mkdir(parents=True, exist_ok=True)
                self._playwright = sync_playwright().start()
                # Use the user's installed Google Chrome, not a hidden/background browser.
                # The dedicated MADINA profile keeps browser state separate from the
                # user's everyday Chrome profile and avoids locking their open Chrome.
                self._context = self._playwright.chromium.launch_persistent_context(
                    user_data_dir=str(self.profile_dir),
                    channel="chrome",
                    headless=False,
                    viewport={"width": 1440, "height": 900},
                    args=["--autoplay-policy=no-user-gesture-required"],
                )
            self._page = self._context.pages[0] if self._context.pages else self._context.new_page()
            return self._page
        except Exception as exc:
            self.close()
            raise BrowserActionError(
                "Google Chrome ishga tushmadi. Kompyuterda Google Chrome o'rnatilganini "
                "tekshiring. Texnik sabab: " + str(exc)[:240]
            ) from exc

    def open(self, url: str = "https://www.google.com") -> str:
        page = self._ensure_page()
        target = self._url(url)
        page.goto(target, wait_until="domcontentloaded", timeout=30000)
        return f"Brauzerda {page.title() or target} sahifasini ochdim."

    def navigate(self, url: str) -> str:
        return self.open(url)

    def search(self, query: str) -> str:
        if not query.strip():
            raise BrowserActionError("Nimani qidirishimni ayting.")
        return self.open("https://www.google.com/search?q=" + quote(query.strip()))

    def play_youtube_music(self, query: str = "") -> str:
        """Open a YouTube music search, select the first video and verify playback."""
        from urllib.parse import quote

        search = query.strip() or "relaxing popular music mix"
        page = self._ensure_page()
        target = "https://www.youtube.com/results?search_query=" + quote(search)
        page.goto(target, wait_until="domcontentloaded", timeout=30000)
        try:
            # YouTube changes result-card markup; try several selectors.
            video_link = None
            for selector in (
                "ytd-video-renderer a#video-title",
                "a#video-title",
                'ytd-video-renderer a[href*="/watch"]',
            ):
                candidate = page.locator(selector).first
                try:
                    candidate.wait_for(state="visible", timeout=5000)
                    video_link = candidate
                    break
                except Exception:
                    continue
            if video_link is None:
                raise BrowserActionError(
                    "YouTube qidiruv natijasida video havolasi topilmadi. "
                    "Rozilik yoki kirish oynasi chiqmaganini tekshiring."
                )
            video_link.click(timeout=10000)
            page.wait_for_url(re.compile(r"youtube\.com/watch"), timeout=20000)
            page.wait_for_timeout(3000)
            video = page.locator("video").first
            video.wait_for(state="attached", timeout=12000)
            state = video.evaluate("""async (v) => {
                v.muted = false;
                v.volume = 1;
                if (v.paused) {
                    try { await v.play(); } catch (_) {}
                }
                await new Promise(resolve => setTimeout(resolve, 1200));
                return {
                    paused: v.paused,
                    ready: v.readyState,
                    title: document.title,
                    error: v.error ? v.error.code : null
                };
            }""")
            if state.get("paused"):
                return "YouTube'da video ochildi, ammo ijro boshlanmadi. Sahifadagi Play tugmasini bosish kerak."
            return "YouTube'da musiqa ijro etilyapti: " + (state.get("title") or search)
        except Exception as exc:
            raise BrowserActionError(
                "YouTube'da video topish yoki ijro etishda xatolik yuz berdi: "
                + str(exc)[:260]
            ) from exc

    def stop_youtube_music(self) -> str:
        """Pause the currently playing YouTube video without closing the browser."""
        page = self._ensure_page()
        if "youtube.com" not in page.url:
            raise BrowserActionError("Hozir brauzerda YouTube videosi ochiq emas.")
        video = page.locator("video").first
        if video.count() == 0:
            raise BrowserActionError("To'xtatish uchun YouTube videosi topilmadi.")
        video.evaluate("(v) => v.pause()")
        return "YouTube musiqasini to'xtatdim."

    def read_page(self) -> str:
        page = self._ensure_page()
        try:
            page.wait_for_load_state("domcontentloaded", timeout=5000)
        except Exception:
            pass
        title = page.title()
        text = page.locator("body").inner_text(timeout=10000)
        text = re.sub(r"\n{3,}", "\n\n", text).strip()
        if not text:
            raise BrowserActionError("Sahifada o'qiladigan matn topilmadi.")
        return f"Sahifa: {title}\nManzil: {page.url}\n\n{text[:12000]}"

    def click_link(self, text: str) -> str:
        if not text.strip():
            raise BrowserActionError("Qaysi havolani ochishimni ayting.")
        page = self._ensure_page()
        link = page.get_by_role("link", name=text.strip(), exact=False).first
        link.click(timeout=8000)
        page.wait_for_load_state("domcontentloaded", timeout=10000)
        return f"{text} havolasini ochdim."

    def fill_field(self, label: str, value: str) -> str:
        if not label.strip():
            raise BrowserActionError("Qaysi maydonni to'ldirishimni ayting.")
        page = self._ensure_page()
        field = page.get_by_label(label.strip(), exact=False).first
        if field.count() == 0:
            field = page.get_by_placeholder(label.strip(), exact=False).first
        if field.count() == 0:
            raise BrowserActionError("Bunday nomli maydon topilmadi.")
        field.fill(value)
        return f"{label} maydoniga matn kiritdim. Yuborish yoki saqlashni o'zimcha bajarmadim."

    def close(self) -> None:
        try:
            if self._context:
                self._context.close()
        except Exception:
            pass
        try:
            if self._playwright:
                self._playwright.stop()
        except Exception:
            pass
        self._context = None
        self._page = None
        self._playwright = None


_controller: BrowserController | None = None


def browser_action(action: str, argument: str = "") -> str:
    global _controller
    if _controller is None:
        _controller = BrowserController()
    if action == "browser_open":
        return _controller.open(argument or "https://www.google.com")
    if action == "browser_navigate":
        return _controller.navigate(argument)
    if action == "browser_search":
        return _controller.search(argument)
    if action == "music_play":
        return _controller.play_youtube_music(argument)
    if action == "music_stop":
        return _controller.stop_youtube_music()
    if action == "browser_read":
        return _controller.read_page()
    if action == "browser_click_link":
        return _controller.click_link(argument)
    if action == "browser_fill":
        label, separator, value = argument.partition("|")
        if not separator:
            raise BrowserActionError("Maydon nomi va matnni ayting.")
        return _controller.fill_field(label, value)
    raise BrowserActionError("Bu brauzer amali mavjud emas.")
