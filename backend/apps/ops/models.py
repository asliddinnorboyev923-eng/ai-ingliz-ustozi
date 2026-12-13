from django.db import models

from apps.accounts.models import StudentProfile
from apps.content.models import Lesson


class AICall(models.Model):
    """Har bir AI chaqiruvi: model, tokenlar, soniyalar, narx. Xarajat birinchi kundan ko'rinadi."""

    class Kind(models.TextChoices):
        LLM = "llm", "LLM"
        STT = "stt", "Nutq → matn"
        TTS = "tts", "Matn → ovoz"

    kind = models.CharField(max_length=5, choices=Kind.choices)
    provider = models.CharField(max_length=40)
    model = models.CharField(max_length=80, blank=True)
    purpose = models.CharField(max_length=60)  # speaking_score, persona_reply, writing_check, tutor_classify...
    student = models.ForeignKey(
        StudentProfile, null=True, blank=True, on_delete=models.SET_NULL, related_name="ai_calls"
    )
    attempt_ref = models.CharField(max_length=60, blank=True, help_text="masalan: speaking:42")
    input_tokens = models.PositiveIntegerField(default=0)
    output_tokens = models.PositiveIntegerField(default=0)
    audio_seconds = models.FloatField(default=0)
    characters = models.PositiveIntegerField(default=0)
    cost_usd = models.DecimalField(max_digits=10, decimal_places=6, default=0)
    latency_ms = models.PositiveIntegerField(default=0)
    cached = models.BooleanField(default=False)
    success = models.BooleanField(default=True)
    error = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]


class VideoProgress(models.Model):
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="video_progress")
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name="progress")
    watched_percent = models.FloatField(default=0)
    last_second = models.FloatField(default=0)
    completed = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [("student", "lesson")]


class TTSCache(models.Model):
    """Bir xil matn + ovoz + provayder → bitta audio fayl (qayta pul to'lamaslik uchun)."""

    key = models.CharField(max_length=64, unique=True)
    provider = models.CharField(max_length=40)
    voice = models.CharField(max_length=40)
    text = models.TextField()
    audio = models.FileField(upload_to="tts_cache/")
    prerecorded = models.BooleanField(default=False, help_text="Oldindan yozilgan ibora")
    hits = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
