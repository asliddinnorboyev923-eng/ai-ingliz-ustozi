from rest_framework import serializers

from apps.accounts.models import Classroom, Persona, StudentProfile, User


class StudentPublicSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentProfile
        fields = ["id", "display_name"]


class ClassroomSerializer(serializers.ModelSerializer):
    group = serializers.CharField(read_only=True)
    school_name = serializers.CharField(source="school.name", read_only=True)
    student_count = serializers.IntegerField(source="students.count", read_only=True)

    class Meta:
        model = Classroom
        fields = ["id", "grade", "letter", "group", "join_code", "school_name", "student_count", "uses_platform"]
        read_only_fields = ["join_code"]


class MeSerializer(serializers.Serializer):
    def to_representation(self, user: User):
        data = {"id": user.id, "role": user.role, "username": user.username, "first_name": user.first_name}
        student = getattr(user, "student", None)
        if student:
            data["student"] = {
                "id": student.id,
                "display_name": student.display_name,
                "grade": student.grade,
                "group": student.group,
                "persona": student.persona,
                "classroom_id": student.classroom_id,
                "has_ai_consent": student.has_ai_consent(),
            }
        return data


class TeacherLoginSerializer(serializers.Serializer):
    phone = serializers.CharField()
    password = serializers.CharField(trim_whitespace=False)


class StudentLoginSerializer(serializers.Serializer):
    join_code = serializers.CharField(max_length=8)
    student_id = serializers.IntegerField()
    pin = serializers.RegexField(r"^\d{4,6}$")


class PersonaSerializer(serializers.Serializer):
    persona = serializers.ChoiceField(choices=Persona.choices)


class StudentCreateSerializer(serializers.Serializer):
    display_name = serializers.CharField(max_length=100)
    pin = serializers.RegexField(r"^\d{4,6}$")
