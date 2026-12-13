"""Maktab admini paneli: sinflar, o'qituvchilar, rozilik qamrovi, xarajat."""

from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.db.models import Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from apps.accounts.models import Classroom, User
from apps.accounts.permissions import IsSchoolAdmin, teacher_classrooms
from apps.accounts.serializers import ClassroomSerializer
from apps.ops.models import AICall


@api_view(["GET"])
@permission_classes([IsSchoolAdmin])
def overview(request):
    classrooms = teacher_classrooms(request.user).select_related("school", "teacher")
    month_ago = timezone.now() - timedelta(days=30)
    rows = []
    for c in classrooms:
        students = list(c.students.all())
        consented = sum(1 for s in students if s.has_ai_consent())
        cost = AICall.objects.filter(student__in=students, created_at__gte=month_ago).aggregate(s=Sum("cost_usd"))[
            "s"
        ] or Decimal(0)
        rows.append(
            {
                **ClassroomSerializer(c).data,
                "teacher": c.teacher.get_full_name() or c.teacher.username if c.teacher else None,
                "teacher_id": c.teacher_id,
                "consent_percent": round(100 * consented / len(students), 1) if students else 0,
                "ai_cost_30d_uzs": round(float(cost) * settings.USD_TO_UZS),
            }
        )
    school = request.user.school
    teachers = (
        User.objects.filter(school=school, role__in=[User.Role.TEACHER, User.Role.SCHOOL_ADMIN])
        if school
        else User.objects.filter(role=User.Role.TEACHER)
    )
    return Response(
        {
            "school": school.name if school else None,
            "classrooms": rows,
            "teachers": [{"id": t.id, "name": t.get_full_name() or t.username, "phone": t.phone} for t in teachers],
        }
    )


@api_view(["POST"])
@permission_classes([IsSchoolAdmin])
def create_classroom(request):
    school = request.user.school
    if not school:
        return Response({"detail": "Admin maktabga biriktirilmagan."}, status=400)
    s = ClassroomSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    teacher = None
    if tid := request.data.get("teacher_id"):
        teacher = get_object_or_404(User, pk=tid, school=school)
    c = s.save(school=school, teacher=teacher)
    return Response(ClassroomSerializer(c).data, status=201)


@api_view(["PATCH"])
@permission_classes([IsSchoolAdmin])
def update_classroom(request, pk):
    c = get_object_or_404(teacher_classrooms(request.user), pk=pk)
    if "teacher_id" in request.data:
        tid = request.data["teacher_id"]
        c.teacher = get_object_or_404(User, pk=tid, school=c.school) if tid else None
    if "uses_platform" in request.data:
        c.uses_platform = bool(request.data["uses_platform"])
    c.save()
    return Response(ClassroomSerializer(Classroom.objects.get(pk=c.pk)).data)
