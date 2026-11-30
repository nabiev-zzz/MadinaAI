"""JARVIS-inspired animated voice-only HUD for MADINA AI."""
from __future__ import annotations

import calendar
import math
import queue
import threading
import time
import tkinter as tk
from datetime import datetime


class MadinaDashboard:
    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title("MADINA AI | Personal Intelligence")
        self.root.geometry("1180x760")
        self.root.minsize(900, 620)
        self.root.configure(bg="#050914")
        self.events: queue.Queue[tuple[str, str]] = queue.Queue()
        self.phase = 0.0
        self.state = "boot"
        self.panel = "home"
        self.timer_end: float | None = None
        self.timer_done = False
        self.on_timer_finished = None
        self._closing = False
        self.root.protocol("WM_DELETE_WINDOW", self._close)
        self._build()

    def _build(self) -> None:
        self.canvas = tk.Canvas(self.root, bg="#050914", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda _event: self._draw_static())
        self._draw_static()

    def _draw_static(self) -> None:
        self.canvas.delete("static")
        w, h = max(self.canvas.winfo_width(), 900), max(self.canvas.winfo_height(), 620)
        self.canvas.create_rectangle(22, 20, w-22, 82, outline="#19345b", width=1, tags="static")
        self.canvas.create_text(52, 50, text="MADINA", fill="#e1efff",
                                font=("Segoe UI", 20, "bold"), anchor="w", tags="static")
        self.canvas.create_text(168, 52, text="PERSONAL INTELLIGENCE SYSTEM",
                                fill="#6786ad", font=("Segoe UI", 9), anchor="w", tags="static")
        self.canvas.create_text(w-48, 51, text="VOICE INTERFACE  /  UZ",
                                fill="#6b91bd", font=("Consolas", 9), anchor="e", tags="static")
        self.canvas.create_text(48, h-34, text="MADINA AI  •  LOCAL VOICE CORE",
                                fill="#395477", font=("Consolas", 9), anchor="w", tags="static")
        self.canvas.create_text(w-48, h-34, text="MICROPHONE ACTIVE WHEN LISTENING",
                                fill="#395477", font=("Consolas", 9), anchor="e", tags="static")

    def handle_event(self, event: str, detail: str = "") -> None:
        self.events.put((event, detail))

    def _close(self) -> None:
        """Close the HUD without leaving scheduled Tk callbacks behind."""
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
            self._poll_events_inner()
        except tk.TclError:
            # The window may have been closed while a callback was pending.
            self._closing = True

    def _poll_events_inner(self) -> None:
        while True:
            try:
                event, detail = self.events.get_nowait()
            except queue.Empty:
                break
            if event == "state":
                self.state = detail
            elif event == "panel":
                self.panel = "home" if detail == "hide" else detail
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
                        target=self.on_timer_finished,
                        daemon=True,
                        name="madina-timer-announcement",
                    ).start()
        self._animate()
        if not self._closing:
            try:
                self.root.after(50, self._poll_events)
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

    def _animate(self) -> None:
        self.phase += 0.055
        self.canvas.delete("dynamic")
        w, h = max(self.canvas.winfo_width(), 900), max(self.canvas.winfo_height(), 620)
        cx, cy = w * 0.43, h * 0.49
        colors = {
            "listening": ("#37d9ff", "#145b83"),
            "awake": ("#c49aff", "#56318a"),
            "thinking": ("#ffcb78", "#795326"),
            "speaking": ("#7fffd4", "#236e68"),
            "error": ("#ff718c", "#7c304b"),
        }
        bright, dim = colors.get(self.state, ("#68baff", "#204c7c"))
        pulse = 1 + 0.06 * math.sin(self.phase * (2.4 if self.state == "listening" else 1.4))
        for i in range(7):
            radius = (68 + i * 19) * pulse
            self.canvas.create_oval(cx-radius, cy-radius, cx+radius, cy+radius,
                                    outline=dim if i % 2 else bright, width=1, tags="dynamic")
        r = 63 * pulse
        self.canvas.create_oval(cx-r, cy-r, cx+r, cy+r, fill="#102a49",
                                outline=bright, width=3, tags="dynamic")
        self.canvas.create_oval(cx-r*.72, cy-r*.72, cx+r*.72, cy+r*.72,
                                fill="#173d62", outline="#c4eaff", width=1, tags="dynamic")
        self.canvas.create_text(cx, cy-2, text="M", fill="#effaff",
                                font=("Segoe UI", 36, "bold"), tags="dynamic")
        self.canvas.create_text(cx, cy+112, text="MADINA AI CORE",
                                fill="#c2d8f4", font=("Consolas", 11, "bold"), tags="dynamic")
        self._draw_wave(cx, cy+165, bright)
        self._draw_hud(w, h)
        self._draw_right_panel(w, h)
        self._draw_timer(w, h)

    def _draw_wave(self, cx: float, y: float, color: str) -> None:
        for i in range(31):
            x = cx - 105 + i * 7
            height = 3 + abs(math.sin(self.phase * 2 + i * .55)) * (15 if self.state in {"listening", "speaking"} else 6)
            self.canvas.create_line(x, y-height, x, y+height, fill=color, width=2, tags="dynamic")

    def _draw_hud(self, w: int, h: int) -> None:
        now = datetime.now()
        x, y = 48, 118
        self._card(x, y, 250, 112, "SYSTEM TIME")
        self.canvas.create_text(x+18, y+55, text=now.strftime("%H:%M:%S"),
                                fill="#e2f4ff", font=("Consolas", 25, "bold"),
                                anchor="w", tags="dynamic")
        self.canvas.create_text(x+18, y+84, text=now.strftime("%d.%m.%Y"),
                                fill="#80a7d2", font=("Segoe UI", 10), anchor="w", tags="dynamic")
        self._card(x, y+130, 250, 112, "VOICE STATUS")
        self.canvas.create_oval(x+18, y+184, x+29, y+195, fill="#65e7c0" if self.state == "listening" else "#6c83a5", outline="", tags="dynamic")
        self.canvas.create_text(x+42, y+190, text=self._state_text(),
                                fill="#c2d8ef", font=("Segoe UI", 9, "bold"), anchor="w", tags="dynamic")
        self._card(x, y+260, 250, 112, "INTERFACE")
        self.canvas.create_text(x+18, y+317, text="VOICE ONLY  /  NO CHAT INPUT",
                                fill="#88a8ca", font=("Consolas", 9), anchor="w", tags="dynamic")

    def _card(self, x: int, y: int, width: int, height: int, title: str) -> None:
        self.canvas.create_rectangle(x, y, x+width, y+height, fill="#0a1426",
                                     outline="#1d3a60", width=1, tags="dynamic")
        self.canvas.create_text(x+16, y+18, text=title, fill="#648bb8",
                                font=("Consolas", 9, "bold"), anchor="w", tags="dynamic")

    def _draw_right_panel(self, w: int, h: int) -> None:
        x, y = w-285, 118
        if self.panel == "clock":
            self._card(x, y, 235, 190, "LIVE CLOCK")
            now = datetime.now()
            self.canvas.create_text(x+117, y+85, text=now.strftime("%H:%M:%S"),
                                    fill="#e2f4ff", font=("Consolas", 27, "bold"), tags="dynamic")
            self.canvas.create_text(x+117, y+130, text=now.strftime("%d / %m / %Y"),
                                    fill="#86b4e2", font=("Consolas", 11), tags="dynamic")
        elif self.panel == "date":
            self._card(x, y, 235, 190, "TODAY")
            now = datetime.now()
            self.canvas.create_text(x+117, y+78, text=now.strftime("%d"),
                                    fill="#e2f4ff", font=("Segoe UI", 42, "bold"), tags="dynamic")
            self.canvas.create_text(x+117, y+125, text=f"{months_uz[now.month - 1]} {now.year}",
                                    fill="#86b4e2", font=("Segoe UI", 12), tags="dynamic")
        elif self.panel == "calendar":
            self._card(x, y, 235, 285, "MONTH CALENDAR")
            now = datetime.now()
            self.canvas.create_text(x+117, y+48, text=now.strftime("%B %Y"),
                                    fill="#d9efff", font=("Segoe UI", 14, "bold"), tags="dynamic")
            weeks = calendar.monthcalendar(now.year, now.month)
            labels = ["Du", "Se", "Ch", "Pa", "Ju", "Sh", "Ya"]
            for col, label in enumerate(labels):
                self.canvas.create_text(x+24+col*31, y+82, text=label, fill="#77a9dc",
                                        font=("Segoe UI", 8, "bold"), tags="dynamic")
            for row, week in enumerate(weeks):
                for col, day in enumerate(week):
                    if day:
                        self.canvas.create_text(x+24+col*31, y+112+row*28, text=str(day),
                                                fill="#ffffff" if day == now.day else "#9bb1cb",
                                                font=("Segoe UI", 9, "bold" if day == now.day else "normal"),
                                                tags="dynamic")
        else:
            self._card(x, y, 235, 190, "MADINA STATUS")
            self.canvas.create_text(x+18, y+65, text="READY FOR VOICE",
                                    fill="#b8d6f4", font=("Consolas", 10), anchor="w", tags="dynamic")
            self.canvas.create_text(x+18, y+100, text="Offline speech core",
                                    fill="#7395bb", font=("Segoe UI", 9), anchor="w", tags="dynamic")
            self.canvas.create_text(x+18, y+125, text="Local visual interface",
                                    fill="#7395bb", font=("Segoe UI", 9), anchor="w", tags="dynamic")

    def _draw_timer(self, w: int, h: int) -> None:
        if self.timer_end is None:
            return
        remaining = max(0, int(self.timer_end - time.monotonic() + 0.999))
        x, y = w-285, 430
        self._card(x, y, 235, 118, "VOICE TIMER")
        minutes, seconds = divmod(remaining, 60)
        self.canvas.create_text(x+117, y+72, text=f"{minutes:02d}:{seconds:02d}",
                                fill="#e4f5ff", font=("Consolas", 29, "bold"), tags="dynamic")
        if remaining == 0 and not self.timer_done:
            self.timer_done = True
            self.handle_event("timer_finished", "")

    def run(self, assistant_runner) -> None:
        threading.Thread(target=assistant_runner, daemon=True, name="madina-voice").start()
        self.root.after(50, self._poll_events)
        try:
            self.root.mainloop()
        except KeyboardInterrupt:
            # Ctrl+C in the terminal is an intentional stop, not a Tk failure.
            self._close()
