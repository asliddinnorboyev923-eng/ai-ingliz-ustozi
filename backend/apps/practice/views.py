from django.conf import settings
from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view, parser_classes, permission_classes
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from ai import rules
from apps.accounts.permissions import IsStudent
from apps.practice import quiz as quiz_logic
from apps.practice.models import Quiz, SpeakingAttempt, SpeakingTask, WritingSubmission, WritingTask
from apps.practice.pipeline import limit_message
from apps.practice.serializers import QuizAttemptSerializer, SpeakingAttemptSerializer, WritingSubmissionSerializer
from apps.practice.tasks import evaluate_speaking_task, evaluate_writing_task
from apps.tutor import limits

MAX_AUDIO_BYTES = 3 * 1024 * 1024
ALLOWED_AUDIO = {
    "audio/webm",
    "audio/ogg",
    "audio/wav",
    "audio/x-wav",
    "audio/wave",
    "audio/mp4",
    "audio/mpeg",
    "audio/m4a",
    "audio/x-m4a",
    "video/webm",
    "application/octet-stream",
}


def _consent_error(student):
    if settings.REQUIRE_AI_CONSENT and not student.has_ai_consent():
        return Response(
            {"code": "consent_required", "detail": "AI ustozdan foydalanish uchun ota-onangizning roziligi kerak."},
            status=403,
        )
    return None


def _limit_response(student, kind):
    return Response(
        {
            "code": "limit_reached",
            "kind": kind,
            "detail": limit_message(student.persona, student),
            "limits": limits.status(student),
        },
        status=429,
    )


@api_view(["POST"])
@permission_classes([IsStudent])
def quiz_submit(request, slug):
    student = request.user.student
    quiz = get_object_or_404(Quiz, slug=slug)
    if quiz.lesson and quiz.lesson.module.course.group != student.group:
        return Response(status=404)
    answers = request.data.get("answers") or {}
    if not isinstance(answers, dict):
        return Response({"detail": "answers obyekt bo'lishi kerak."}, status=400)
    attempt = quiz_logic.grade(student, quiz, answers)
    return Response(QuizAttemptSerializer(attempt).data, status=201)


@api_view(["POST"])
@permission_classes([IsStudent])
@parser_classes([MultiPartParser, FormParser])
def speaking_submit(request, task_id):
    student = request.user.student
    task = get_object_or_404(SpeakingTask, pk=task_id, lesson__module__course__group=student.group)
    if err := _consent_error(student):
        return err
    try:
        limits.ensure_speaking_left(student)
    except limits.LimitReached as exc:
        return _limit_response(student, exc.kind)
    audio = request.FILES.get("audio")
    if not audio:
        return Response({"detail": "Audio fayl yuborilmadi."}, status=400)
    if audio.size > MAX_AUDIO_BYTES:
        return Response({"detail": "Yozuv juda katta (30 soniyagacha bo'lsin)."}, status=400)
    content_type = (audio.content_type or "").split(";")[0]
    if content_type not in ALLOWED_AUDIO:
        return Response({"detail": f"Audio turi qo'llab-quvvatlanmaydi: {content_type}"}, status=400)
    try:
        duration = float(request.data.get("duration_seconds") or 0)
    except ValueError:
        duration = 0.0
    max_s = min(task.max_seconds, settings.MAX_RECORDING_SECONDS)
    if duration > max_s + 1:
        return Response({"detail": f"Yozuv {max_s} soniyadan oshmasligi kerak."}, status=400)
    attempt = SpeakingAttempt.objects.create(
        student=student, task=task, audio=audio, duration_seconds=duration, persona=student.persona
    )
    evaluate_speaking_task.delay(attempt.pk)
    attempt.refresh_from_db()
    return Response(SpeakingAttemptSerializer(attempt, context={"request": request}).data, status=202)


@api_view(["GET"])
@permission_classes([IsStudent])
def speaking_detail(request, pk):
    attempt = get_object_or_404(SpeakingAttempt, pk=pk, student=request.user.student)
    return Response(SpeakingAttemptSerializer(attempt, context={"request": request}).data)


@api_view(["POST"])
@permission_classes([IsStudent])
@parser_classes([JSONParser])
def writing_submit(request, task_id):
    student = request.user.student
    task = get_object_or_404(WritingTask, pk=task_id, lesson__module__course__group=student.group)
    if err := _consent_error(student):
        return err
    text = (request.data.get("text") or "").strip()
    if not text:
        return Response({"detail": "Matn bo'sh."}, status=400)
    if len(text) > 1500:
        return Response({"detail": "Matn juda uzun."}, status=400)
    n = rules.count_sentences(text)
    if n > task.max_sentences + 2:
        return Response({"detail": f"Ko'pi bilan {task.max_sentences} ta gap yozing."}, status=400)
    try:
        limits.consume_writing(student)
    except limits.LimitReached as exc:
        return _limit_response(student, exc.kind)
    sub = WritingSubmission.objects.create(student=student, task=task, text=text, persona=student.persona)
    evaluate_writing_task.delay(sub.pk)
    sub.refresh_from_db()
    return Response(WritingSubmissionSerializer(sub).data, status=202)


@api_view(["GET"])
@permission_classes([IsStudent])
def writing_detail(request, pk):
    sub = get_object_or_404(WritingSubmission, pk=pk, student=request.user.student)
    return Response(WritingSubmissionSerializer(sub).data)


@api_view(["GET"])
@permission_classes([IsStudent])
def my_history(request):
    student = request.user.student
    return Response(
        {
            "speaking": SpeakingAttemptSerializer(
                student.speaking_attempts.all()[:20], many=True, context={"request": request}
            ).data,
            "writing": WritingSubmissionSerializer(student.writing_submissions.all()[:20], many=True).data,
            "quizzes": QuizAttemptSerializer(student.quiz_attempts.all()[:20], many=True).data,
        }
    )
