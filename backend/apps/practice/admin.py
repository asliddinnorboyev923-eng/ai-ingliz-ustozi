from django.contrib import admin

from apps.practice.models import (
    Choice,
    Question,
    Quiz,
    QuizAttempt,
    SpeakingAttempt,
    SpeakingTask,
    WritingSubmission,
    WritingTask,
)


class ChoiceInline(admin.TabularInline):
    model = Choice
    extra = 0


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ["quiz", "order", "kind", "prompt", "topic_slug"]
    inlines = [ChoiceInline]


@admin.register(SpeakingAttempt)
class SpeakingAttemptAdmin(admin.ModelAdmin):
    list_display = ["student", "task", "status", "overall", "teacher_score", "persona", "created_at"]
    list_filter = ["status", "persona"]


@admin.register(WritingSubmission)
class WritingSubmissionAdmin(admin.ModelAdmin):
    list_display = ["student", "task", "status", "overall", "teacher_score", "persona", "created_at"]
    list_filter = ["status", "persona"]


admin.site.register([Quiz, QuizAttempt, SpeakingTask, WritingTask])
