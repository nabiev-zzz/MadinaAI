"""Responsive, high-DPI futuristic HUD for MADINA AI."""
from __future__ import annotations

import calendar
import ctypes
import math
import queue
import threading
import time
import tkinter as tk
from datetime import datetime


def _enable_windows_dpi_awareness() -> None:
    """Prevent Windows from bitmap-stretching the interface on HiDPI screens."""
    if __import__("sys").platform != "win32":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


months_uz = [
    "yanvar", "fevral", "mart", "aprel", "may", "iyun",
    "iyul", "avgust", "sentabr", "oktabr", "noyabr", "dekabr",
]


class MadinaDashboard:
    """Scalable 1880px-class voice HUD with live on-screen subtitles."""

    DESIGN_W = 1880
    DESIGN_H = 1000
    BG = "#050914"
    CYAN = "#48dcff"
    PURPLE = "#bd91ff"
    MINT = "#77f2d0"
    GOLD = "#ffc978"

    def __init__(self) -> None:
        _enable_windows_dpi_awareness()
        self.root = tk.Tk()
        self.root.title("MADINA AI  |  PERSONAL INTELLIGENCE")
        self.root.geometry("1880x1000")
        self.root.minsize(1280, 760)
        self.root.configure(bg=self.BG)
        try:
            self.root.state("zoomed")
        except tk.TclError:
            pass

        self.events: queue.Queue[tuple[str, str]] = queue.Queue()
        self.phase = 0.0
        self.state = "boot"
        self.panel = "home"
        self.timer_end: float | None = None
        self.timer_done = False
        self.on_timer_finished = None
        self.on_text_submitted = None
        self.chat_history: list[tuple[str, str]] = []
        self.subtitle_speaker = "MADINA"
        self.subtitle_text = "Ovozli buyruqingizni kutyapman..."
        self.user_caption = ""
        self._closing = False
        self._last_size = (0, 0)
        self.root.protocol("WM_DELETE_WINDOW", self._close)
        self._build()

    def _build(self) -> None:
        self.canvas = tk.Canvas(
            self.root, bg=self.BG, highlightthickness=0, bd=0, relief="flat"
        )
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", self._on_resize)
        self._draw_static()
        self.chat_frame = tk.Frame(self.root, bg="#10243b", bd=0, highlightthickness=1,
                                   highlightbackground="#315b82")
        self.chat_entry = tk.Entry(
            self.chat_frame, bg="#0b192b", fg="#e6f4ff", insertbackground="#48dcff",
            relief="flat", bd=0, font=("Segoe UI", 12),
        )
        self.chat_entry.pack(side="left", fill="both", expand=True, padx=(12, 8), pady=7)
        self.chat_entry.insert(0, "Madina bilan yozish...")
        self.chat_entry.bind("<FocusIn>", self._clear_placeholder)
        self.chat_entry.bind("<Return>", self._submit_text)
        self.send_button = tk.Button(
            self.chat_frame, text="YUBORISH  ➤", command=self._submit_text,
            bg="#17456a", fg="#e9f7ff", activebackground="#23618d",
            activeforeground="#ffffff", relief="flat", bd=0,
            font=("Segoe UI", 9, "bold"), padx=16, cursor="hand2",
        )
        self.send_button.pack(side="right", fill="y", padx=5, pady=5)
        self.chat_window = self.canvas.create_window(
            *self._p(1100, 938), window=self.chat_frame, width=980, height=44,
            anchor="center", tags="controls",
        )
        self._position_controls()

    def _scale(self) -> tuple[float, float]:
        w = max(self.canvas.winfo_width(), 1280)
        h = max(self.canvas.winfo_height(), 760)
        return w / self.DESIGN_W, h / self.DESIGN_H

    def _p(self, x: float, y: float) -> tuple[float, float]:
        sx, sy = self._scale()
        return x * sx, y * sy

    def _f(self, size: int) -> int:
        sx, sy = self._scale()
        return max(8, int(size * min(sx, sy)))

    def _on_resize(self, _event=None) -> None:
        if self._closing:
            return
        size = (self.canvas.winfo_width(), self.canvas.winfo_height())
        if size != self._last_size:
            self._last_size = size
            self._draw_static()
            self._position_controls()

    def _position_controls(self) -> None:
        if not hasattr(self, "chat_window") or self._closing:
            return
        sx, sy = self._scale()
        px, py = self._p(1100, 938)
        self.canvas.coords(self.chat_window, px, py)
        self.canvas.itemconfigure(
            self.chat_window, width=max(420, int(980 * sx)),
            height=max(36, int(44 * sy)),
        )

    def _clear_placeholder(self, _event=None) -> None:
        if self.chat_entry.get() == "Madina bilan yozish...":
            self.chat_entry.delete(0, "end")

    def _submit_text(self, _event=None) -> None:
        message = self.chat_entry.get().strip()
        if not message or message == "Madina bilan yozish...":
            return
        callback = self.on_text_submitted
        if callback is None:
            self.subtitle_speaker = "TIZIM"
            self.subtitle_text = "Matnli suhbat hozircha ulanmagan."
            return
        self.chat_entry.delete(0, "end")
        callback(message)

    def _rect(self, x1, y1, x2, y2, *, fill="", outline="", width=1, tags="dynamic"):
        ax, ay = self._p(x1, y1)
        bx, by = self._p(x2, y2)
        self.canvas.create_rectangle(
            ax, ay, bx, by, fill=fill, outline=outline,
            width=max(1, self._f(width)), tags=tags
        )

    def _text(self, x, y, value, *, size=12, color=None, bold=False,
              anchor="center", family="Segoe UI", tags="dynamic"):
        px, py = self._p(x, y)
        self.canvas.create_text(
            px, py, text=value, fill=color or "#e6f4ff",
            font=(family, self._f(size), "bold" if bold else "normal"),
            anchor=anchor, tags=tags
        )

    def _line(self, points, *, color, width=1, tags="dynamic"):
        coords = []
        for x, y in points:
            px, py = self._p(x, y)
            coords.extend((px, py))
        self.canvas.create_line(
            *coords, fill=color, width=max(1, self._f(width)), tags=tags
        )

    def _oval(self, cx, cy, radius, *, outline, fill="", width=1, tags="dynamic"):
        sx, sy = self._scale()
        px, py = self._p(cx, cy)
        rx, ry = radius * sx, radius * sy
        self.canvas.create_oval(
            px-rx, py-ry, px+rx, py+ry, outline=outline,
            fill=fill, width=max(1, self._f(width)), tags=tags
        )

    def _draw_static(self) -> None:
        if not hasattr(self, "canvas") or self._closing:
            return
        self.canvas.delete("static")
        self._rect(0, 0, self.DESIGN_W, self.DESIGN_H, fill=self.BG, tags="static")
        for x in range(40, self.DESIGN_W, 80):
            self._line([(x, 100), (x, 940)], color="#0b1729", tags="static")
        for y in range(120, 960, 80):
            self._line([(30, y), (1850, y)], color="#0b1729", tags="static")

        self._rect(34, 24, 1846, 100, fill="#091426", outline="#24466f", tags="static")
        self._text(70, 61, "MADINA", size=27, color="#eff8ff", bold=True,
                   anchor="w", tags="static")
        self._text(224, 64, "PERSONAL INTELLIGENCE", size=11, color="#7899c0",
                   anchor="w", family="Consolas", tags="static")
        self._oval(1540, 62, 5, outline=self.MINT, fill=self.MINT, tags="static")
        self._text(1560, 62, "VOICE CORE", size=10, color="#a5c5e6",
                   anchor="w", family="Consolas", tags="static")
        self._text(1798, 62, "UZ  /  LOCAL HUD", size=10, color="#6f91b8",
                   anchor="e", family="Consolas", tags="static")

        self._rect(34, 122, 340, 835, fill="#081323", outline="#1a3556", tags="static")
        self._rect(1540, 122, 1846, 835, fill="#081323", outline="#1a3556", tags="static")
        self._rect(34, 855, 1846, 966, fill="#081323", outline="#1a3556", tags="static")
        self._text(60, 884, "LIVE CAPTIONS", size=10, color="#74a2d3",
                   anchor="w", family="Consolas", tags="static")
        self._text(1818, 944, "MADINA AI  •  HIGH-DPI INTERFACE", size=9,
                   color="#426387", anchor="e", family="Consolas", tags="static")

    def handle_event(self, event: str, detail: str = "") -> None:
        self.events.put((event, detail))

    def _close(self) -> None:
        if self._closing:
            return
        self._closing = True
        try:
            self.root.destroy()
        except tk.TclError:
            pass

    def _poll_events(self) -> None:
        if self._closing:
            return
        try:
            while True:
                try:
                    event, detail = self.events.get_nowait()
                except queue.Empty:
                    break
                if event == "state":
                    self.state = detail
                elif event == "secure_input":
                    self.chat_entry.configure(show="*" if detail == "on" else "")
                elif event == "panel":
                    self.panel = "home" if detail == "hide" else detail
                elif event in {"subtitle", "assistant_text"}:
                    self.subtitle_speaker = "MADINA"
                    self.subtitle_text = detail.strip()
                    if detail.strip():
                        self.chat_history.append(("MADINA", detail.strip()))
                        self.chat_history = self.chat_history[-8:]
                elif event in {"heard", "user_text"}:
                    self.user_caption = detail.strip()
                    self.subtitle_speaker = "SIZ"
                    self.subtitle_text = detail.strip()
                    if detail.strip():
                        self.chat_history.append(("SIZ", detail.strip()))
                        self.chat_history = self.chat_history[-8:]
                elif event == "timer_start":
                    self.timer_end = time.monotonic() + max(1, int(detail))
                    self.timer_done = False
                    self.panel = "timer"
                elif event == "timer_cancel":
                    self.timer_end = None
                    self.timer_done = False
                    if self.panel == "timer":
                        self.panel = "home"
                elif event == "timer_finished":
                    self.state = "awake"
                    try:
                        import winsound
                        winsound.MessageBeep(winsound.MB_ICONASTERISK)
                    except Exception:
                        pass
                    if self.on_timer_finished is not None:
                        threading.Thread(
                            target=self.on_timer_finished, daemon=True,
                            name="madina-timer-announcement",
                        ).start()
            self._animate()
            if not self._closing:
                self.root.after(33, self._poll_events)
        except tk.TclError:
            self._closing = True

    def _state_text(self) -> str:
        return {
            "boot": "TIZIM ISHGA TUSHMOQDA",
            "listening": "SIZNI TINGLAYAPMAN",
            "awake": "BUYRUQ KUTILMOQDA",
            "thinking": "BUYRUQ TAHLIL QILINMOQDA",
            "speaking": "MADINA GAPIRMOQDA",
            "error": "QURILMA YOKI MODEL XATOSI",
            "offline": "MADINA TO'XTATILDI",
        }.get(self.state, "MADINA TAYYOR")

    def _accent(self) -> str:
        return {
            "listening": self.CYAN, "awake": self.PURPLE,
            "thinking": self.GOLD, "speaking": self.MINT,
            "error": "#ff718c",
        }.get(self.state, "#68baff")

    def _animate(self) -> None:
        self.phase += 0.045
        self.canvas.delete("dynamic")
        cx, cy = 940, 470
        bright = self._accent()
        pulse = 1 + 0.035 * math.sin(
            self.phase * (2.5 if self.state == "listening" else 1.35)
        )

        for i in range(9):
            radius = (105 + i * 23) * pulse
            self._oval(cx, cy, radius,
                       outline=bright if i % 3 == 0 else "#183b60",
                       width=2 if i == 0 else 1)
        for i in range(72):
            angle = (math.tau * i / 72) + self.phase * 0.12
            r1, r2 = 304, 315 if i % 3 else 327
            self._line([
                (cx + math.cos(angle)*r1, cy + math.sin(angle)*r1),
                (cx + math.cos(angle)*r2, cy + math.sin(angle)*r2),
            ], color=bright if i % 6 == 0 else "#315276",
               width=2 if i % 6 == 0 else 1)

        self._oval(cx, cy, 94*pulse, outline=bright, fill="#0b2440", width=3)
        self._oval(cx, cy, 72*pulse, outline="#a9e9ff", fill="#14385b", width=2)
        self._oval(cx-23, cy-25, 13, outline="#bdeeff", fill="#bdeeff")
        self._text(cx, cy+4, "M", size=58, color="#f3fbff", bold=True)
        self._text(cx, cy+132, "MADINA AI CORE", size=14,
                   color="#d2e8ff", bold=True, family="Consolas")
        self._text(cx, cy+158, self._state_text(), size=10,
                   color=bright, family="Consolas")

        for i in range(71):
            x = cx - 280 + i * 8
            activity = 24 if self.state in {"listening", "speaking"} else 8
            amp = 4 + abs(math.sin(self.phase*2.1 + i*.42)) * activity
            self._line([(x, cy+207-amp), (x, cy+207+amp)],
                       color=bright if i % 4 == 0 else "#32648c", width=2)

        self._draw_left_panel()
        self._draw_right_panel()
        self._draw_subtitles()
        self._draw_timer()

    def _card_title(self, x, y, title):
        self._text(x+22, y+25, title, size=10, color="#79a4d2",
                   bold=True, anchor="w", family="Consolas")

    def _draw_left_panel(self) -> None:
        now = datetime.now()
        self._card_title(34, 122, "SYSTEM CLOCK")
        self._text(60, 202, now.strftime("%H:%M:%S"), size=34,
                   color="#e8f6ff", bold=True, anchor="w", family="Consolas")
        self._text(60, 237, now.strftime("%d.%m.%Y"), size=13,
                   color="#83a9d1", anchor="w", family="Consolas")
        self._line([(60, 270), (314, 270)], color="#1c3a5d")
        self._card_title(34, 292, "VOICE STATUS")
        self._oval(70, 355, 6, outline=self._accent(), fill=self._accent())
        self._text(91, 355, self._state_text(), size=10,
                   color="#cce2f8", bold=True, anchor="w", family="Consolas")
        self._line([(60, 400), (314, 400)], color="#1c3a5d")
        self._card_title(34, 420, "AI NETWORK")
        self._text(60, 476, "GEMINI  /  OPENROUTER", size=10,
                   color="#a9c6e5", anchor="w", family="Consolas")
        self._text(60, 514, "LOCAL SPEECH ENGINE", size=10,
                   color="#a9c6e5", anchor="w", family="Consolas")
        self._text(60, 552, "UZBEK  •  VOSK", size=10,
                   color="#78a1ca", anchor="w", family="Consolas")
        self._line([(60, 592), (314, 592)], color="#1c3a5d")
        self._card_title(34, 612, "INTERFACE")
        self._text(60, 668, "VOICE-FIRST EXPERIENCE", size=10,
                   color="#a9c6e5", anchor="w", family="Consolas")
        self._text(60, 704, "HIGH-DPI VECTOR HUD", size=10,
                   color="#78a1ca", anchor="w", family="Consolas")

    def _draw_right_panel(self) -> None:
        x, y = 1540, 122
        self._card_title(x, y, "INTELLIGENCE STATUS")
        self._text(x+24, y+92, "MADINA IS READY", size=13,
                   color="#d8edff", bold=True, anchor="w")
        self._text(x+24, y+130, "Voice interaction", size=11,
                   color="#83a8cf", anchor="w")
        self._text(x+24, y+160, "Natural language", size=11,
                   color="#83a8cf", anchor="w")
        self._line([(x+24, y+202), (x+276, y+202)], color="#1c3a5d")

        if self.panel == "clock":
            self._card_title(x, y+230, "LIVE CLOCK")
            now = datetime.now()
            self._text(x+24, y+300, now.strftime("%H:%M:%S"), size=28,
                       color=self.CYAN, bold=True, anchor="w", family="Consolas")
            self._text(x+24, y+340, now.strftime("%d / %m / %Y"), size=12,
                       color="#9ab9d9", anchor="w", family="Consolas")
        elif self.panel == "date":
            self._card_title(x, y+230, "TODAY")
            now = datetime.now()
            self._text(x+24, y+310, f"{now.day:02d}", size=54,
                       color=self.CYAN, bold=True, anchor="w")
            self._text(x+24, y+365, f"{months_uz[now.month-1]} {now.year}",
                       size=14, color="#9ab9d9", anchor="w")
        elif self.panel == "calendar":
            self._card_title(x, y+230, "MONTH CALENDAR")
            now = datetime.now()
            self._text(x+150, y+275, f"{months_uz[now.month-1]} {now.year}",
                       size=12, color="#d9efff", bold=True)
            weeks = calendar.monthcalendar(now.year, now.month)
            labels = ["Du", "Se", "Ch", "Pa", "Ju", "Sh", "Ya"]
            for col, label in enumerate(labels):
                self._text(x+42+col*35, y+315, label, size=9,
                           color="#77a9dc", bold=True)
            for row, week in enumerate(weeks):
                for col, day in enumerate(week):
                    if day:
                        self._text(x+42+col*35, y+350+row*31, str(day),
                                   size=10,
                                   color="#ffffff" if day == now.day else "#9bb1cb",
                                   bold=(day == now.day))
        else:
            self._card_title(x, y+230, "RECENT CONVERSATION")
            if not self.chat_history:
                self._text(x+24, y+292, "Ovoz yoki matn orqali", size=10,
                           color="#9ab9d9", anchor="w")
                self._text(x+24, y+316, "suhbatni boshlang.", size=10,
                           color="#9ab9d9", anchor="w")
            for i, (speaker, message) in enumerate(self.chat_history[-6:]):
                yy = y + 276 + i * 82
                tint = self.CYAN if speaker == "SIZ" else self.MINT
                self._text(x+24, yy, speaker, size=9, color=tint,
                           bold=True, anchor="w", family="Consolas")
                snippet = message.replace("\n", " ")
                if len(snippet) > 42:
                    snippet = snippet[:41].rstrip() + "…"
                self._text(x+24, yy+23, snippet, size=9,
                           color="#c4d8ec", anchor="w")

    def _draw_subtitles(self) -> None:
        speaker_color = self.CYAN if self.subtitle_speaker == "SIZ" else self.MINT
        self._text(62, 904, self.subtitle_speaker, size=9, color=speaker_color,
                   bold=True, anchor="w", family="Consolas")
        text = self.subtitle_text.strip()
        if len(text) > 115:
            text = text[:114].rstrip() + "…"
        self._text(205, 904, text or " ", size=12, color="#e2f1ff", anchor="w")
        if self.user_caption and self.subtitle_speaker == "MADINA":
            previous = self.user_caption
            if len(previous) > 100:
                previous = previous[:99].rstrip() + "…"
            self._text(62, 925, "OXIRGI BUYRUQ", size=8, color="#5e82aa",
                       anchor="w", family="Consolas")
            self._text(205, 925, previous, size=9, color="#7f9dbc", anchor="w")

    def _draw_timer(self) -> None:
        if self.timer_end is None:
            return
        remaining = max(0, int(self.timer_end - time.monotonic() + 0.999))
        minutes, seconds = divmod(remaining, 60)
        self._text(1690, 765, "VOICE TIMER", size=10, color="#79a4d2",
                   bold=True, family="Consolas")
        self._text(1690, 805, f"{minutes:02d}:{seconds:02d}", size=26,
                   color=self.GOLD, bold=True, family="Consolas")
        if remaining == 0 and not self.timer_done:
            self.timer_done = True
            self.handle_event("timer_finished", "")

    def run(self, assistant_runner) -> None:
        threading.Thread(target=assistant_runner, daemon=True, name="madina-voice").start()
        self.root.after(33, self._poll_events)
        try:
            self.root.mainloop()
        except KeyboardInterrupt:
            self._close()
