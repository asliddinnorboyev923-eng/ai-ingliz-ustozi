from django.db import models

from apps.accounts.models import Persona, StudentProfile
from apps.content.models import Lesson


class TutorQuestion(models.Model):
    """ "Ustozdan so'rash": video to'xtatilgan daqiqaga bog'langan bitta savol (erkin chat yo'q)."""

    class Verdict(models.TextChoices):
        IN_SCOPE = "in_scope", "Mavzu doirasida"
        OUT_OF_SCOPE = "out_of_scope", "Mavzudan tashqari"
        INAPPROPRIATE = "inappropriate", "Nomaqbul"

    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="tutor_questions")
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name="tutor_questions")
    video_second = models.FloatField(default=0)
    question = models.CharField(max_length=300)
    answer = models.TextField(blank=True)
    verdict = models.CharField(max_length=20, choices=Verdict.choices, blank=True)
    allowed = models.BooleanField(default=False)
    rejection_reason = models.CharField(max_length=200, blank=True)
    flagged_for_admin = models.BooleanField(default=False)
    persona = models.CharField(max_length=20, choices=Persona.choices)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class DailyUsage(models.Model):
    """Kunlik AI ishlatish (Toshkent sanasi bo'yicha). Limitlar server tomonda tekshiriladi."""

    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="daily_usage")
    date = models.DateField()
    speaking_seconds = models.FloatField(default=0)
    writing_count = models.PositiveIntegerField(default=0)
    questions_count = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = [("student", "date")]
        ordering = ["-date"]
