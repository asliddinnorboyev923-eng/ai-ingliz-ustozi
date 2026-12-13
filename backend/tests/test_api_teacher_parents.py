import datetime

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import Classroom, School, User
from apps.accounts.services import create_student
from apps.parents import telegram
from apps.parents.models import ParentLink, WeeklyReport
from apps.parents.tasks import send_report_for
from apps.practice.models import WritingSubmission, WritingTask

pytestmark = pytest.mark.django_db


def _writing(student_client, text="I is Aziz. He are tall."):
    task = WritingTask.objects.get(lesson__slug="a-02")
    return student_client.post(f"/api/writing/tasks/{task.pk}/submit", {"text": text}, format="json").json()["id"]


def test_teacher_overview_weak_topics(teacher_client, classroom, student, student_client):
    _writing(student_client)
    r = teacher_client.get(f"/api/teacher/classes/{classroom.pk}")
    assert r.status_code == 200
    data = r.json()
    assert data["weak_topics"][0]["topic"] == "to-be"
    row = data["students"][0]
    assert row["writing_avg"] is not None and row["inactive"] is False


def test_inactive_student_listed(teacher_client, classroom, student):
    data = teacher_client.get(f"/api/teacher/classes/{classroom.pk}").json()
    assert [r["id"] for r in data["inactive"]] == [student.pk]


def test_teacher_cannot_see_other_class(teacher_client):
    other_school = School.objects.create(name="Boshqa")
    other = Classroom.objects.create(school=other_school, grade=6)
    assert teacher_client.get(f"/api/teacher/classes/{other.pk}").status_code == 404
    s = create_student(other, "Begona", "1234")
    assert teacher_client.get(f"/api/teacher/students/{s.pk}").status_code == 404


def test_student_cannot_use_teacher_api(student_client, classroom):
    assert student_client.get(f"/api/teacher/classes/{classroom.pk}").status_code == 403


def test_review_override_and_pilot_metrics(teacher_client, classroom, student, student_client):
    sub_id = _writing(student_client)
    r = teacher_client.post(
        f"/api/teacher/review/writing/{sub_id}", {"teacher_score": 7, "teacher_comment": "ok"}, format="json"
    )
    assert r.status_code == 200
    sub = WritingSubmission.objects.get(pk=sub_id)
    assert sub.teacher_score == 7 and sub.reviewed_by is not None
    assert (
        teacher_client.post(f"/api/teacher/review/writing/{sub_id}", {"teacher_score": 11}, format="json").status_code
        == 400
    )
    m = teacher_client.get("/api/teacher/pilot-metrics").json()
    row = m["classes"][0]
    assert row["reviewed_attempts"] == 1 and row["ai_teacher_mean_abs_diff"] == abs(7 - sub.overall)


def test_limit_override(teacher_client, student):
    r = teacher_client.patch(f"/api/teacher/students/{student.pk}", {"daily_writing_texts": 5}, format="json")
    assert r.json()["limits"]["writing"]["limit"] == 5
    r = teacher_client.patch(f"/api/teacher/students/{student.pk}", {"daily_writing_texts": None}, format="json")
    assert r.json()["limits"]["writing"]["limit"] == 3


def test_add_student_and_cards(teacher_client, classroom):
    r = teacher_client.post(
        f"/api/teacher/classes/{classroom.pk}/students", {"display_name": "Yangi", "pin": "4321"}, format="json"
    )
    assert r.status_code == 201
    cards = teacher_client.post(f"/api/teacher/classes/{classroom.pk}/login-cards", {}, format="json").json()["cards"]
    card = next(c for c in cards if c["display_name"] == "Yangi")
    login = APIClient().post(
        "/api/auth/student/login",
        {"join_code": classroom.join_code, "student_id": card["student_id"], "pin": card["pin"]},
        format="json",
    )
    assert login.status_code == 200


def test_class_mode_and_qr(teacher_client, classroom):
    r = teacher_client.get(f"/api/teacher/classes/{classroom.pk}/class-mode?lesson=a-01").json()
    assert classroom.join_code in r["join_url"] and r["lesson"]["dialog_cards"]
    assert any(item["slug"] == "a-01" for item in r["lessons"])
    qr = teacher_client.get(f"/api/teacher/classes/{classroom.pk}/qr.svg")
    assert qr.status_code == 200 and b"<svg" in qr.content


def test_consent_flow(teacher_client, classroom):
    s = create_student(classroom, "Laylo Aliyeva", "1234")
    link = teacher_client.post(f"/api/teacher/students/{s.pk}/parent-link").json()
    c = APIClient()
    page = c.get(f"/api/consent/{link['code']}").json()
    assert page["student_first_name"] == "Laylo" and "Ota-ona roziligi" in page["text"]
    assert (
        c.post(
            f"/api/consent/{link['code']}", {"parent_full_name": "Ali Aliyev", "ai_allowed": True}, format="json"
        ).status_code
        == 400
    )  # confirm_read yo'q
    r = c.post(
        f"/api/consent/{link['code']}",
        {"parent_full_name": "Ali Aliyev", "ai_allowed": True, "confirm_read": True},
        format="json",
    )
    assert r.status_code == 201
    s.refresh_from_db()
    assert s.has_ai_consent()
    c.post(
        f"/api/consent/{link['code']}",
        {"parent_full_name": "Ali Aliyev", "ai_allowed": False, "confirm_read": True},
        format="json",
    )
    assert not s.has_ai_consent()


def test_telegram_link_and_weekly_report(settings, student, student_client):
    telegram.SENT.clear()
    link = ParentLink.objects.create(student=student)
    c = APIClient()
    assert c.post("/api/telegram/webhook/wrong", {}, format="json").status_code == 403
    c.post(
        f"/api/telegram/webhook/{settings.TELEGRAM_WEBHOOK_SECRET}",
        {"message": {"text": f"/start {link.code}", "chat": {"id": 555}}},
        format="json",
    )
    link.refresh_from_db()
    assert link.telegram_chat_id == "555" and "Aziz" in telegram.SENT[-1]["text"]
    _writing(student_client)
    report = send_report_for(student)
    assert report.status == WeeklyReport.Status.SENT
    assert "Yozma ishlar: 1 ta" in telegram.SENT[-1]["text"]
    assert send_report_for(student).status == WeeklyReport.Status.SENT  # qayta yuborilmaydi
    assert len([m for m in telegram.SENT if m["text"].startswith("📚")]) == 1


def test_report_skipped_without_link(student):
    r = send_report_for(student, today=datetime.date(2026, 12, 13))
    assert r.status == WeeklyReport.Status.SKIPPED and "mashg'ulot bo'lmadi" in r.text


def test_school_admin(school, classroom, student):
    admin = User.objects.create(username="adm", role=User.Role.SCHOOL_ADMIN, school=school)
    c = APIClient()
    c.force_authenticate(admin)
    data = c.get("/api/school/overview").json()
    assert data["classrooms"][0]["consent_percent"] == 100.0
    r = c.post("/api/school/classrooms", {"grade": 7, "letter": "B"}, format="json")
    assert r.status_code == 201 and r.json()["group"] == "B"
    r = c.patch(f"/api/school/classrooms/{classroom.pk}", {"uses_platform": False}, format="json")
    assert r.json()["uses_platform"] is False
