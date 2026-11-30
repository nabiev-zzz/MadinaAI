"""Safe local Windows actions for MADINA AI."""
from __future__ import annotations

import ast
import ctypes
import os
import platform
import re
import webbrowser
from pathlib import Path


APP_ALIASES = {
    "bloknot": "notepad.exe", "notepad": "notepad.exe",
    "kalkulyator": "calc.exe", "calculator": "calc.exe",
    "fayl menejeri": "explorer.exe", "explorer": "explorer.exe",
    "sozlamalar": "ms-settings:", "settings": "ms-settings:",
    "task manager": "taskmgr.exe", "vazifalar menejeri": "taskmgr.exe",
    "paint": "mspaint.exe", "rasm chizish": "mspaint.exe",
}
FOLDER_ALIASES = {
    "ish stoli": Path.home() / "Desktop",
    "desktop": Path.home() / "Desktop",
    "yuklamalar": Path.home() / "Downloads",
    "downloads": Path.home() / "Downloads",
    "hujjatlar": Path.home() / "Documents",
    "documents": Path.home() / "Documents",
    "rasmlar": Path.home() / "Pictures",
    "pictures": Path.home() / "Pictures",
}


def _safe_calculate(expression: str) -> float:
    tree = ast.parse(expression, mode="eval")
    allowed = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Constant,
               ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv,
               ast.Mod, ast.USub, ast.UAdd, ast.Load)
    if any(not isinstance(node, allowed) for node in ast.walk(tree)):
        raise ValueError("Faqat oddiy arifmetik amallar mumkin.")
    if any(isinstance(n, ast.Constant) and (not isinstance(n.value, (int, float)) or abs(n.value) > 10**12) for n in ast.walk(tree)):
        raise ValueError("Hisoblash qiymati ruxsat etilmagan.")
    result = eval(compile(tree, "<madina-calculator>", "eval"), {"__builtins__": {}}, {})
    if not isinstance(result, (int, float)) or abs(result) > 10**15:
        raise ValueError("Natija chegaradan tashqarida.")
    return result


def perform_local_action(action: str, argument: str = "") -> str:
    """Execute only allow-listed, non-destructive desktop actions."""
    if action == "open_app":
        key = argument.strip().lower()
        target = APP_ALIASES.get(key)
        if not target:
            return f"{key} dasturi ruxsat etilgan ro'yxatda yo'q."
        if target.startswith("ms-settings:"):
            os.startfile(target)  # Windows URI handler
        else:
            os.startfile(target)
        return f"{key} dasturini ochdim."
    if action == "open_folder":
        key = argument.strip().lower()
        folder = FOLDER_ALIASES.get(key)
        if not folder or not folder.exists():
            return "Bu papka topilmadi."
        os.startfile(str(folder))
        return f"{key} papkasini ochdim."
    if action == "web_search":
        query = argument.strip()
        if not query:
            return "Nimani qidirishimni ayting."
        webbrowser.open("https://www.google.com/search?q=" + __import__("urllib.parse").parse.quote(query))
        return f"Internetdan {query} bo'yicha qidirishni boshladim."
    if action == "open_website":
        site = argument.strip().lower()
        if site == "telegram":
            from app.integrations.telegram_desktop import open_telegram
            return open_telegram()
        sites = {"youtube": "https://youtube.com", "google": "https://google.com",
                 "github": "https://github.com", "railway": "https://railway.app"}
        if site not in sites:
            return "Bu sayt ruxsat etilgan ro'yxatda yo'q."
        webbrowser.open(sites[site])
        return f"{site} saytini ochdim."
    if action == "calculate":
        expression = re.sub(r"[^0-9+*/().% -]", "", argument)
        if not expression.strip():
            return "Hisoblash ifodasini tushunmadim."
        try:
            return f"Natija: {_safe_calculate(expression)}"
        except Exception:
            return "Bu ifodani xavfsiz hisoblay olmadim."
    if action == "system_info":
        return f"Kompyuter: {platform.node()}. Tizim: {platform.system()} {platform.release()}. Protsessor arxitekturasi: {platform.machine()}."
    if action == "battery":
        if platform.system() != "Windows":
            return "Batareya ma'lumoti faqat Windows uchun sozlangan."
        class SYSTEM_POWER_STATUS(ctypes.Structure):
            _fields_ = [("ACLineStatus", ctypes.c_byte), ("BatteryFlag", ctypes.c_byte),
                        ("BatteryLifePercent", ctypes.c_byte), ("Reserved1", ctypes.c_byte),
                        ("BatteryLifeTime", ctypes.c_ulong), ("BatteryFullLifeTime", ctypes.c_ulong)]
        status = SYSTEM_POWER_STATUS()
        if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(status)):
            return "Batareya holatini o'qiy olmadim."
        pct = status.BatteryLifePercent
        return "Noutbuk elektr tarmog'iga ulangan." if status.ACLineStatus == 1 else f"Batareya quvvati {pct} foiz."
    return "Bu amal hali mavjud emas."
