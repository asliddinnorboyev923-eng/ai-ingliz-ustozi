from django.conf import settings
from django.db import models

from apps.accounts.models import Persona, StudentProfile
from apps.content.models import Lesson, Module


class AttemptStatus(models.TextChoices):
    PENDING = "pending", "Navbatda"
    PROCESSING = "processing", "Tekshirilmoqda"
    DONE = "done", "Tayyor"
    FAILED = "failed", "Xato"


class TeacherReviewMixin(models.Model):
    """O'qituvchi AI bahosini tuzatsa — yoziladi (AI va o'qituvchi bahosi farqi ko'rsatkichi)."""

    teacher_score = models.FloatField(null=True, blank=True)
    teacher_comment = models.TextField(blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        abstract = True


# --- Testlar --------------------------------------------------------------
class Quiz(models.Model):
    class Kind(models.TextChoices):
        LESSON = "lesson", "Dars mini testi (5 savol)"
        MODULE = "module", "Modul nazorat ishi"
        PRETEST = "pretest", "Boshlang'ich test (sinov)"
        POSTTEST = "posttest", "Yakuniy test (sinov)"

    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.LESSON)
    lesson = models.ForeignKey(Lesson, null=True, blank=True, on_delete=models.CASCADE, related_name="quizzes")
    module = models.ForeignKey(Module, null=True, blank=True, on_delete=models.CASCADE, related_name="quizzes")
    slug = models.SlugField(max_length=60, unique=True)
    title = models.CharField(max_length=200)

    def __str__(self) -> str:
        return self.title


class Question(models.Model):
    class Kind(models.TextChoices):
        CHOICE = "choice", "Tanlov"
        MATCH = "match", "Moslash"
        FILL = "fill", "Bo'sh joyni to'ldirish"

    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="questions")
    order = models.PositiveIntegerField(default=0)
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.CHOICE)
    prompt = models.TextField()
    prompt_uz = models.TextField(blank=True)
    image_url = models.URLField(blank=True)
    # match: [{"left": "cat", "right": "mushuk"}], fill: {"accepted": ["am", "'m"]}
    data = models.JSONField(default=dict, blank=True)
    topic_slug = models.SlugField(max_length=60, blank=True)
    explanation_uz = models.TextField(blank=True)

    class Meta:
        ordering = ["quiz", "order"]


class Choice(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="choices")
    text = models.CharField(max_length=300)
    is_correct = models.BooleanField(default=False)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["question", "order"]


class QuizAttempt(models.Model):
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="quiz_attempts")
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="attempts")
    score = models.PositiveIntegerField(default=0)
    max_score = models.PositiveIntegerField(default=0)
    answers = models.JSONField(default=list)  # [{"question": id, "answer": ..., "correct": bool, "topic": slug}]
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    @property
    def score_10(self) -> float:
        return round(10 * self.score / self.max_score, 1) if self.max_score else 0.0


# --- Speaking -------------------------------------------------------------
class SpeakingTask(models.Model):
    class Kind(models.TextChoices):
        REPEAT = "repeat", "Takrorlash"
        QA = "qa", "Savol-javob (kutilgan javob)"
        PICTURE = "picture", "Rasm tasviri"
        OPEN = "open", "Erkin javob (B/C guruh)"

    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name="speaking_tasks")
    order = models.PositiveIntegerField(default=0)
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.REPEAT)
    prompt_uz = models.TextField()
    prompt_en = models.TextField(blank=True)
    image_url = models.URLField(blank=True)
    expected_texts = models.JSONField(default=list, blank=True, help_text="Qabul qilinadigan javoblar ro'yxati")
    keywords = models.JSONField(default=list, blank=True, help_text="STT'ga ko'rsatma sifatida beriladigan so'zlar")
    topic_slugs = models.JSONField(default=list, blank=True)
    max_seconds = models.PositiveIntegerField(default=30)

    class Meta:
        ordering = ["lesson", "order"]

    def __str__(self) -> str:
        return f"{self.lesson.slug} speaking #{self.order}"


class SpeakingAttempt(TeacherReviewMixin):
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="speaking_attempts")
    task = models.ForeignKey(SpeakingTask, on_delete=models.CASCADE, related_name="attempts")
    audio = models.FileField(upload_to="speaking/%Y/%m/%d/")
    duration_seconds = models.FloatField(default=0)
    status = models.CharField(max_length=12, choices=AttemptStatus.choices, default=AttemptStatus.PENDING)
    transcript = models.TextField(blank=True)
    scores = models.JSONField(default=dict, blank=True)  # {"accuracy": 8, "completeness": 9, ...}
    overall = models.FloatField(null=True, blank=True)
    errors = models.JSONField(default=list, blank=True)
    topic_slugs = models.JSONField(default=list, blank=True)
    persona = models.CharField(max_length=20, choices=Persona.choices)
    feedback_text = models.TextField(blank=True)
    feedback_audio = models.FileField(upload_to="tutor_audio/", blank=True)
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]


# --- Writing --------------------------------------------------------------
class WritingTask(models.Model):
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name="writing_tasks")
    order = models.PositiveIntegerField(default=0)
    prompt_uz = models.TextField()
    prompt_en = models.TextField(blank=True)
    min_sentences = models.PositiveSmallIntegerField(default=1)
    max_sentences = models.PositiveSmallIntegerField(default=5)
    topic_slugs = models.JSONField(default=list, blank=True)

    class Meta:
        ordering = ["lesson", "order"]

    def __str__(self) -> str:
        return f"{self.lesson.slug} writing #{self.order}"


class WritingSubmission(TeacherReviewMixin):
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="writing_submissions")
    task = models.ForeignKey(WritingTask, null=True, blank=True, on_delete=models.SET_NULL, related_name="submissions")
    text = models.TextField()
    status = models.CharField(max_length=12, choices=AttemptStatus.choices, default=AttemptStatus.PENDING)
    # [{"original": "is", "correction": "am", "start": 2, "end": 4, "type": "grammar",
    #   "topic": "to-be", "explanation_uz": "..."}]
    errors = models.JSONField(default=list, blank=True)
    scores = models.JSONField(default=dict, blank=True)
    overall = models.FloatField(null=True, blank=True)
    topic_slugs = models.JSONField(default=list, blank=True)
    persona = models.CharField(max_length=20, choices=Persona.choices)
    feedback_text = models.TextField(blank=True)
    corrected_text = models.TextField(blank=True)
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
