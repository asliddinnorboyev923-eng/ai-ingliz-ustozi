"""O'qituvchi paneli API: sinflar, zaif mavzular, o'quvchi sahifasi, baho tuzatish, sinf rejimi."""

import io
import secrets

import qrcode
import qrcode.image.svg
from django.conf import settings
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from apps.accounts.models import StudentProfile
from apps.accounts.permissions import IsTeacher, teacher_classrooms
from apps.accounts.serializers import ClassroomSerializer, StudentCreateSerializer
from apps.accounts.services import create_student
from apps.content.models import Lesson
from apps.parents.models import ParentLink
from apps.practice import analytics
from apps.practice.models import SpeakingAttempt, WritingSubmission


def _classroom(request, pk):
    return get_object_or_404(teacher_classrooms(request.user), pk=pk)


def _student(request, pk):
    return get_object_or_404(StudentProfile.objects.filter(classroom__in=teacher_classrooms(request.user)), pk=pk)


@api_view(["GET"])
@permission_classes([IsTeacher])
def classes(request):
    return Response(ClassroomSerializer(teacher_classrooms(request.user).select_related("school"), many=True).data)


@api_view(["GET"])
@permission_classes([IsTeacher])
def class_overview(request, pk):
    c = _classroom(request, pk)
    return Response({"classroom": ClassroomSerializer(c).data, **analytics.classroom_overview(c)})


@api_view(["POST"])
@permission_classes([IsTeacher])
def add_student(request, pk):
    c = _classroom(request, pk)
    s = StudentCreateSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    student = create_student(c, s.validated_data["display_name"], s.validated_data["pin"])
    return Response({"id": student.pk, "display_name": student.display_name}, status=201)


@api_view(["GET", "PATCH"])
@permission_classes([IsTeacher])
def student_detail(request, pk):
    student = _student(request, pk)
    if request.method == "PATCH":
        for field in ("daily_speaking_seconds", "daily_writing_texts", "daily_tutor_questions"):
            if field in request.data:
                val = request.data[field]
                if val in (None, ""):
                    setattr(student, field, None)
                else:
                    try:
                        val = int(val)
                    except (TypeError, ValueError):
                        return Response({"detail": f"{field} butun son bo'lishi kerak."}, status=400)
                    if val < 0 or val > 24 * 3600:
                        return Response({"detail": f"{field} noto'g'ri."}, status=400)
                    setattr(student, field, val)
        student.save()
    return Response(analytics.student_detail(student))


@api_view(["POST"])
@permission_classes([IsTeacher])
def reset_pin(request, pk):
    student = _student(request, pk)
    pin = f"{secrets.randbelow(10000):04d}"
    student.set_pin(pin)
    student.save(update_fields=["pin_hash"])
    return Response({"student_id": student.pk, "display_name": student.display_name, "pin": pin})


@api_view(["POST"])
@permission_classes([IsTeacher])
def review(request, kind, pk):
    """O'qituvchi AI bahosini tuzatadi (0–10) va izoh qoldiradi."""
    model = {"speaking": SpeakingAttempt, "writing": WritingSubmission}.get(kind)
    if not model:
        return Response(status=404)
    obj = get_object_or_404(model.objects.filter(student__classroom__in=teacher_classrooms(request.user)), pk=pk)
    try:
        score = float(request.data.get("teacher_score"))
    except (TypeError, ValueError):
        return Response({"detail": "teacher_score 0–10 oralig'ida son bo'lsin."}, status=400)
    if not 0 <= score <= 10:
        return Response({"detail": "teacher_score 0–10 oralig'ida son bo'lsin."}, status=400)
    obj.teacher_score = score
    obj.teacher_comment = (request.data.get("teacher_comment") or "")[:1000]
    obj.reviewed_by = request.user
    obj.reviewed_at = timezone.now()
    obj.save(update_fields=["teacher_score", "teacher_comment", "reviewed_by", "reviewed_at"])
    return Response({"id": obj.pk, "overall": obj.overall, "teacher_score": obj.teacher_score})


def _join_url(classroom) -> str:
    return f"{settings.FRONTEND_URL.rstrip('/')}/sinf/{classroom.join_code}"


@api_view(["GET"])
@permission_classes([IsTeacher])
def class_mode(request, pk):
    """Proyektor rejimi: QR havola, sinf ro'yxati, dars uchun dialog kartochkalari."""
    c = _classroom(request, pk)
    lesson_slug = request.query_params.get("lesson")
    lesson = Lesson.objects.filter(slug=lesson_slug).first() if lesson_slug else None
    return Response(
        {
            "join_url": _join_url(c),
            "qr_svg_url": request.build_absolute_uri(f"/api/teacher/classes/{c.pk}/qr.svg"),
            "join_code": c.join_code,
            "students": [{"id": s.pk, "display_name": s.display_name} for s in c.students.all()],
            "lesson": {
                "slug": lesson.slug,
                "title": lesson.title,
                "video_url": lesson.video_url,
                "dialog_cards": lesson.script.get("dialog_cards", []),
            }
            if lesson
            else None,
            "lessons": list(
                Lesson.objects.filter(module__course__group=c.group, is_published=True).values("slug", "title", "order")
            ),
            "tablets_hint": "6 ta planshet: o'quvchilar navbat bilan ismini tanlab, PIN kiritadi.",
        }
    )


@api_view(["GET"])
@permission_classes([IsTeacher])
def class_qr(request, pk):
    c = _classroom(request, pk)
    img = qrcode.make(_join_url(c), image_factory=qrcode.image.svg.SvgPathImage, box_size=12)
    buf = io.BytesIO()
    img.save(buf)
    return HttpResponse(buf.getvalue(), content_type="image/svg+xml")


@api_view(["POST"])
@permission_classes([IsTeacher])
def login_cards(request, pk):
    """Bosma kirish kartochkalari: tanlangan o'quvchilarga yangi PIN beradi (eskisi bekor bo'ladi)."""
    c = _classroom(request, pk)
    ids = request.data.get("student_ids") or []
    students = c.students.filter(pk__in=ids) if ids else c.students.all()
    cards = []
    for s in students:
        pin = f"{secrets.randbelow(10000):04d}"
        s.set_pin(pin)
        s.save(update_fields=["pin_hash"])
        cards.append(
            {
                "student_id": s.pk,
                "display_name": s.display_name,
                "pin": pin,
                "join_code": c.join_code,
                "join_url": _join_url(c),
            }
        )
    return Response({"cards": cards})


@api_view(["POST"])
@permission_classes([IsTeacher])
def parent_link(request, pk):
    """Ota-ona uchun havola: Telegram bot (haftalik hisobot) va rozilik sahifasi."""
    student = _student(request, pk)
    link = ParentLink.objects.filter(
        student=student, is_active=True, linked_at__isnull=True
    ).first() or ParentLink.objects.create(student=student)
    return Response(
        {
            "code": link.code,
            "telegram_url": f"https://t.me/{settings.TELEGRAM_BOT_USERNAME}?start={link.code}",
            "consent_url": f"{settings.FRONTEND_URL.rstrip('/')}/rozilik/{link.code}",
        },
        status=201,
    )


@api_view(["GET"])
@permission_classes([IsTeacher])
def pilot_metrics(request):
    return Response(analytics.pilot_metrics(teacher_classrooms(request.user)))
