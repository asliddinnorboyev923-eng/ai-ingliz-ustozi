from django.contrib import admin

from apps.tutor.models import DailyUsage, TutorQuestion


@admin.register(TutorQuestion)
class TutorQuestionAdmin(admin.ModelAdmin):
    list_display = ["student", "lesson", "question", "verdict", "flagged_for_admin", "created_at"]
    list_filter = ["verdict", "flagged_for_admin"]


admin.site.register(DailyUsage)
