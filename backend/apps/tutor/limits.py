"""Kunlik limitlar (server tomonda). Hisob 00:00 da Toshkent vaqti bilan yangilanadi."""

from dataclasses import dataclass
from zoneinfo import ZoneInfo

from django.conf import settings
from django.db import transaction
from django.db.models import F
from django.utils import timezone

from apps.tutor.models import DailyUsage

TASHKENT = ZoneInfo("Asia/Tashkent")


def tashkent_today():
    return timezone.now().astimezone(TASHKENT).date()


@dataclass
class Limits:
    speaking_seconds: int
    writing_texts: int
    tutor_questions: int


def limits_for(student) -> Limits:
    return Limits(
        speaking_seconds=student.daily_speaking_seconds or settings.DAILY_SPEAKING_SECONDS,
        writing_texts=student.daily_writing_texts or settings.DAILY_WRITING_TEXTS,
        tutor_questions=student.daily_tutor_questions or settings.DAILY_TUTOR_QUESTIONS,
    )


def usage_for(student) -> DailyUsage:
    usage, _ = DailyUsage.objects.get_or_create(student=student, date=tashkent_today())
    return usage


def status(student) -> dict:
    lim = limits_for(student)
    u = usage_for(student)
    return {
        "date": u.date.isoformat(),
        "speaking": {
            "used_seconds": round(u.speaking_seconds),
            "limit_seconds": lim.speaking_seconds,
            "left_seconds": max(0, lim.speaking_seconds - round(u.speaking_seconds)),
        },
        "writing": {
            "used": u.writing_count,
            "limit": lim.writing_texts,
            "left": max(0, lim.writing_texts - u.writing_count),
        },
        "questions": {
            "used": u.questions_count,
            "limit": lim.tutor_questions,
            "left": max(0, lim.tutor_questions - u.questions_count),
        },
    }


class LimitReached(Exception):
    def __init__(self, kind: str):
        super().__init__(kind)
        self.kind = kind


def ensure_speaking_left(student) -> None:
    if usage_for(student).speaking_seconds >= limits_for(student).speaking_seconds:
        raise LimitReached("speaking")


def add_speaking(student, seconds: float) -> None:
    usage_for(student)
    DailyUsage.objects.filter(student=student, date=tashkent_today()).update(
        speaking_seconds=F("speaking_seconds") + max(0.0, seconds)
    )


@transaction.atomic
def consume_writing(student) -> None:
    u = DailyUsage.objects.select_for_update().get(pk=usage_for(student).pk)
    if u.writing_count >= limits_for(student).writing_texts:
        raise LimitReached("writing")
    u.writing_count = F("writing_count") + 1
    u.save(update_fields=["writing_count"])


@transaction.atomic
def consume_question(student) -> None:
    u = DailyUsage.objects.select_for_update().get(pk=usage_for(student).pk)
    if u.questions_count >= limits_for(student).tutor_questions:
        raise LimitReached("questions")
    u.questions_count = F("questions_count") + 1
    u.save(update_fields=["questions_count"])


def refund_writing(student) -> None:
    """Texnik xato bo'lsa — urinish limitdan qaytariladi."""
    DailyUsage.objects.filter(student=student, date=tashkent_today(), writing_count__gt=0).update(
        writing_count=F("writing_count") - 1
    )
