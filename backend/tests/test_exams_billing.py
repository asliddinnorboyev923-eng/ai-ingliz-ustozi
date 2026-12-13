import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from apps.accounts.models import Classroom, Consent
from apps.accounts.services import create_student
from apps.billing import services
from apps.billing.models import Plan, Subscription
from apps.parents.models import ParentLink

pytestmark = pytest.mark.django_db


@pytest.fixture
def senior_client(school):
    c11 = Classroom.objects.create(school=school, grade=11)
    s = create_student(c11, "Sardor", "1234")
    Consent.objects.create(student=s, parent_full_name="Ota", document_version="draft-v1", ai_allowed=True)
    c = APIClient()
    c.force_authenticate(s.user)
    return c


def test_mock_exam_full_flow(senior_client, wav):
    exams = senior_client.get("/api/exams").json()
    assert exams[0]["slug"] == "c-mock-01"
    started = senior_client.post("/api/exams/c-mock-01/start").json()
    aid = started["attempt_id"]
    by_skill = {s["skill"]: s for s in started["sections"]}
    reading = by_skill["reading"]
    answers = {str(q["id"]): q["choices"][0]["id"] if q["choices"] else "30" for q in reading["quiz"]["questions"]}
    r = senior_client.post(f"/api/exams/attempts/{aid}/sections/{reading['id']}", {"answers": answers}, format="json")
    assert r.json()["score_10"] == 10.0
    assert (
        senior_client.post(
            f"/api/exams/attempts/{aid}/sections/{reading['id']}", {"answers": answers}, format="json"
        ).status_code
        == 409
    )
    listening = by_skill["listening"]
    senior_client.post(f"/api/exams/attempts/{aid}/sections/{listening['id']}", {"answers": {}}, format="json")
    essay = (
        "In my opinion, children should start learning languages early. Moreover, young learners remember "
        "words easily. However, some people think it is too much. To sum up, I believe early start is better."
    )
    r = senior_client.post(
        f"/api/exams/attempts/{aid}/sections/{by_skill['writing']['id']}", {"text": essay}, format="json"
    )
    assert r.status_code == 202
    audio = SimpleUploadedFile(
        "s.wav", wav(3, "My teacher was very kind and she helped me a lot"), content_type="audio/wav"
    )
    r = senior_client.post(
        f"/api/exams/attempts/{aid}/sections/{by_skill['speaking']['id']}", {"audio": audio}, format="multipart"
    )
    assert r.status_code == 202
    detail = senior_client.get(f"/api/exams/attempts/{aid}").json()
    assert detail["finished_at"] and detail["summary"]["overall_10"] is not None
    writing = next(s for s in detail["sections"] if s["skill"] == "writing")
    assert set(writing["scores"]) == {"task", "coherence", "vocabulary", "grammar"}


def test_young_student_cannot_see_mock(student_client):
    assert student_client.get("/api/exams").json() == []
    assert student_client.post("/api/exams/c-mock-01/start").status_code == 404


def test_quote_bonus():
    plan = Plan.objects.get(code="individual")
    assert services.quote(plan, 3).amount_uzs == 237_000 and services.quote(plan, 3).bonus_months == 0
    q = services.quote(plan, 9)
    assert q.bonus_months == 1 and q.amount_uzs == 711_000
    with pytest.raises(ValueError):
        services.quote(plan, 13)


def test_checkout_and_fake_payment(student, classroom):
    sister = create_student(classroom, "Malika", "1234")
    codes = [ParentLink.objects.create(student=s).code for s in (student, sister)]
    c = APIClient()
    assert (
        c.post("/api/billing/checkout", {"plan": "individual", "months": 1, "codes": codes}, format="json").status_code
        == 400
    )  # 1 o'quvchilik paket
    r = c.post("/api/billing/checkout", {"plan": "oila-2", "months": 9, "codes": codes}, format="json")
    assert r.status_code == 201 and r.json()["amount_uzs"] == 139_000 * 9
    pid = r.json()["payment_id"]
    assert c.get(f"/api/billing/fake/{pid}").json()["bonus_months"] == 1
    paid = c.post(f"/api/billing/fake/{pid}").json()
    assert paid["subscription"]["status"] == "active"
    sub = Subscription.objects.get()
    assert (sub.ends_on - sub.starts_on).days == 300 and sub.students.count() == 2
