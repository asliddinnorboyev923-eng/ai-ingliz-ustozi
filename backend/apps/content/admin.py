from django.contrib import admin

from apps.content.models import Course, Lesson, LessonSegment, Module, Topic


class SegmentInline(admin.TabularInline):
    model = LessonSegment
    extra = 0


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    list_display = ["slug", "title", "module", "order", "is_published"]
    list_filter = ["module__course", "is_published"]
    inlines = [SegmentInline]


admin.site.register([Topic, Course, Module])
