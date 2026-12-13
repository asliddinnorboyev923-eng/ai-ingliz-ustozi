from django.contrib.auth import authenticate
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle

from apps.accounts.models import Classroom, User
from apps.accounts.permissions import IsStudent
from apps.accounts.serializers import (
    MeSerializer,
    PersonaSerializer,
    StudentLoginSerializer,
    StudentPublicSerializer,
    TeacherLoginSerializer,
)
from apps.tutor import limits


class LoginThrottle(SimpleRateThrottle):
    """PIN'ni taxmin qilishga qarshi: IP bo'yicha daqiqasiga cheklov."""

    scope = "login"

    def get_cache_key(self, request, view):
        return self.cache_format % {"scope": self.scope, "ident": self.get_ident(request)}


def _token_response(user: User) -> Response:
    token, _ = Token.objects.get_or_create(user=user)
    return Response({"token": token.key, "user": MeSerializer(user).data})


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([LoginThrottle])
def teacher_login(request):
    s = TeacherLoginSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    user = User.objects.filter(phone=s.validated_data["phone"].strip()).first()
    if not user or not user.is_teacher:
        return Response({"detail": "Telefon yoki parol noto'g'ri."}, status=status.HTTP_400_BAD_REQUEST)
    auth = authenticate(request, username=user.username, password=s.validated_data["password"])
    if not auth:
        return Response({"detail": "Telefon yoki parol noto'g'ri."}, status=status.HTTP_400_BAD_REQUEST)
    return _token_response(auth)


@api_view(["GET"])
@permission_classes([AllowAny])
@throttle_classes([LoginThrottle])
def classroom_by_code(request, code: str):
    """Sinf rejimi / QR: sinf kodi bo'yicha o'quvchilar ro'yxati (faqat ism, PIN alohida)."""
    classroom = get_object_or_404(Classroom, join_code=code.upper())
    return Response(
        {
            "classroom": {
                "grade": classroom.grade,
                "letter": classroom.letter,
                "group": classroom.group,
                "school": classroom.school.name,
            },
            "students": StudentPublicSerializer(classroom.students.all(), many=True).data,
        }
    )


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([LoginThrottle])
def student_login(request):
    s = StudentLoginSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    classroom = Classroom.objects.filter(join_code=s.validated_data["join_code"].upper()).first()
    student = classroom.students.filter(pk=s.validated_data["student_id"]).first() if classroom else None
    if not student or not student.check_pin(s.validated_data["pin"]):
        return Response({"detail": "PIN noto'g'ri."}, status=status.HTTP_400_BAD_REQUEST)
    return _token_response(student.user)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def logout(request):
    Token.objects.filter(user=request.user).delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["GET"])
def me(request):
    data = MeSerializer(request.user).data
    if hasattr(request.user, "student"):
        data["limits"] = limits.status(request.user.student)
    return Response(data)


@api_view(["POST"])
@permission_classes([IsStudent])
def set_persona(request):
    s = PersonaSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    student = request.user.student
    student.persona = s.validated_data["persona"]
    student.save(update_fields=["persona"])
    return Response({"persona": student.persona})
