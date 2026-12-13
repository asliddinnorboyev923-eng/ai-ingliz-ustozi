import secrets

from django.db import models

from apps.accounts.models import StudentProfile, User


def _link_code() -> str:
    return secrets.token_urlsafe(9)


class ParentLink(models.Model):
    """Maktab beradigan havola: t.me/<bot>?start=<code>. Ota-ona botni ochib farzandiga bog'lanadi."""

    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="parent_links")
    code = models.CharField(max_length=32, unique=True, default=_link_code)
    parent = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="parent_links")
    telegram_chat_id = models.CharField(max_length=40, blank=True)
    linked_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)


class WeeklyReport(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Navbatda"
        SENT = "sent", "Yuborildi"
        FAILED = "failed", "Xato"
        SKIPPED = "skipped", "Bog'lanmagan"

    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="weekly_reports")
    week_start = models.DateField()
    stats = models.JSONField(default=dict)
    text = models.TextField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    sent_at = models.DateTimeField(null=True, blank=True)
    error = models.TextField(blank=True)

    class Meta:
        unique_together = [("student", "week_start")]
        ordering = ["-week_start"]
