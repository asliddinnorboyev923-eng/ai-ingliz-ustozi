from django.contrib import admin

from apps.parents.models import ParentLink, WeeklyReport


@admin.register(ParentLink)
class ParentLinkAdmin(admin.ModelAdmin):
    list_display = ["student", "code", "linked_at", "is_active"]


@admin.register(WeeklyReport)
class WeeklyReportAdmin(admin.ModelAdmin):
    list_display = ["student", "week_start", "status", "sent_at"]
    list_filter = ["status"]
