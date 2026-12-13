import secrets

from django.db import transaction

from apps.accounts.models import Classroom, StudentProfile, User


@transaction.atomic
def create_student(classroom: Classroom, display_name: str, pin: str) -> StudentProfile:
    username = f"s{classroom.pk}-{secrets.token_hex(4)}"
    user = User.objects.create(username=username, role=User.Role.STUDENT, school=classroom.school,
                               first_name=display_name[:150])
    user.set_unusable_password()
    user.save(update_fields=["password"])
    student = StudentProfile(user=user, classroom=classroom, display_name=display_name)
    student.set_pin(pin)
    student.save()
    return student
