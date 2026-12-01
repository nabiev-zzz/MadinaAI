
"""Secure Telethon user-account integration for MADINA AI.

This module is intentionally separate from telegram_desktop.py.
All public methods are async. Never log API credentials, login codes,
2FA passwords, phone numbers, or message contents.
"""
from __future__ import annotations

import asyncio
import os
import threading
from concurrent.futures import TimeoutError as FutureTimeoutError
from pathlib import Path
from typing import Any, Awaitable, Callable

from app.core.settings import PROJECT_ROOT


class TelegramTelethonError(RuntimeError):
    """Safe, user-facing Telegram integration error."""


class TelegramTelethonClient:
    def __init__(
        self,
        session_path: str | Path | None = None,
        client_factory: Callable[..., Any] | None = None,
    ) -> None:
        self.api_id = self._read_api_id()
        self.api_hash = os.getenv("TELEGRAM_API_HASH", "").strip()

        if not self.api_hash:
            raise TelegramTelethonError(
                "TELEGRAM_API_HASH .env faylida topilmadi."
            )

        self.session_path = Path(
            session_path
            if session_path is not None
            else PROJECT_ROOT / "data" / "telegram_user"
        )
        self.session_path.parent.mkdir(parents=True, exist_ok=True)

        if client_factory is None:
            try:
                from telethon import TelegramClient
            except ImportError as exc:
                raise TelegramTelethonError(
                    "Telethon o'rnatilmagan. requirements.txt paketlarini o'rnating."
                ) from exc
            client_factory = TelegramClient

        self._client = client_factory(
            str(self.session_path),
            self.api_id,
            self.api_hash,
        )
        self._phone_code_hash: str | None = None
        self._pending_phone: str | None = None
        self._new_message_handler: Any | None = None

    @staticmethod
    def _read_api_id() -> int:
        raw_value = os.getenv("TELEGRAM_API_ID", "").strip()
        try:
            api_id = int(raw_value)
        except (TypeError, ValueError) as exc:
            raise TelegramTelethonError(
                "TELEGRAM_API_ID .env faylida yo'q yoki noto'g'ri."
            ) from exc

        if api_id <= 0:
            raise TelegramTelethonError("TELEGRAM_API_ID musbat son bo'lishi kerak.")
        return api_id

    async def connect(self) -> bool:
        """Connect to Telegram. Returns whether the account is authorized."""
        try:
            if not self._client.is_connected():
                await self._client.connect()
            return bool(await self._client.is_user_authorized())
        except Exception as exc:
            raise TelegramTelethonError(
                f"Telegram serveriga ulanib bo'lmadi: {type(exc).__name__}"
            ) from exc

    async def request_login_code(self, phone: str) -> str:
        """Request a Telegram login code; does not print or store the code."""
        normalized_phone = phone.strip()
        if not normalized_phone:
            raise TelegramTelethonError("Telefon raqami kiritilmadi.")

        await self.connect()
        try:
            sent = await self._client.send_code_request(normalized_phone)
        except Exception as exc:
            raise TelegramTelethonError(
                f"Login kodini so'rab bo'lmadi: {type(exc).__name__}"
            ) from exc

        self._pending_phone = normalized_phone
        self._phone_code_hash = getattr(sent, "phone_code_hash", None)
        if not self._phone_code_hash:
            raise TelegramTelethonError("Telegram login kodi uchun javob qaytarmadi.")
        return "Tasdiqlash kodi Telegram ilovangizga yuborildi."

    async def complete_login(self, code: str) -> str:
        """Complete login with the code received privately by the user."""
        if not self._pending_phone or not self._phone_code_hash:
            raise TelegramTelethonError(
                "Avval telefon raqami bilan login kodini so'rang."
            )

        clean_code = code.strip().replace(" ", "")
        if not clean_code:
            raise TelegramTelethonError("Tasdiqlash kodi kiritilmadi.")

        try:
            await self._client.sign_in(
                phone=self._pending_phone,
                code=clean_code,
                phone_code_hash=self._phone_code_hash,
            )
        except Exception as exc:
            # Telethon raises this when the account has two-step verification.
            try:
                from telethon.errors import SessionPasswordNeededError
            except ImportError:
                SessionPasswordNeededError = ()  # type: ignore[assignment]

            if SessionPasswordNeededError and isinstance(
                exc, SessionPasswordNeededError
            ):
                return "TWO_FACTOR_REQUIRED"

            # Do not expose exception text: it may contain private information.
            raise TelegramTelethonError(
                f"Telegram login amalga oshmadi: {type(exc).__name__}"
            ) from exc

        self._clear_login_challenge()
        return "Telegram akkauntiga muvaffaqiyatli ulandingiz."

    async def complete_two_factor_login(self, password: str) -> str:
        """Complete Telegram 2FA without saving or logging the password."""
        clean_password = password.strip()
        if not clean_password:
            raise TelegramTelethonError("Ikki bosqichli parol kiritilmadi.")

        try:
            await self._client.sign_in(password=clean_password)
        except Exception as exc:
            raise TelegramTelethonError(
                f"Ikki bosqichli tasdiqlash bajarilmadi: {type(exc).__name__}"
            ) from exc

        self._clear_login_challenge()
        return "Telegram akkauntiga muvaffaqiyatli ulandingiz."

    def _clear_login_challenge(self) -> None:
        self._pending_phone = None
        self._phone_code_hash = None

    async def _require_authorized(self) -> None:
        authorized = await self.connect()
        if not authorized:
            raise TelegramTelethonError(
                "Telegram akkauntiga hali login qilinmagan."
            )

    async def get_dialogs(self, limit: int = 30) -> list[dict[str, Any]]:
        """Return recent chats without exposing full message contents."""
        await self._require_authorized()
        safe_limit = max(1, min(int(limit), 100))
        try:
            dialogs = await self._client.get_dialogs(limit=safe_limit)
        except Exception as exc:
            raise TelegramTelethonError(
                f"Chatlar ro'yxatini olishda xato: {type(exc).__name__}"
            ) from exc

        return [
            {
                "id": dialog.id,
                "name": dialog.name or "Nomsiz chat",
                "unread_count": int(dialog.unread_count or 0),
                "is_user": bool(getattr(dialog, "is_user", False)),
                "is_group": bool(getattr(dialog, "is_group", False)),
                "is_channel": bool(getattr(dialog, "is_channel", False)),
            }
            for dialog in dialogs
        ]

    async def get_contacts(self, limit: int = 100) -> list[dict[str, Any]]:
        """Return a limited contact list."""
        await self._require_authorized()
        safe_limit = max(1, min(int(limit), 200))
        try:
            contacts = await self._client.get_contacts()
        except Exception as exc:
            raise TelegramTelethonError(
                f"Kontaktlarni olishda xato: {type(exc).__name__}"
            ) from exc

        result = []
        for contact in contacts[:safe_limit]:
            first = getattr(contact, "first_name", "") or ""
            last = getattr(contact, "last_name", "") or ""
            result.append(
                {
                    "id": contact.id,
                    "name": f"{first} {last}".strip() or "Nomsiz kontakt",
                    "username": getattr(contact, "username", None),
                }
            )
        return result

    async def get_history(
        self,
        entity: str | int,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        """Read recent messages from one explicitly selected chat."""
        await self._require_authorized()
        safe_limit = max(1, min(int(limit), 100))
        try:
            messages = []
            async for message in self._client.iter_messages(
                entity, limit=safe_limit
            ):
                messages.append(self._serialize_message(message))
            return messages
        except Exception as exc:
            raise TelegramTelethonError(
                f"Xabarlar tarixini olishda xato: {type(exc).__name__}"
            ) from exc

    async def search_messages(
        self,
        entity: str | int,
        query: str,
        limit: int = 30,
    ) -> list[dict[str, Any]]:
        """Search messages only inside the selected chat."""
        await self._require_authorized()
        clean_query = query.strip()
        if not clean_query:
            raise TelegramTelethonError("Qidiruv matni bo'sh.")

        safe_limit = max(1, min(int(limit), 100))
        try:
            messages = []
            async for message in self._client.iter_messages(
                entity,
                search=clean_query,
                limit=safe_limit,
            ):
                messages.append(self._serialize_message(message))
            return messages
        except Exception as exc:
            raise TelegramTelethonError(
                f"Xabarlarni qidirishda xato: {type(exc).__name__}"
            ) from exc

    @staticmethod
    def _serialize_message(message: Any) -> dict[str, Any]:
        return {
            "id": getattr(message, "id", None),
            "date": str(getattr(message, "date", "") or ""),
            "sender_id": getattr(message, "sender_id", None),
            "chat_id": getattr(message, "chat_id", None),
            "text": getattr(message, "message", "") or "",
            "outgoing": bool(getattr(message, "out", False)),
        }

    async def send_message(
        self,
        entity: str | int,
        message: str,
        *,
        confirmed: bool = False,
    ) -> str:
        """Send only after the caller has explicitly confirmed the exact action."""
        if confirmed is not True:
            raise TelegramTelethonError(
                "Xabar yuborish uchun foydalanuvchining aniq tasdig'i kerak."
            )

        clean_message = message.strip()
        if not clean_message:
            raise TelegramTelethonError("Xabar matni bo'sh.")

        await self._require_authorized()
        try:
            await self._client.send_message(entity, clean_message)
        except Exception as exc:
            raise TelegramTelethonError(
                f"Telegram xabarini yuborib bo'lmadi: {type(exc).__name__}"
            ) from exc

        return "Tasdiqlangan xabar Telegram orqali yuborildi."

    async def listen_new_messages(
        self,
        callback: Callable[[dict[str, Any]], Awaitable[None]],
    ) -> None:
        """Listen for incoming messages; callback receives a safe message record."""
        await self._require_authorized()

        try:
            from telethon import events
        except ImportError as exc:
            raise TelegramTelethonError("Telethon moduli topilmadi.") from exc

        if self._new_message_handler is not None:
            self._client.remove_event_handler(self._new_message_handler)

        async def handler(event: Any) -> None:
            await callback(self._serialize_message(event.message))

        self._new_message_handler = handler
        self._client.add_event_handler(
            handler,
            events.NewMessage(incoming=True),
        )

    async def stop_listening(self) -> None:
        """Remove the incoming-message handler without disconnecting the account."""
        if self._new_message_handler is None:
            return
        try:
            self._client.remove_event_handler(self._new_message_handler)
        finally:
            self._new_message_handler = None

    async def disconnect(self) -> None:
        """Disconnect cleanly; the local session remains available for next login."""
        try:
            if self._client.is_connected():
                await self._client.disconnect()
        except Exception as exc:
            raise TelegramTelethonError(
                f"Telegram ulanishini yopishda xato: {type(exc).__name__}"
            ) from exc


class TelegramTelethonRuntime:
    """Run one Telethon client on a dedicated asyncio loop for sync voice handlers."""

    _ALLOWED_METHODS = {
        "connect",
        "request_login_code",
        "complete_login",
        "complete_two_factor_login",
        "get_dialogs",
        "get_contacts",
        "get_history",
        "search_messages",
        "send_message",
        "listen_new_messages",
        "stop_listening",
    }

    def __init__(
        self,
        session_path: str | Path | None = None,
        client_factory: Callable[..., Any] | None = None,
        call_timeout: float = 45.0,
    ) -> None:
        self.session_path = session_path
        self.client_factory = client_factory
        self.call_timeout = max(1.0, float(call_timeout))
        self._loop = asyncio.new_event_loop()
        self._ready = threading.Event()
        self._closed = False
        self._client: TelegramTelethonClient | None = None
        self._thread = threading.Thread(
            target=self._run_loop,
            name="madina-telegram-telethon",
            daemon=True,
        )
        self._thread.start()
        if not self._ready.wait(timeout=5):
            self._closed = True
            raise TelegramTelethonError("Telegram xizmatining fon oqimi ishga tushmadi.")

    def _run_loop(self) -> None:
        asyncio.set_event_loop(self._loop)
        self._ready.set()
        try:
            self._loop.run_forever()
        finally:
            pending = asyncio.all_tasks(self._loop)
            for task in pending:
                task.cancel()
            if pending:
                self._loop.run_until_complete(
                    asyncio.gather(*pending, return_exceptions=True)
                )
            self._loop.close()

    async def _invoke(self, method_name: str, *args: Any, **kwargs: Any) -> Any:
        if self._client is None:
            self._client = TelegramTelethonClient(
                session_path=self.session_path,
                client_factory=self.client_factory,
            )
        method = getattr(self._client, method_name)
        return await method(*args, **kwargs)

    def call(self, method_name: str, *args: Any, **kwargs: Any) -> Any:
        """Call an allowed async client method from the synchronous assistant."""
        if self._closed:
            raise TelegramTelethonError("Telegram fon xizmati yopilgan.")
        if method_name not in self._ALLOWED_METHODS:
            raise TelegramTelethonError("Telegram amali ruxsat etilmagan.")

        future = asyncio.run_coroutine_threadsafe(
            self._invoke(method_name, *args, **kwargs),
            self._loop,
        )
        try:
            return future.result(timeout=self.call_timeout)
        except FutureTimeoutError as exc:
            future.cancel()
            raise TelegramTelethonError(
                "Telegram serveridan javob olish vaqti tugadi."
            ) from exc

    def close(self) -> None:
        """Disconnect the client and stop the dedicated event loop."""
        if self._closed:
            return
        if self._client is not None:
            try:
                future = asyncio.run_coroutine_threadsafe(
                    self._client.disconnect(),
                    self._loop,
                )
                future.result(timeout=min(self.call_timeout, 10.0))
            except Exception:
                pass
        self._closed = True
        self._loop.call_soon_threadsafe(self._loop.stop)
        if threading.current_thread() is not self._thread:
            self._thread.join(timeout=5)
