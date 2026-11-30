"""Offline voice dictation into a locally saved Word document."""
from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

from docx import Document


class WordWriter:
    """Creates a new DOCX and saves every recognized phrase locally."""

    def __init__(self, output_dir: str | Path | None = None) -> None:
        if output_dir is None:
            output_dir = Path.home() / "Documents" / "MadinaAI_Hujjatlar"
        self.output_dir = Path(output_dir)
        self.document = None
        self.path: Path | None = None

    def create_document(self, open_in_word: bool = True) -> Path:
        self.output_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = self.output_dir / f"Madina_{stamp}.docx"
        suffix = 1
        while path.exists():
            path = self.output_dir / f"Madina_{stamp}_{suffix}.docx"
            suffix += 1

        self.document = Document()
        self.document.add_heading("MADINA AI — Ovozli hujjat", level=1)
        self.path = path
        self.save()

        if open_in_word and os.name == "nt":
            try:
                os.startfile(str(path))  # type: ignore[attr-defined]
            except OSError:
                # The document is still safely created and saved.
                pass
        return path

    def append_text(self, text: str) -> Path:
        if self.document is None or self.path is None:
            self.create_document(open_in_word=False)
        cleaned = " ".join(text.split())
        if cleaned:
            self.document.add_paragraph(cleaned)
            self.save()
        return self.path

    def save(self) -> Path:
        if self.document is None or self.path is None:
            raise RuntimeError("Avval yangi Word hujjati yarating.")
        self.document.save(self.path)
        return self.path
