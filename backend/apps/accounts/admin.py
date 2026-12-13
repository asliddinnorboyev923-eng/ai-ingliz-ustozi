from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from apps.accounts.models import Classroom, Consent, School, StudentProfile, User


@admin.register(User)
class AppUserAdmin(UserAdmin):
    list_display = ["username", "first_name", "last_name", "role", "phone", "school"]
    list_filter = ["role", "school"]
    fieldsets = (*UserAdmin.fieldsets, ("Platforma", {"fields": ["role", "phone", "school", "telegram_chat_id"]}))


admin.site.register(School)


@admin.register(Classroom)
class ClassroomAdmin(admin.ModelAdmin):
    list_display = ["__str__", "teacher", "join_code", "uses_platform"]
    list_filter = ["school", "grade", "uses_platform"]


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ["display_name", "classroom", "persona"]
    list_filter = ["classroom__school", "classroom"]
    search_fields = ["display_name"]
    exclude = ["pin_hash"]


@admin.register(Consent)
class ConsentAdmin(admin.ModelAdmin):
    list_display = ["student", "parent_full_name", "ai_allowed", "document_version", "signed_at", "revoked_at"]
    list_filter = ["ai_allowed", "document_version"]
