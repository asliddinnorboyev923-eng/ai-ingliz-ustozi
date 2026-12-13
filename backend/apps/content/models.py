from django.db import models

from apps.accounts.models import Group


class Topic(models.Model):
    """Grammatika/lug'at mavzusi ("to-be", "present-simple"...). Zaif mavzu tahlili shunga tayanadi."""

    slug = models.SlugField(max_length=60, unique=True)
    name = models.CharField(max_length=120)
    name_uz = models.CharField(max_length=120, blank=True)
    group = models.CharField(max_length=1, choices=Group.choices, default=Group.A)

    class Meta:
        ordering = ["group", "slug"]

    def __str__(self) -> str:
        return self.name_uz or self.name


class Course(models.Model):
    group = models.CharField(max_length=1, choices=Group.choices, unique=True)
    title = models.CharField(max_length=150)
    description = models.TextField(blank=True)

    def __str__(self) -> str:
        return self.title


class Module(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="modules")
    slug = models.SlugField(max_length=60, unique=True)
    title = models.CharField(max_length=150)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["course", "order"]

    def __str__(self) -> str:
        return self.title


class Lesson(models.Model):
    module = models.ForeignKey(Module, on_delete=models.CASCADE, related_name="lessons")
    slug = models.SlugField(max_length=60, unique=True, help_text="Masalan: a-01 (content/lessons/a-01.yaml)")
    title = models.CharField(max_length=200)
    title_en = models.CharField(max_length=200, blank=True)
    order = models.PositiveIntegerField(default=0)
    video_url = models.URLField(blank=True, help_text="Remotion render natijasi (MinIO/S3 havolasi)")
    duration_seconds = models.PositiveIntegerField(default=0)
    topics = models.ManyToManyField(Topic, blank=True, related_name="lessons")
    vocabulary = models.JSONField(default=list, blank=True, help_text='[{"en": "hello", "uz": "salom"}]')
    script = models.JSONField(
        default=dict, blank=True, help_text="YAML ssenariy (video va AI ustoz uchun yagona manba)"
    )
    is_published = models.BooleanField(default=True)

    class Meta:
        ordering = ["module__course", "module__order", "order"]

    def __str__(self) -> str:
        return f"{self.slug}: {self.title}"

    @property
    def group(self) -> str:
        return self.module.course.group

    def covered_topics(self):
        """Shu dars va undan oldingi darslardagi barcha mavzular ("faqat o'tilgan mavzular" qoidasi)."""
        earlier = Lesson.objects.filter(module__course=self.module.course).filter(
            models.Q(module__order__lt=self.module.order)
            | models.Q(module__order=self.module.order, order__lte=self.order)
        )
        return Topic.objects.filter(lessons__in=earlier).distinct()


class LessonSegment(models.Model):
    """Video sahnasi: boshlanish/tugash soniyasi va matni. "Ustozdan so'rash" konteksti."""

    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name="segments")
    order = models.PositiveIntegerField()
    kind = models.CharField(max_length=20, default="board")
    start_seconds = models.FloatField()
    end_seconds = models.FloatField()
    text_uz = models.TextField(blank=True)
    text_en = models.TextField(blank=True)
    topic_slugs = models.JSONField(default=list, blank=True)

    class Meta:
        ordering = ["lesson", "order"]
        unique_together = [("lesson", "order")]

    def __str__(self) -> str:
        return f"{self.lesson.slug} #{self.order} ({self.start_seconds:.0f}–{self.end_seconds:.0f}s)"
