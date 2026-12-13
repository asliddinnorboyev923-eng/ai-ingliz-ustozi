from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from apps.accounts.permissions import IsStudent
from apps.content.models import Lesson
from apps.content.serializers import LessonDetailSerializer, LessonListSerializer
from apps.ops.models import VideoProgress


def _student_lessons(student):
    return Lesson.objects.filter(module__course__group=student.group, is_published=True).select_related("module")


@api_view(["GET"])
@permission_classes([IsStudent])
def lesson_list(request):
    student = request.user.student
    lessons = _student_lessons(student)
    progress = {p.lesson_id: p for p in VideoProgress.objects.filter(student=student)}
    return Response(LessonListSerializer(lessons, many=True, context={"progress": progress}).data)


@api_view(["GET"])
def lesson_detail(request, slug):
    """O'quvchi faqat o'z guruhidagi darsni ko'radi; o'qituvchi istalganini (proyektor rejimi)."""
    if hasattr(request.user, "student"):
        lesson = get_object_or_404(_student_lessons(request.user.student), slug=slug)
    elif request.user.is_teacher or request.user.is_superuser:
        lesson = get_object_or_404(Lesson, slug=slug)
    else:
        return Response(status=403)
    lesson = Lesson.objects.prefetch_related(
        "segments", "topics", "quizzes__questions__choices", "speaking_tasks", "writing_tasks"
    ).get(pk=lesson.pk)
    return Response(LessonDetailSerializer(lesson).data)


@api_view(["POST"])
@permission_classes([IsStudent])
def lesson_progress(request, slug):
    student = request.user.student
    lesson = get_object_or_404(_student_lessons(student), slug=slug)
    try:
        second = float(request.data.get("last_second", 0))
        percent = float(request.data.get("watched_percent", 0))
    except (TypeError, ValueError):
        return Response({"detail": "Noto'g'ri qiymat."}, status=400)
    percent = max(0.0, min(100.0, percent))
    prog, _ = VideoProgress.objects.get_or_create(student=student, lesson=lesson)
    prog.last_second = max(0.0, second)
    prog.watched_percent = max(prog.watched_percent, percent)
    prog.completed = prog.completed or prog.watched_percent >= 90
    prog.save()
    return Response({"watched_percent": prog.watched_percent, "completed": prog.completed})
