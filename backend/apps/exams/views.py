from django.conf import settings
from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from apps.accounts.permissions import IsStudent
from apps.content.serializers import QuizSerializer
from apps.exams.models import MockAttempt, MockExam, MockSectionResult, Skill
from apps.exams.services import grade_objective
from apps.exams.tasks import evaluate_mock_section
from apps.practice.views import ALLOWED_AUDIO, MAX_AUDIO_BYTES


def _section_data(s):
    return {
        "id": s.id,
        "order": s.order,
        "skill": s.skill,
        "title": s.title,
        "instructions_uz": s.instructions_uz,
        "time_limit_minutes": s.time_limit_minutes,
        "passage": s.passage,
        "audio_url": s.audio_url,
        "prompts": s.prompts,
        "quiz": QuizSerializer(s.quiz).data if s.quiz else None,
    }


@api_view(["GET"])
@permission_classes([IsStudent])
def exam_list(request):
    student = request.user.student
    exams = MockExam.objects.filter(group=student.group, is_published=True)
    return Response(
        [
            {
                "slug": e.slug,
                "title": e.title,
                "sections": e.sections.count(),
                "attempts": [
                    {"id": a.id, "started_at": a.started_at, "finished_at": a.finished_at, "summary": a.summary()}
                    for a in e.attempts.filter(student=student)[:5]
                ],
            }
            for e in exams
        ]
    )


@api_view(["POST"])
@permission_classes([IsStudent])
def exam_start(request, slug):
    student = request.user.student
    exam = get_object_or_404(MockExam, slug=slug, group=student.group, is_published=True)
    attempt = MockAttempt.objects.create(student=student, exam=exam)
    return Response(
        {
            "attempt_id": attempt.id,
            "title": exam.title,
            "sections": [_section_data(s) for s in exam.sections.select_related("quiz")],
        },
        status=201,
    )


@api_view(["POST"])
@permission_classes([IsStudent])
def section_submit(request, attempt_id, section_id):
    student = request.user.student
    attempt = get_object_or_404(MockAttempt, pk=attempt_id, student=student)
    section = get_object_or_404(attempt.exam.sections, pk=section_id)
    # Natija qatori faqat haqiqiy topshirishda saqlanadi (xato so'rov "topshirilgan" bo'lib qolmasin)
    result = MockSectionResult.objects.filter(attempt=attempt, section=section).first() or MockSectionResult(
        attempt=attempt, section=section
    )
    if result.pk and result.status in ("pending", "processing", "done"):
        return Response({"detail": "Bu bo'lim allaqachon topshirilgan."}, status=409)
    if section.skill in (Skill.LISTENING, Skill.READING):
        answers = request.data.get("answers") or {}
        if not isinstance(answers, dict):
            return Response({"detail": "answers obyekt bo'lishi kerak."}, status=400)
        grade_objective(result, answers)
        return Response({"status": result.status, "score_10": result.score_10, "summary": attempt.summary()})
    if settings.REQUIRE_AI_CONSENT and not student.has_ai_consent():
        return Response({"code": "consent_required", "detail": "AI baholash uchun ota-ona roziligi kerak."}, status=403)
    if section.skill == Skill.WRITING:
        text = (request.data.get("text") or "").strip()
        if not text or len(text) > 4000:
            return Response({"detail": "Matn bo'sh yoki juda uzun."}, status=400)
        result.text = text
    else:
        audio = request.FILES.get("audio")
        if not audio or audio.size > MAX_AUDIO_BYTES * 3:
            return Response({"detail": "Audio yuborilmadi yoki juda katta."}, status=400)
        if (audio.content_type or "").split(";")[0] not in ALLOWED_AUDIO:
            return Response({"detail": "Audio turi qo'llab-quvvatlanmaydi."}, status=400)
        result.audio = audio
    result.status = "pending"
    result.save()
    evaluate_mock_section.delay(result.pk)
    result.refresh_from_db()
    return Response({"status": result.status, "result_id": result.pk}, status=202)


@api_view(["GET"])
@permission_classes([IsStudent])
def attempt_detail(request, attempt_id):
    attempt = get_object_or_404(MockAttempt, pk=attempt_id, student=request.user.student)
    return Response(
        {
            "attempt_id": attempt.id,
            "exam": attempt.exam.title,
            "finished_at": attempt.finished_at,
            "summary": attempt.summary(),
            "sections": [
                {
                    "section_id": r.section_id,
                    "skill": r.section.skill,
                    "status": r.status,
                    "score_10": r.score_10,
                    "scores": r.scores,
                    "feedback_uz": r.feedback_uz,
                    "transcript": r.transcript,
                    "errors": r.answers if r.section.skill in (Skill.WRITING, Skill.SPEAKING) else [],
                }
                for r in attempt.section_results.select_related("section")
            ],
        }
    )
