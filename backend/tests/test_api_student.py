import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from apps.content.models import Lesson
from apps.ops.models import AICall
from apps.practice.models import SpeakingTask, WritingTask

pytestmark = pytest.mark.django_db


def test_student_login_flow(student, classroom):
    c = APIClient()
    r = c.get(f"/api/classrooms/{classroom.join_code}/students")
    assert r.status_code == 200 and r.json()["students"][0]["display_name"] == "Aziz Karimov"
    r = c.post(
        "/api/auth/student/login",
        {"join_code": classroom.join_code, "student_id": student.pk, "pin": "0000"},
        format="json",
    )
    assert r.status_code == 400
    r = c.post(
        "/api/auth/student/login",
        {"join_code": classroom.join_code, "student_id": student.pk, "pin": "1234"},
        format="json",
    )
    assert r.status_code == 200
    token = r.json()["token"]
    c.credentials(HTTP_AUTHORIZATION=f"Token {token}")
    me = c.get("/api/auth/me").json()
    assert me["student"]["group"] == "A" and me["limits"]["writing"]["limit"] == 3


def test_teacher_login(teacher):
    c = APIClient()
    assert (
        c.post("/api/auth/teacher/login", {"phone": "+998901112233", "password": "bad"}, format="json").status_code
        == 400
    )
    r = c.post("/api/auth/teacher/login", {"phone": "+998901112233", "password": "secret123"}, format="json")
    assert r.status_code == 200 and r.json()["user"]["role"] == "teacher"


def test_lessons_only_own_group(student_client):
    r = student_client.get("/api/lessons")
    slugs = [x["slug"] for x in r.json()]
    assert slugs[:8] == [f"a-0{i}" for i in range(1, 9)]
    assert "b-01" not in slugs
    assert student_client.get("/api/lessons/b-01").status_code == 404
    d = student_client.get("/api/lessons/a-01").json()
    assert d["segments"] and d["quizzes"][0]["questions"]
    # to'g'ri javob o'quvchiga yuborilmaydi
    assert "is_correct" not in str(d["quizzes"])


def test_progress(student_client):
    r = student_client.post("/api/lessons/a-01/progress", {"last_second": 100, "watched_percent": 95}, format="json")
    assert r.json()["completed"] is True
    r = student_client.post("/api/lessons/a-01/progress", {"last_second": 10, "watched_percent": 20}, format="json")
    assert r.json()["watched_percent"] == 95


def test_quiz_submit_grades(student_client):
    lesson = Lesson.objects.get(slug="a-01")
    quiz = lesson.quizzes.first()
    answers = {}
    for q in quiz.questions.all():
        if q.kind == "choice":
            answers[str(q.pk)] = q.choices.get(is_correct=True).pk
        elif q.kind == "fill":
            answers[str(q.pk)] = q.data["accepted"][0].upper() + " "
        else:
            answers[str(q.pk)] = {p["left"]: p["right"] for p in q.data["pairs"]}
    r = student_client.post(f"/api/quizzes/{quiz.slug}/submit", {"answers": answers}, format="json")
    assert r.status_code == 201 and r.json()["score"] == r.json()["max_score"] == 5
    r = student_client.post(f"/api/quizzes/{quiz.slug}/submit", {"answers": {}}, format="json")
    assert r.json()["score"] == 0 and r.json()["answers"][0]["explanation_uz"]


def test_speaking_pipeline(student_client, wav):
    task = SpeakingTask.objects.filter(lesson__slug="a-01", kind="repeat").first()
    audio = SimpleUploadedFile("a.wav", wav(2.0, "Hello nice to meet you"), content_type="audio/wav")
    r = student_client.post(
        f"/api/speaking/tasks/{task.pk}/submit", {"audio": audio, "duration_seconds": 2}, format="multipart"
    )
    assert r.status_code == 202, r.content
    detail = student_client.get(f"/api/speaking/attempts/{r.json()['id']}").json()
    assert detail["status"] == "done", detail
    assert detail["overall"] >= 8 and detail["feedback_text"] and detail["feedback_audio_url"]
    assert AICall.objects.filter(kind="stt").exists() and AICall.objects.filter(kind="tts").exists()
    limits = student_client.get("/api/me/limits").json()
    assert limits["speaking"]["used_seconds"] >= 2


def test_speaking_rejects_long_recording(student_client, wav):
    task = SpeakingTask.objects.filter(lesson__slug="a-01").first()
    audio = SimpleUploadedFile("a.wav", wav(1.0), content_type="audio/wav")
    r = student_client.post(
        f"/api/speaking/tasks/{task.pk}/submit", {"audio": audio, "duration_seconds": 45}, format="multipart"
    )
    assert r.status_code == 400


def test_speaking_limit(student, student_client, wav):
    student.daily_speaking_seconds = 1
    student.save()
    task = SpeakingTask.objects.filter(lesson__slug="a-01").first()
    for expected in (202, 429):
        audio = SimpleUploadedFile("a.wav", wav(2.0, "Hello"), content_type="audio/wav")
        r = student_client.post(
            f"/api/speaking/tasks/{task.pk}/submit", {"audio": audio, "duration_seconds": 2}, format="multipart"
        )
        assert r.status_code == expected
    assert r.json()["code"] == "limit_reached" and r.json()["detail"]


def test_writing_pipeline_and_limit(student_client):
    task = WritingTask.objects.get(lesson__slug="a-02")
    r = student_client.post(
        f"/api/writing/tasks/{task.pk}/submit",
        {"text": "I is Aziz. He are my friend. i am from Tashkent"},
        format="json",
    )
    assert r.status_code == 202
    sub = student_client.get(f"/api/writing/submissions/{r.json()['id']}").json()
    assert sub["status"] == "done"
    originals = {e["original"] for e in sub["errors"]}
    assert "I is" in originals
    err = next(e for e in sub["errors"] if e["original"] == "I is")
    assert sub["text"][err["start"] : err["end"]] == "I is"
    assert sub["corrected_text"].startswith("I am Aziz.")
    for _ in range(2):
        assert (
            student_client.post(
                f"/api/writing/tasks/{task.pk}/submit", {"text": "I am Aziz."}, format="json"
            ).status_code
            == 202
        )
    r = student_client.post(f"/api/writing/tasks/{task.pk}/submit", {"text": "I am Aziz."}, format="json")
    assert r.status_code == 429


def test_consent_required(classroom):
    from apps.accounts.services import create_student

    s = create_student(classroom, "Laylo", "1111")
    c = APIClient()
    c.force_authenticate(s.user)
    task = WritingTask.objects.get(lesson__slug="a-02")
    r = c.post(f"/api/writing/tasks/{task.pk}/submit", {"text": "I am Laylo."}, format="json")
    assert r.status_code == 403 and r.json()["code"] == "consent_required"
    r = c.post("/api/lessons/a-01/ask", {"question": "Hello nima degani?"}, format="json")
    assert r.status_code == 403


def test_tutor_ask_scope(student_client):
    r = student_client.post(
        "/api/lessons/a-01/ask", {"question": "Good morning qachon ishlatiladi?", "video_second": 10}, format="json"
    )
    assert r.status_code == 201 and r.json()["verdict"] == "in_scope" and r.json()["answer"]
    r = student_client.post("/api/lessons/a-01/ask", {"question": "Futbolda kim yutadi?"}, format="json")
    assert r.json()["verdict"] == "out_of_scope" and not r.json()["allowed"]
    r = student_client.post("/api/lessons/a-01/ask", {"question": "how to get a gun"}, format="json")
    assert r.json()["verdict"] == "inappropriate"
    r = student_client.post("/api/lessons/a-01/ask", {"question": "x" * 400}, format="json")
    assert r.status_code == 400


def test_tutor_question_limit(student, student_client):
    student.daily_tutor_questions = 1
    student.save()
    assert student_client.post("/api/lessons/a-01/ask", {"question": "hello?"}, format="json").status_code == 201
    assert student_client.post("/api/lessons/a-01/ask", {"question": "hello?"}, format="json").status_code == 429


def test_persona_change(student_client):
    r = student_client.post("/api/me/persona", {"persona": "sarguzashtchi"}, format="json")
    assert r.json()["persona"] == "sarguzashtchi"
    assert student_client.post("/api/me/persona", {"persona": "robot"}, format="json").status_code == 400


def test_pii_not_sent_to_ai(student_client, monkeypatch):
    seen = []
    from ai.providers.fake import FakeLLM

    orig = FakeLLM.complete_json

    def spy(self, **kw):
        seen.append(kw["user"])
        return orig(self, **kw)

    monkeypatch.setattr(FakeLLM, "complete_json", spy)
    task = WritingTask.objects.get(lesson__slug="a-02")
    student_client.post(
        f"/api/writing/tasks/{task.pk}/submit", {"text": "I am Aziz. My phone is +998 90 123 45 67."}, format="json"
    )
    joined = " ".join(seen)
    assert "Aziz" not in joined and "123 45 67" not in joined and "[NAME]" in joined
