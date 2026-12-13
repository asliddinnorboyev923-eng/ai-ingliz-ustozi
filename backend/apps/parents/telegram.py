"""Telegram: ota-ona botni /start <code> bilan ochadi → farzandiga bog'lanadi. Hisobot shablon, AI yo'q."""

import logging

import httpx
from django.conf import settings
from django.utils import timezone

from apps.parents.models import ParentLink

log = logging.getLogger(__name__)
SENT: list[dict] = []  # fake provayder yuborgan xabarlar (testlar uchun)

WELCOME = (
    "Assalomu alaykum! Siz {name}ning ota-onasi sifatida bog'landingiz. "
    "Har yakshanba kechqurun farzandingizning haftalik natijalari shu yerga keladi."
)
UNKNOWN = "Havola noto'g'ri yoki eskirgan. Iltimos, maktabdan yangi havola so'rang."


def send_message(chat_id: str, text: str) -> None:
    if settings.TELEGRAM_PROVIDER == "bot_api":
        if not settings.TELEGRAM_BOT_TOKEN:
            raise RuntimeError("TELEGRAM_BOT_TOKEN berilmagan")
        r = httpx.post(
            f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage",
            json={"chat_id": chat_id, "text": text},
            timeout=15,
        )
        r.raise_for_status()
        return
    SENT.append({"chat_id": chat_id, "text": text})
    log.info("[fake telegram] %s: %s", chat_id, text)


def handle_update(update: dict) -> None:
    msg = update.get("message") or {}
    text = (msg.get("text") or "").strip()
    chat_id = str((msg.get("chat") or {}).get("id") or "")
    if not chat_id or not text.startswith("/start"):
        return
    parts = text.split(maxsplit=1)
    code = parts[1].strip() if len(parts) > 1 else ""
    link = ParentLink.objects.filter(code=code, is_active=True).select_related("student").first()
    if not link:
        send_message(chat_id, UNKNOWN)
        return
    link.telegram_chat_id = chat_id
    link.linked_at = link.linked_at or timezone.now()
    link.save(update_fields=["telegram_chat_id", "linked_at"])
    send_message(chat_id, WELCOME.format(name=link.student.display_name.split()[0]))
