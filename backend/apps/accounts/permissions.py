from rest_framework.permissions import BasePermission

from apps.accounts.models import User


class IsStudent(BasePermission):
    message = "Faqat o'quvchilar uchun."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and hasattr(request.user, "student"))


class IsTeacher(BasePermission):
    message = "Faqat o'qituvchilar uchun."

    def has_permission(self, request, view):
        u = request.user
        return bool(u and u.is_authenticated and (u.is_teacher or u.is_superuser))


class IsSchoolAdmin(BasePermission):
    message = "Faqat maktab admini uchun."

    def has_permission(self, request, view):
        u = request.user
        return bool(
            u and u.is_authenticated and (u.role in {User.Role.SCHOOL_ADMIN, User.Role.ADMIN} or u.is_superuser)
        )


def teacher_classrooms(user):
    from apps.accounts.models import Classroom

    if user.is_superuser or user.role == User.Role.ADMIN:
        return Classroom.objects.all()
    if user.role == User.Role.SCHOOL_ADMIN:
        return Classroom.objects.filter(school=user.school)
    return Classroom.objects.filter(teacher=user)
