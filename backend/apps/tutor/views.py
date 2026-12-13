from django.conf import settings
from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from apps.accounts.permissions import IsStudent
from apps.content.models import Lesson
from apps.practice.pipeline import limit_message
from apps.tutor import limits, pipeline


@api_view(["POST"])
@permission_classes([IsStudent])
def ask(request, slug):
    student = request.user.student
    lesson = get_object_or_404(Lesson, slug=slug, module__course__group=student.group, is_published=True)
    if settings.REQUIRE_AI_CONSENT and not student.has_ai_consent():
        return Response(
            {"code": "consent_required", "detail": "AI ustozdan foydalanish uchun ota-onangizning roziligi kerak."},
            status=403,
        )
    question = (request.data.get("question") or "").strip()
    if not question:
        return Response({"detail": "Savol bo'sh."}, status=400)
    if len(question) > settings.MAX_TUTOR_QUESTION_CHARS:
        return Response({"detail": f"Savol {settings.MAX_TUTOR_QUESTION_CHARS} belgidan oshmasin."}, status=400)
    try:
        second = float(request.data.get("video_second") or 0)
    except (TypeError, ValueError):
        second = 0.0
    try:
        limits.consume_question(student)
    except limits.LimitReached as exc:
        return Response(
            {
                "code": "limit_reached",
                "kind": exc.kind,
                "detail": limit_message(student.persona, student),
                "limits": limits.status(student),
            },
            status=429,
        )
    tq = pipeline.ask(student=student, lesson=lesson, second=second, question=question)
    return Response(
        {
            "id": tq.pk,
            "verdict": tq.verdict,
            "allowed": tq.allowed,
            "answer": tq.answer,
            "limits": limits.status(student),
        },
        status=201,
    )


@api_view(["GET"])
@permission_classes([IsStudent])
def my_limits(request):
    return Response(limits.status(request.user.student))
