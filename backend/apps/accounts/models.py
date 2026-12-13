import secrets
import string

from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.models import AbstractUser
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Group(models.TextChoices):
    A = "A", "4–6-sinf (A0 → A2)"
    B = "B", "7–9-sinf (A2 → B1)"
    C = "C", "10–11-sinf (B1 → B2)"


def group_for_grade(grade: int) -> str:
    if grade <= 6:
        return Group.A
    if grade <= 9:
        return Group.B
    return Group.C


class Persona(models.TextChoices):
    HAZILKASH = "hazilkash", "Hazilkash"
    QATTIQQOL = "qattiqqol", "Qattiqqo'l"
    MEHRIBON = "mehribon", "Mehribon"
    SARGUZASHTCHI = "sarguzashtchi", "Sarguzashtchi"


class School(models.Model):
    class ContractStatus(models.TextChoices):
        PILOT = "pilot", "Sinov"
        ACTIVE = "active", "Faol"
        PAUSED = "paused", "To'xtatilgan"

    name = models.CharField(max_length=200)
    city = models.CharField(max_length=100, blank=True)
    contract_status = models.CharField(max_length=20, choices=ContractStatus.choices, default=ContractStatus.PILOT)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return self.name


class User(AbstractUser):
    class Role(models.TextChoices):
        STUDENT = "student", "O'quvchi"
        TEACHER = "teacher", "O'qituvchi"
        PARENT = "parent", "Ota-ona"
        SCHOOL_ADMIN = "school_admin", "Maktab admini"
        ADMIN = "admin", "Admin"

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.STUDENT)
    phone = models.CharField(max_length=20, unique=True, null=True, blank=True)
    telegram_chat_id = models.CharField(max_length=40, blank=True)
    school = models.ForeignKey(School, null=True, blank=True, on_delete=models.SET_NULL, related_name="users")

    @property
    def is_teacher(self) -> bool:
        return self.role in {self.Role.TEACHER, self.Role.SCHOOL_ADMIN, self.Role.ADMIN}


def _join_code() -> str:
    alphabet = string.ascii_uppercase + string.digits
    alphabet = alphabet.translate(str.maketrans("", "", "O0I1"))
    return "".join(secrets.choice(alphabet) for _ in range(6))


class Classroom(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="classrooms")
    grade = models.PositiveSmallIntegerField(validators=[MinValueValidator(4), MaxValueValidator(11)])
    letter = models.CharField(max_length=4, blank=True)
    teacher = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="classrooms",
        limit_choices_to={"role__in": ["teacher", "school_admin"]},
    )
    join_code = models.CharField(max_length=8, unique=True, default=_join_code)
    uses_platform = models.BooleanField(default=True, help_text="Sinov: platformasiz nazorat sinfi uchun o'chiring")

    class Meta:
        ordering = ["grade", "letter"]

    @property
    def group(self) -> str:
        return group_for_grade(self.grade)

    def __str__(self) -> str:
        return f"{self.school} — {self.grade}{self.letter}"


class StudentProfile(models.Model):
    """O'quvchi. Ismi faqat bizning bazada qoladi, AI provayderga yuborilmaydi."""

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="student")
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name="students")
    display_name = models.CharField(max_length=100)
    pin_hash = models.CharField(max_length=128)
    persona = models.CharField(max_length=20, choices=Persona.choices, default=Persona.MEHRIBON)
    daily_speaking_seconds = models.PositiveIntegerField(
        null=True, blank=True, help_text="Bo'sh bo'lsa — standart limit"
    )
    daily_writing_texts = models.PositiveIntegerField(null=True, blank=True)
    daily_tutor_questions = models.PositiveIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["display_name"]

    def __str__(self) -> str:
        return self.display_name

    @property
    def grade(self) -> int:
        return self.classroom.grade

    @property
    def group(self) -> str:
        return self.classroom.group

    def set_pin(self, pin: str) -> None:
        self.pin_hash = make_password(pin)

    def check_pin(self, pin: str) -> bool:
        return check_password(pin, self.pin_hash)

    def has_ai_consent(self) -> bool:
        latest = self.consents.order_by("-signed_at").first()
        return bool(latest and latest.ai_allowed and not latest.revoked_at)


class Consent(models.Model):
    """Ota-ona yozma roziligi. Matn versiyasi saqlanadi (matn yurist bilan kelishiladi)."""

    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="consents")
    parent = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="consents_given")
    parent_full_name = models.CharField(max_length=150)
    parent_phone = models.CharField(max_length=20, blank=True)
    document_version = models.CharField(max_length=40)
    ai_allowed = models.BooleanField(
        default=False, help_text="Ovoz va matnni chet eldagi AI xizmatiga yuborishga ruxsat"
    )
    signed_at = models.DateTimeField(auto_now_add=True)
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-signed_at"]
