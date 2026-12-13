"""Ota-ona rozilik sahifasi va Telegram webhook."""

import hmac

from django.conf import settings
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.decorators import api_view, authentication_classes, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from apps.accounts.models import Consent
from apps.accounts.views import LoginThrottle
from apps.parents import telegram
from apps.parents.models import ParentLink


def _consent_text() -> str:
    path = settings.CONTENT_DIR / "consent" / f"{settings.CONSENT_TEXT_VERSION}.md"
    return path.read_text(encoding="utf-8") if path.exists() else "Rozilik matni hali tayyorlanmagan."


@api_view(["GET", "POST"])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([LoginThrottle])
def consent(request, code):
    link = get_object_or_404(ParentLink, code=code, is_active=True)
    student = link.student
    if request.method == "GET":
        latest = student.consents.first()
        return Response(
            {
                "student_first_name": student.display_name.split()[0],
                "school": student.classroom.school.name,
                "grade": student.grade,
                "document_version": settings.CONSENT_TEXT_VERSION,
                "text": _consent_text(),
                "current": {
                    "ai_allowed": latest.ai_allowed,
                    "signed_at": latest.signed_at,
                    "revoked": bool(latest.revoked_at),
                }
                if latest
                else None,
            }
        )
    name = (request.data.get("parent_full_name") or "").strip()
    if len(name) < 3:
        return Response({"detail": "Ota-onaning to'liq ismini kiriting."}, status=400)
    ai_allowed = bool(request.data.get("ai_allowed"))
    if request.data.get("confirm_read") is not True:
        return Response({"detail": "Matn bilan tanishganingizni belgilang."}, status=400)
    student.consents.filter(revoked_at__isnull=True).update(revoked_at=timezone.now())
    c = Consent.objects.create(
        student=student,
        parent_full_name=name[:150],
        parent_phone=(request.data.get("parent_phone") or "")[:20],
        document_version=settings.CONSENT_TEXT_VERSION,
        ai_allowed=ai_allowed,
    )
    return Response({"ok": True, "ai_allowed": c.ai_allowed, "signed_at": c.signed_at}, status=201)


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def telegram_webhook(request, secret):
    if not hmac.compare_digest(secret, settings.TELEGRAM_WEBHOOK_SECRET):
        return Response(status=403)
    telegram.handle_update(request.data)
    return Response({"ok": True})
