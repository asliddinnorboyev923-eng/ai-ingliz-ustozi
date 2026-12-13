from django.contrib import admin

from apps.exams.models import MockAttempt, MockExam, MockSection, MockSectionResult, Rubric


class SectionInline(admin.StackedInline):
    model = MockSection
    extra = 0


@admin.register(MockExam)
class MockExamAdmin(admin.ModelAdmin):
    inlines = [SectionInline]


admin.site.register([Rubric, MockAttempt, MockSectionResult])
