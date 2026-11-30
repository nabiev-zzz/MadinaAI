"""Visible Google Chrome automation for MADINA AI using Selenium 4.

Chrome runs with a dedicated persistent MADINA profile. This keeps its
cookies/login separate from the user's normal Chrome profile.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlparse

from selenium import webdriver
from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from app.core.settings import PROJECT_ROOT


class BrowserActionError(RuntimeError):
    """Safe browser action error."""


class BrowserController:
    def __init__(self) -> None:
        self.driver: Any | None = None
        self.profile_dir = PROJECT_ROOT / "data" / "chrome_agent_profile"
        self.wait_seconds = 15
        self.music_queue: list[tuple[str, str]] = []
        self.music_index = -1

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

    def _ensure_driver(self):
        if self.driver is not None:
            try:
                _ = self.driver.current_url
                return self.driver
            except WebDriverException:
                self.driver = None

        try:
            self.profile_dir.mkdir(parents=True, exist_ok=True)
            options = Options()
            options.add_argument("--autoplay-policy=no-user-gesture-required")
            options.add_argument(f"--user-data-dir={self.profile_dir}")
            options.add_argument("--start-maximized")
            # Selenium Manager (Selenium 4) resolves a compatible ChromeDriver.
            self.driver = webdriver.Chrome(options=options)
            self.driver.set_page_load_timeout(40)
            return self.driver
        except Exception as exc:
            self.driver = None
            raise BrowserActionError(
                "Google Chrome ishga tushmadi. Chrome o'rnatilganini tekshiring. "
                "Selenium Manager birinchi ishga tushishda internet orqali ChromeDriver "
                "topishi mumkin. Texnik sabab: " + str(exc)[:220]
            ) from exc

    def open(self, url: str = "https://www.google.com") -> str:
        driver = self._ensure_driver()
        target = self._url(url)
        driver.get(target)
        return f"Brauzerda {driver.title or target} sahifasini ochdim."

    def navigate(self, url: str) -> str:
        return self.open(url)

    def open_url(self, url: str) -> str:
        return self.open(url)

    def search(self, query: str) -> str:
        if not query.strip():
            raise BrowserActionError("Nimani qidirishimni ayting.")
        return self.open("https://www.google.com/search?q=" + quote(query.strip()))

    def play_youtube_music(self, query: str = "") -> str:
        """Search YouTube, open the first visible result and verify playback."""
        search = query.strip() or "popular music hits"
        driver = self._ensure_driver()
        target = "https://www.youtube.com/results?search_query=" + quote(search)
        try:
            driver.get(target)
            wait = WebDriverWait(driver, self.wait_seconds)
            selectors = (
                (By.CSS_SELECTOR, "ytd-video-renderer a#video-title"),
                (By.CSS_SELECTOR, "a#video-title"),
                (By.CSS_SELECTOR, "ytd-video-renderer a[href*='/watch']"),
            )
            first = None
            last_error = None
            for locator in selectors:
                try:
                    first = wait.until(EC.element_to_be_clickable(locator))
                    if first.is_displayed():
                        break
                    first = None
                except TimeoutException as exc:
                    last_error = exc
            if first is None:
                raise BrowserActionError(
                    "YouTube qidiruv natijasida video topilmadi. Rozilik yoki kirish "
                    "oynasi chiqqan bo'lishi mumkin."
                ) from last_error

            # Keep a local queue from YouTube search results so "next/previous"
            # works even when the video is not part of a playlist.
            results = driver.find_elements(By.CSS_SELECTOR, "ytd-video-renderer a#video-title")
            queue: list[tuple[str, str]] = []
            seen: set[str] = set()
            for item in results:
                href = item.get_attribute("href") or ""
                label = (item.get_attribute("title") or item.text or "").strip()
                if "/watch" in href and href not in seen:
                    seen.add(href)
                    queue.append((href, label))
                if len(queue) >= 20:
                    break
            selected_href = first.get_attribute("href") or ""
            title = (first.get_attribute("title") or first.text or search).strip()
            if selected_href and "/watch" in selected_href:
                driver.get(selected_href)
            else:
                first.click()
            wait.until(lambda d: "youtube.com/watch" in d.current_url)
            if queue:
                self.music_queue = queue
                self.music_index = next(
                    (i for i, (href, _label) in enumerate(queue) if href == driver.current_url),
                    0,
                )
            video = wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "video"))
            )
            driver.execute_script(
                """
                const v = arguments[0];
                v.muted = false;
                v.volume = 1.0;
                if (v.paused) {
                    const p = v.play();
                    if (p && p.catch) p.catch(() => {});
                }
                """,
                video,
            )
            WebDriverWait(driver, 12).until(
                lambda d: d.execute_script(
                    "const v=document.querySelector('video'); "
                    "return !!v && !v.paused && v.readyState >= 2;"
                )
            )
            actual_title = driver.title or title or search
            return "YouTube'da musiqa ijro etilyapti: " + actual_title
        except BrowserActionError:
            raise
        except Exception as exc:
            raise BrowserActionError(
                "YouTube'da video topish yoki ijro etishda xatolik yuz berdi: "
                + str(exc)[:240]
            ) from exc

    def _require_driver(self):
        """Return the existing controlled Chrome session without launching a new one."""
        if self.driver is None:
            raise BrowserActionError("Madina boshqargan Chrome oynasi hozir ochiq emas.")
        try:
            _ = self.driver.current_url
        except WebDriverException as exc:
            self.driver = None
            raise BrowserActionError("Chrome oynasi yopilgan yoki ulanish uzilgan.") from exc
        return self.driver

    def stop_youtube_music(self) -> str:
        driver = self._require_driver()
        if "youtube.com" not in driver.current_url:
            raise BrowserActionError("Hozir brauzerda YouTube videosi ochiq emas.")
        videos = driver.find_elements(By.CSS_SELECTOR, "video")
        if not videos:
            raise BrowserActionError("To'xtatish uchun YouTube videosi topilmadi.")
        driver.execute_script("arguments[0].pause()", videos[0])
        WebDriverWait(driver, 5).until(
            lambda d: d.execute_script("return arguments[0].paused", videos[0])
        )
        return "YouTube musiqasini to'xtatdim."

    def resume_youtube_music(self) -> str:
        driver = self._require_driver()
        if "youtube.com" not in driver.current_url:
            raise BrowserActionError("Hozir YouTube videosi ochiq emas.")
        video = WebDriverWait(driver, self.wait_seconds).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "video"))
        )
        result = driver.execute_async_script(
            """
            const v = arguments[0], done = arguments[arguments.length - 1];
            v.muted = false;
            v.volume = 1.0;
            const p = v.play();
            if (p && p.then) {
                p.then(() => done({ok: !v.paused, ready: v.readyState}))
                 .catch(e => done({ok: false, error: String(e)}));
            } else {
                setTimeout(() => done({ok: !v.paused, ready: v.readyState}), 500);
            }
            """,
            video,
        )
        if not result or not result.get("ok"):
            reason = result.get("error", "video paused") if result else "no playback state"
            raise BrowserActionError("YouTube ijroni davom ettira olmadi: " + str(reason)[:180])
        WebDriverWait(driver, 5).until(
            lambda d: d.execute_script(
                "const v=document.querySelector('video'); return !!v && !v.paused && v.readyState >= 2;"
            )
        )
        return "YouTube musiqasini davom ettirdim."

    def close_youtube_tab(self) -> str:
        driver = self._require_driver()
        if "youtube.com" not in driver.current_url:
            raise BrowserActionError("Hozirgi sahifa YouTube emas.")
        if len(driver.window_handles) > 1:
            current = driver.current_window_handle
            driver.close()
            remaining = driver.window_handles
            driver.switch_to.window(remaining[-1])
        else:
            driver.get("about:blank")
        return "YouTube sahifasini yopdim."

    def pause_play(self) -> str:
        driver = self._require_driver()
        button = WebDriverWait(driver, self.wait_seconds).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, "button.ytp-play-button"))
        )
        label = button.get_attribute("aria-label") or ""
        button.click()
        return "Videoni to'xtatdim." if "pause" in label.lower() else "Videoni davom ettirdim."

    def next_video(self) -> str:
        driver = self._require_driver()
        button = WebDriverWait(driver, self.wait_seconds).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, "a.ytp-next-button"))
        )
        button.click()
        return "Keyingi videoni ochdim."

    def _move_music_queue(self, step: int) -> str:
        driver = self._require_driver()
        if "youtube.com/watch" not in driver.current_url:
            raise BrowserActionError("YouTube'da hozir ijro etilayotgan video topilmadi.")
        if not self.music_queue or self.music_index < 0:
            raise BrowserActionError(
                "Oldingi/keyingi qo'shiq ro'yxati mavjud emas. Avval Madinadan musiqa qidirishni so'rang."
            )
        target = self.music_index + step
        if target < 0:
            raise BrowserActionError("Bu ro'yxatda oldingi qo'shiq yo'q.")
        if target >= len(self.music_queue):
            raise BrowserActionError("Qidiruv ro'yxatidagi keyingi qo'shiq qolmagan.")
        href, title = self.music_queue[target]
        driver.get(href)
        WebDriverWait(driver, self.wait_seconds).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "video"))
        )
        WebDriverWait(driver, self.wait_seconds).until(
            lambda d: d.execute_script(
                "const v=document.querySelector('video'); return !!v && v.readyState >= 2;"
            )
        )
        video = driver.find_element(By.CSS_SELECTOR, "video")
        driver.execute_script(
            "const v=arguments[0]; v.muted=false; if(v.paused){const p=v.play(); if(p&&p.catch)p.catch(()=>{});}",
            video,
        )
        WebDriverWait(driver, 10).until(
            lambda d: d.execute_script(
                "const v=document.querySelector('video'); return !!v && !v.paused && v.readyState >= 2;"
            )
        )
        self.music_index = target
        return ("Keyingi qo'shiq: " if step > 0 else "Oldingi qo'shiq: ") + (driver.title or title)

    def next_video(self) -> str:
        return self._move_music_queue(1)

    def previous_video(self) -> str:
        return self._move_music_queue(-1)

    def set_volume(self, percent: int) -> str:
        value = max(0, min(100, int(percent)))
        driver = self._require_driver()
        driver.execute_script(
            "const v=document.querySelector('video'); if(v) v.volume=arguments[0];",
            value / 100,
        )
        return f"Ovoz balandligi {value} foizga o'rnatildi."

    def unmute(self) -> str:
        driver = self._require_driver()
        driver.execute_script(
            "const v=document.querySelector('video'); if(v) v.muted=false;"
        )
        return "Ovoz yoqildi."

    def read_page(self) -> str:
        driver = self._ensure_driver()
        title = driver.title
        text = driver.find_element(By.TAG_NAME, "body").text
        text = re.sub(r"\n{3,}", "\n\n", text).strip()
        if not text:
            raise BrowserActionError("Sahifada o'qiladigan matn topilmadi.")
        return f"Sahifa: {title}\nManzil: {driver.current_url}\n\n{text[:12000]}"

    def click_link(self, text: str) -> str:
        if not text.strip():
            raise BrowserActionError("Qaysi havolani ochishimni ayting.")
        driver = self._ensure_driver()
        link = WebDriverWait(driver, self.wait_seconds).until(
            EC.element_to_be_clickable(
                (By.XPATH, f"//a[contains(normalize-space(.), {self._xpath_literal(text.strip())})]")
            )
        )
        link.click()
        return f"{text} havolasini ochdim."

    @staticmethod
    def _xpath_literal(value: str) -> str:
        if "'" not in value:
            return f"'{value}'"
        if '"' not in value:
            return f'"{value}"'
        parts = value.split("'")
        return "concat(" + ', " ", '.join(f"'{part}'" for part in parts) + ")"

    def fill_field(self, label: str, value: str) -> str:
        if not label.strip():
            raise BrowserActionError("Qaysi maydonni to'ldirishimni ayting.")
        driver = self._ensure_driver()
        candidates = driver.find_elements(
            By.XPATH,
            f"//input[@aria-label={self._xpath_literal(label.strip())}]"
            f" | //textarea[@aria-label={self._xpath_literal(label.strip())}]"
            f" | //input[@placeholder={self._xpath_literal(label.strip())}]"
            f" | //textarea[@placeholder={self._xpath_literal(label.strip())}]",
        )
        if not candidates:
            raise BrowserActionError("Bunday nomli maydon topilmadi.")
        candidates[0].clear()
        candidates[0].send_keys(value)
        return f"{label} maydoniga matn kiritdim. Yuborish yoki saqlashni o'zimcha bajarmadim."

    def close(self) -> None:
        driver = self._require_driver()
        try:
            driver.quit()
        except WebDriverException as exc:
            self.driver = None
            raise BrowserActionError("Chrome oynasini yopishda xatolik yuz berdi.") from exc
        self.driver = None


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
    if action == "music_resume":
        return _controller.resume_youtube_music()
    if action == "browser_close_tab":
        return _controller.close_youtube_tab()
    if action in {"music_pause", "music_toggle"}:
        return _controller.pause_play()
    if action == "music_next":
        return _controller.next_video()
    if action == "music_previous":
        return _controller.previous_video()
    if action == "music_unmute":
        return _controller.unmute()
    if action == "browser_read":
        return _controller.read_page()
    if action == "browser_click_link":
        return _controller.click_link(argument)
    if action == "browser_fill":
        label, separator, value = argument.partition("|")
        if not separator:
            raise BrowserActionError("Maydon nomi va matnni ayting.")
        return _controller.fill_field(label, value)
    if action == "browser_close":
        _controller.close()
        return "Madina boshqargan Chrome oynasini yopdim."
    raise BrowserActionError("Bu brauzer amali mavjud emas.")
