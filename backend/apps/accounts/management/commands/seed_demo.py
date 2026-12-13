"""Demo ma'lumot: 1 maktab, 1 o'qituvchi, 5-A sinf (30 o'quvchi), nazorat sinfi, rozilik. Faqat lokal sinov uchun."""

from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.accounts.models import Classroom, Consent, School, User
from apps.accounts.services import create_student
from apps.parents.models import ParentLink

NAMES = [
    "Aziz",
    "Laylo",
    "Bobur",
    "Malika",
    "Jasur",
    "Madina",
    "Sardor",
    "Nilufar",
    "Otabek",
    "Zarina",
    "Sherzod",
    "Dilnoza",
    "Javohir",
    "Sevara",
    "Akmal",
    "Gulnora",
    "Doniyor",
    "Shahzoda",
    "Islom",
    "Feruza",
    "Ulug'bek",
    "Kamola",
    "Behruz",
    "Mohira",
    "Asadbek",
    "Robiya",
    "Temur",
    "Nodira",
    "Firdavs",
    "Muslima",
]


class Command(BaseCommand):
    help = "Demo maktab, o'qituvchi va 30 o'quvchi yaratadi (PIN: 1234)."

    def add_arguments(self, parser):
        parser.add_argument("--no-content", action="store_true", help="Kontentni yuklamaslik")

    @transaction.atomic
    def handle(self, *args, **opts):
        if not opts["no_content"]:
            call_command("load_content")
        school, _ = School.objects.get_or_create(name="Demo maktab №1", defaults={"city": "Toshkent"})
        teacher, created = User.objects.get_or_create(
            username="teacher",
            defaults={
                "role": User.Role.TEACHER,
                "phone": "+998900000001",
                "first_name": "Dilfuza",
                "last_name": "Opa",
                "school": school,
            },
        )
        if created:
            teacher.set_password("teacher123")
            teacher.save()
        admin, created = User.objects.get_or_create(
            username="schooladmin",
            defaults={
                "role": User.Role.SCHOOL_ADMIN,
                "phone": "+998900000002",
                "first_name": "Maktab",
                "school": school,
            },
        )
        if created:
            admin.set_password("admin123")
            admin.save()
        classroom, _ = Classroom.objects.get_or_create(
            school=school, grade=5, letter="A", defaults={"teacher": teacher, "join_code": "DEMA5A"}
        )
        Classroom.objects.get_or_create(
            school=school,
            grade=5,
            letter="B",
            defaults={"teacher": teacher, "join_code": "NAZ5BB", "uses_platform": False},
        )
        if not classroom.students.exists():
            for i, name in enumerate(NAMES):
                s = create_student(classroom, name, "1234")
                if i < 25:  # 5 tasi rozilik bermagan — o'qituvchi panelida ko'rinadi
                    Consent.objects.create(
                        student=s,
                        parent_full_name=f"{name}ning ota-onasi",
                        document_version="draft-v1",
                        ai_allowed=True,
                    )
                ParentLink.objects.create(student=s)
        self.stdout.write(
            self.style.SUCCESS(
                "Tayyor. O'qituvchi: +998900000001 / teacher123. Maktab admini: +998900000002 / admin123. "
                f"Sinf kodi: {classroom.join_code}, o'quvchilar PIN: 1234."
            )
        )
