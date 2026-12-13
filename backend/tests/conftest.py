import io
import wave

import pytest
from django.core.cache import cache
from django.core.management import call_command
from rest_framework.test import APIClient

from ai import registry
from apps.accounts.models import Classroom, Consent, School, User
from apps.accounts.services import create_student


@pytest.fixture(scope="session")
def django_db_setup(django_db_setup, django_db_blocker):
    with django_db_blocker.unblock():
        call_command("load_content", verbosity=0)


@pytest.fixture(autouse=True)
def _test_settings(settings, tmp_path):
    settings.CELERY_TASK_ALWAYS_EAGER = True
    settings.MEDIA_ROOT = tmp_path / "media"
    settings.LLM_PROVIDER = settings.STT_PROVIDER = settings.TTS_PROVIDER = "fake"
    settings.TELEGRAM_PROVIDER = "fake"
    settings.PAYMENT_PROVIDER = "fake"
    from config.celery import app

    app.conf.task_always_eager = True
    app.conf.task_eager_propagates = True
    registry.reset_cache()
    cache.clear()
    yield
    registry.reset_cache()


@pytest.fixture
def school(db):
    return School.objects.create(name="Test maktab")


@pytest.fixture
def teacher(school):
    u = User.objects.create(
        username="t1", role=User.Role.TEACHER, phone="+998901112233", school=school, first_name="Ustoz"
    )
    u.set_password("secret123")
    u.save()
    return u


@pytest.fixture
def classroom(school, teacher):
    return Classroom.objects.create(school=school, grade=5, letter="A", teacher=teacher)


@pytest.fixture
def student(classroom):
    s = create_student(classroom, "Aziz Karimov", "1234")
    Consent.objects.create(student=s, parent_full_name="Karim Karimov", document_version="draft-v1", ai_allowed=True)
    return s


@pytest.fixture
def student_client(student):
    c = APIClient()
    c.force_authenticate(student.user)
    return c


@pytest.fixture
def teacher_client(teacher):
    c = APIClient()
    c.force_authenticate(teacher)
    return c


def make_wav(seconds: float = 2.0, text: str | None = None) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(8000)
        w.writeframes(b"\x00\x00" * int(8000 * seconds))
    data = buf.getvalue()
    return (f"TEXT:{text}\n".encode() + data) if text is not None else data


@pytest.fixture
def wav():
    return make_wav
