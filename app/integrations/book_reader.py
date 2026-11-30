"""Find and read legally available public-domain books from Project Gutenberg."""
from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
from dataclasses import dataclass
from html import unescape
from urllib.parse import urlparse


API_URL = "https://gutendex.com/books/"
MAX_BOOK_BYTES = 12 * 1024 * 1024
USER_AGENT = "MADINA-AI-book-reader/1.0 (personal reading assistant)"


class BookReaderError(RuntimeError):
    """A safe, user-facing book lookup or reading error."""


@dataclass(frozen=True)
class Book:
    title: str
    authors: str
    language: str
    url: str
    text: str


def _request(url: str, limit: int) -> bytes:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json, text/plain;q=0.9"},
    )
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            data = response.read(limit + 1)
    except Exception as exc:
        raise BookReaderError("Kitob manbasiga ulanib bo'lmadi. Internet aloqasini tekshiring.") from exc
    if len(data) > limit:
        raise BookReaderError("Kitob fayli juda katta; xavfsizlik uchun yuklab olish to'xtatildi.")
    return data


def _plain_text_url(formats: dict) -> str | None:
    candidates = []
    for mime, url in formats.items():
        mime_lower = mime.lower()
        if "text/plain" not in mime_lower or not isinstance(url, str):
            continue
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower()
        if parsed.scheme == "https" and (host == "gutenberg.org" or host.endswith(".gutenberg.org")):
            score = 0 if "charset=utf-8" in mime_lower else 1
            candidates.append((score, url))
    return sorted(candidates)[0][1] if candidates else None


def _clean_gutenberg_text(raw: str) -> str:
    text = raw.replace("\r\n", "\n").replace("\r", "\n").lstrip("\ufeff")
    start = re.search(r"\*{3}\s*START OF (?:THE|THIS) PROJECT GUTENBERG EBOOK[^\n]*\*{3}", text, re.I)
    if start:
        text = text[start.end():]
    end = re.search(r"\*{3}\s*END OF (?:THE|THIS) PROJECT GUTENBERG EBOOK[^\n]*\*{3}", text, re.I)
    if end:
        text = text[:end.start()]
    text = unescape(text)
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _search_wikisource(title: str) -> Book | None:
    """Search the Uzbek Wikisource, whose hosted texts are public-domain or freely licensed."""
    base = "https://uz.wikisource.org/w/api.php?"
    params = urllib.parse.urlencode({
        "action": "query",
        "list": "search",
        "srsearch": title,
        "srlimit": 8,
        "format": "json",
        "formatversion": 2,
    })
    try:
        search_data = json.loads(_request(base + params, 1024 * 1024).decode("utf-8"))
        matches = search_data.get("query", {}).get("search", [])
        if not matches:
            return None
        normalized = re.sub(r"[\W_]+", " ", title.casefold()).strip()
        matches.sort(
            key=lambda item: (
                re.sub(r"[\W_]+", " ", str(item.get("title", "")).casefold()).strip()
                != normalized
            )
        )
        for match in matches:
            page_id = match.get("pageid")
            if not page_id:
                continue
            extract_params = urllib.parse.urlencode({
                "action": "query",
                "prop": "extracts",
                "explaintext": 1,
                "exsectionformat": "plain",
                "pageids": page_id,
                "format": "json",
                "formatversion": 2,
            })
            data = json.loads(_request(base + extract_params, MAX_BOOK_BYTES).decode("utf-8"))
            pages = data.get("query", {}).get("pages", [])
            if not pages:
                continue
            page = pages[0]
            text = re.sub(r"\n{3,}", "\n\n", str(page.get("extract", ""))).strip()
            if len(text) < 500:
                continue
            page_title = str(page.get("title") or match.get("title") or title)
            page_url = "https://uz.wikisource.org/wiki/" + urllib.parse.quote(page_title.replace(" ", "_"))
            return Book(
                title=page_title,
                authors="Wikisource sahifasida ko'rsatilgan",
                language="uz",
                url=page_url,
                text=text,
            )
    except Exception:
        return None
    return None


def search_book(title: str) -> Book:
    query = title.strip()
    if len(query) < 2:
        raise BookReaderError("Kitob nomini to'liqroq ayting.")
    url = API_URL + "?" + urllib.parse.urlencode({"search": query})
    try:
        payload = json.loads(_request(url, 2 * 1024 * 1024).decode("utf-8"))
    except (BookReaderError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        wikisource_book = _search_wikisource(query)
        if wikisource_book:
            return wikisource_book
        if isinstance(exc, BookReaderError):
            raise
        raise BookReaderError("Kitob katalogidan tushunarli javob olinmadi.") from exc

    results = payload.get("results", [])
    if not results:
        wikisource_book = _search_wikisource(query)
        if wikisource_book:
            return wikisource_book
        raise BookReaderError(
            "Ochiq Project Gutenberg va o'zbek Wikisource kutubxonalarida bu nomdagi "
            "o'qiladigan matn topilmadi. Muallifini yoki nomini boshqacha aytib ko'ring."
        )

    normalized = re.sub(r"[\W_]+", " ", query.lower()).strip()
    ranked = []
    for item in results:
        item_title = str(item.get("title", "")).strip()
        candidate = re.sub(r"[\W_]+", " ", item_title.lower()).strip()
        exact = candidate == normalized
        starts = candidate.startswith(normalized) or normalized in candidate
        ranked.append((2 if exact else 1 if starts else 0, item))
    ranked.sort(key=lambda pair: pair[0], reverse=True)

    chosen = None
    for _, item in ranked[:10]:
        languages = item.get("languages") or []
        text_url = _plain_text_url(item.get("formats") or {})
        if text_url:
            chosen = (item, text_url)
            break
    if chosen is None:
        wikisource_book = _search_wikisource(query)
        if wikisource_book:
            return wikisource_book
        raise BookReaderError(
            "Katalogda kitob yozuvi bor, lekin qonuniy ochiq to'liq matn topilmadi. "
            "Mualliflik huquqi bilan himoyalangan kitobni noqonuniy manbadan olmayman. "
            "O'zingdagi PDF yoki EPUB faylini berishing mumkin."
        )

    item, text_url = chosen
    raw = _request(text_url, MAX_BOOK_BYTES)
    try:
        decoded = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        decoded = raw.decode("latin-1")
    text = _clean_gutenberg_text(decoded)
    if len(text) < 500:
        raise BookReaderError("Yuklangan manbada o'qish uchun yetarli matn topilmadi.")

    authors = ", ".join(
        str(author.get("name", "")).strip()
        for author in item.get("authors", [])
        if author.get("name")
    ) or "Muallif ko'rsatilmagan"
    languages = ", ".join(item.get("languages") or []) or "noma'lum"
    return Book(
        title=str(item.get("title") or query),
        authors=authors,
        language=languages,
        url=text_url,
        text=text,
    )


def make_reading_chunks(text: str, max_chars: int = 650) -> list[str]:
    """Split at paragraph/sentence boundaries so voice playback stays interruptible."""
    paragraphs = [part.strip() for part in re.split(r"\n\s*\n", text) if part.strip()]
    chunks: list[str] = []
    current = ""
    for paragraph in paragraphs:
        sentences = re.split(r"(?<=[.!?])\s+", paragraph)
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
            if len(sentence) > max_chars:
                if current:
                    chunks.append(current)
                    current = ""
                for offset in range(0, len(sentence), max_chars):
                    chunks.append(sentence[offset:offset + max_chars])
                continue
            candidate = (current + " " + sentence).strip()
            if len(candidate) > max_chars and current:
                chunks.append(current)
                current = sentence
            else:
                current = candidate
    if current:
        chunks.append(current)
    return chunks
