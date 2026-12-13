"""Multilevel mock imtihonlari (10–11-sinf) va baholash mezonlari (Rubric)."""

from django.db import models

from apps.accounts.models import Group, StudentProfile
from apps.practice.models import AttemptStatus, Quiz


class Skill(models.TextChoices):
    LISTENING = "listening", "Listening"
    READING = "reading", "Reading"
    WRITING = "writing", "Writing"
    SPEAKING = "speaking", "Speaking"


class Rubric(models.Model):
    """Baholash mezonlari. A guruhda 3 ta oddiy mezon, C guruhda Multilevel mezonlari.

    criteria: [{"key": "task", "name_uz": "Topshiriqni bajarish", "description": "...", "max": 10}]
    """

    slug = models.SlugField(max_length=60, unique=True)
    group = models.CharField(max_length=1, choices=Group.choices)
    skill = models.CharField(max_length=10, choices=Skill.choices)
    title = models.CharField(max_length=150)
    criteria = models.JSONField(default=list)
    source_note = models.TextField(blank=True)

    def __str__(self) -> str:
        return self.title


class MockExam(models.Model):
    slug = models.SlugField(max_length=60, unique=True)
    title = models.CharField(max_length=200)
    group = models.CharField(max_length=1, choices=Group.choices, default=Group.C)
    is_published = models.BooleanField(default=True)

    def __str__(self) -> str:
        return self.title


class MockSection(models.Model):
    exam = models.ForeignKey(MockExam, on_delete=models.CASCADE, related_name="sections")
    order = models.PositiveIntegerField(default=0)
    skill = models.CharField(max_length=10, choices=Skill.choices)
    title = models.CharField(max_length=200)
    instructions_uz = models.TextField(blank=True)
    time_limit_minutes = models.PositiveIntegerField(default=30)
    passage = models.TextField(blank=True, help_text="Reading matni")
    audio_url = models.URLField(blank=True, help_text="Listening audio")
    quiz = models.ForeignKey(
        Quiz, null=True, blank=True, on_delete=models.SET_NULL, help_text="Listening/Reading savollari"
    )
    prompts = models.JSONField(default=list, blank=True, help_text="Writing/Speaking topshiriqlari")
    rubric = models.ForeignKey(Rubric, null=True, blank=True, on_delete=models.SET_NULL)

    class Meta:
        ordering = ["exam", "order"]


class MockAttempt(models.Model):
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="mock_attempts")
    exam = models.ForeignKey(MockExam, on_delete=models.CASCADE, related_name="attempts")
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-started_at"]

    def summary(self) -> dict:
        results = {r.section.skill: r for r in self.section_results.select_related("section")}
        out = {}
        for skill, r in results.items():
            out[skill] = {"status": r.status, "score_10": r.score_10}
        done = [r.score_10 for r in results.values() if r.status == AttemptStatus.DONE and r.score_10 is not None]
        out["overall_10"] = round(sum(done) / len(done), 1) if done else None
        return out


class MockSectionResult(models.Model):
    attempt = models.ForeignKey(MockAttempt, on_delete=models.CASCADE, related_name="section_results")
    section = models.ForeignKey(MockSection, on_delete=models.CASCADE)
    status = models.CharField(max_length=12, choices=AttemptStatus.choices, default=AttemptStatus.PENDING)
    answers = models.JSONField(default=list, blank=True)
    text = models.TextField(blank=True)
    audio = models.FileField(upload_to="mock/", blank=True)
    transcript = models.TextField(blank=True)
    scores = models.JSONField(default=dict, blank=True)
    score_10 = models.FloatField(null=True, blank=True)
    feedback_uz = models.TextField(blank=True)
    error_message = models.TextField(blank=True)

    class Meta:
        unique_together = [("attempt", "section")]
