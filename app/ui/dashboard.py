"""Animated, voice-only MADINA AI desktop dashboard (Tkinter, stdlib only)."""
from __future__ import annotations

import calendar
import math
import queue
import threading
import tkinter as tk
from datetime import datetime


class MadinaDashboard:
    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title("MADINA AI")
        self.root.geometry("1000x680")
        self.root.minsize(820, 560)
        self.root.configure(bg="#080d1b")
        self.events: queue.Queue[tuple[str, str]] = queue.Queue()
        self.phase = 0.0
        self.panel: str | None = None
        self.status = tk.StringVar(value="MADINA TAYYORLANMOQDA")
        self._build()

    def _build(self) -> None:
        self.canvas = tk.Canvas(self.root, bg="#080d1b", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda _event: self._draw_static())
        self._draw_static()
        self.status_label = tk.Label(
            self.root, textvariable=self.status, bg="#080d1b", fg="#8ea6c9",
            font=("Segoe UI", 10), pady=12
        )
        self.status_label.place(relx=0.5, rely=0.94, anchor="center")

    def _draw_static(self) -> None:
        self.canvas.delete("static")
        w = max(self.canvas.winfo_width(), 820)
        h = max(self.canvas.winfo_height(), 500)
        self.canvas.create_text(w / 2, 58, text="M A D I N A   A I",
                                fill="#dce8ff", font=("Segoe UI", 22, "bold"), tags="static")
        self.canvas.create_text(w / 2, 94, text="OVOZLI SHAXSIY YORDAMCHI",
                                fill="#7188ad", font=("Segoe UI", 9), tags="static")
        self.canvas.create_text(w / 2, h - 42,
                                text="«MADINA» deb chaqiring  •  Ovoz orqali boshqaruv",
                                fill="#526887", font=("Segoe UI", 10), tags="static")

    def handle_event(self, event: str, detail: str = "") -> None:
        self.events.put((event, detail))

    def _show_clock(self) -> None:
        self.panel = "clock"
        self.status.set("SOAT KO'RSATILMOQDA")

    def _show_calendar(self) -> None:
        self.panel = "calendar"
        self.status.set("KALENDAR KO'RSATILMOQDA")

    def _poll_events(self) -> None:
        while True:
            try:
                event, detail = self.events.get_nowait()
            except queue.Empty:
                break
            if event == "clock":
                self._show_clock()
            elif event == "calendar":
                self._show_calendar()
            elif event == "hide":
                self.panel = None
                self.status.set("MADINA SIZNI TINGLAMOQDA")
            elif event == "status":
                self.status.set(detail.upper())
        self._animate()
        self.root.after(40, self._poll_events)

    def _animate(self) -> None:
        self.phase += 0.045
        self.canvas.delete("dynamic")
        w = max(self.canvas.winfo_width(), 820)
        h = max(self.canvas.winfo_height(), 500)
        cx, cy = w / 2, h * 0.47
        pulse = 1 + 0.045 * math.sin(self.phase * 2.0)
        for i in range(5):
            radius = (75 + i * 17) * pulse
            self.canvas.create_oval(cx-radius, cy-radius, cx+radius, cy+radius,
                                    outline="#173c70" if i % 2 else "#244e88",
                                    width=2, tags="dynamic")
        r = 66 * pulse
        self.canvas.create_oval(cx-r, cy-r, cx+r, cy+r,
                                fill="#142e58", outline="#73baff", width=3, tags="dynamic")
        self.canvas.create_oval(cx-r*0.72, cy-r*0.72, cx+r*0.72, cy+r*0.72,
                                fill="#1c4b7c", outline="#a5d7ff", width=1, tags="dynamic")
        self.canvas.create_text(cx, cy, text="M", fill="#eaf6ff",
                                font=("Segoe UI", 34, "bold"), tags="dynamic")
        self.canvas.create_text(cx, cy+112, text="MADINA", fill="#c7dcff",
                                font=("Segoe UI", 12, "bold"), tags="dynamic")
        if self.panel == "clock":
            self._draw_clock(w, h)
        elif self.panel == "calendar":
            self._draw_calendar(w, h)

    def _draw_clock(self, w: int, h: int) -> None:
        now = datetime.now()
        x, y = w - 230, 165
        self.canvas.create_rectangle(x-145, y-55, x+145, y+105,
                                     fill="#101d35", outline="#3f80c9", width=2, tags="dynamic")
        self.canvas.create_text(x, y, text=now.strftime("%H:%M:%S"),
                                fill="#d9efff", font=("Segoe UI", 31, "bold"), tags="dynamic")
        self.canvas.create_text(x, y+53, text=now.strftime("%d.%m.%Y"),
                                fill="#8fb8e8", font=("Segoe UI", 12), tags="dynamic")

    def _draw_calendar(self, w: int, h: int) -> None:
        now = datetime.now()
        x, y = w - 245, 245
        self.canvas.create_rectangle(x-165, y-155, x+165, y+155,
                                     fill="#101d35", outline="#3f80c9", width=2, tags="dynamic")
        self.canvas.create_text(x, y-125, text=f"{now.year}  •  {now.strftime('%B')}",
                                fill="#d9efff", font=("Segoe UI", 17, "bold"), tags="dynamic")
        weeks = calendar.monthcalendar(now.year, now.month)
        labels = ["Du", "Se", "Ch", "Pa", "Ju", "Sh", "Ya"]
        for col, label in enumerate(labels):
            self.canvas.create_text(x-126+col*42, y-88, text=label,
                                    fill="#83b7ef", font=("Segoe UI", 9, "bold"), tags="dynamic")
        for row, week in enumerate(weeks):
            for col, day in enumerate(week):
                if day:
                    color = "#ffffff" if day == now.day else "#9fb3d1"
                    self.canvas.create_text(x-126+col*42, y-55+row*35, text=str(day),
                                            fill=color, font=("Segoe UI", 11, "bold" if day == now.day else "normal"),
                                            tags="dynamic")

    def run(self, assistant_runner) -> None:
        threading.Thread(target=assistant_runner, daemon=True, name="madina-voice").start()
        self.root.after(40, self._poll_events)
        self.root.mainloop()
