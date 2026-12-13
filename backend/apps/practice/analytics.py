"""O'qituvchi paneli tahlillari: zaif mavzular, faol emaslar, o'quvchi kartasi, sinov ko'rsatkichlari."""

from collections import Counter, defaultdict
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.db.models import Avg, Max, Sum
from django.utils import timezone

from apps.accounts.models import Classroom, StudentProfile
from apps.content.models import Topic
from apps.ops.models import AICall, VideoProgress
from apps.practice.models import AttemptStatus, Quiz, QuizAttempt, SpeakingAttempt, WritingSubmission
from apps.tutor.models import TutorQuestion

INACTIVE_DAYS = 3


def _topic_names() -> dict:
    return {t.slug: (t.name_uz or t.name) for t in Topic.objects.all()}


def error_topics(students, since=None) -> dict[str, dict]:
    """Mavzu → {count, students:set}. Xato manbalari: speaking, writing, test."""
    since = since or timezone.now() - timedelta(days=30)
    counts: dict[str, dict] = defaultdict(lambda: {"count": 0, "students": set()})

    def add(topic, sid):
        if topic and topic != "other":
            counts[topic]["count"] += 1
            counts[topic]["students"].add(sid)

    for a in SpeakingAttempt.objects.filter(student__in=students, created_at__gte=since, status=AttemptStatus.DONE):
        for e in a.errors:
            add(e.get("topic"), a.student_id)
    for w in WritingSubmission.objects.filter(student__in=students, created_at__gte=since, status=AttemptStatus.DONE):
        for e in w.errors:
            add(e.get("topic"), w.student_id)
    for q in QuizAttempt.objects.filter(student__in=students, created_at__gte=since):
        for item in q.answers:
            if not item.get("correct"):
                add(item.get("topic"), q.student_id)
    return counts


def weak_topics(students, top: int = 5) -> list[dict]:
    names = _topic_names()
    counts = error_topics(students)
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1]["count"], kv[0]))[:top]
    return [
        {"topic": slug, "name_uz": names.get(slug, slug), "errors": v["count"], "students": len(v["students"])}
        for slug, v in ranked
    ]


def last_activity(student: StudentProfile):
    candidates = [
        VideoProgress.objects.filter(student=student).aggregate(m=Max("updated_at"))["m"],
        student.speaking_attempts.aggregate(m=Max("created_at"))["m"],
        student.writing_submissions.aggregate(m=Max("created_at"))["m"],
        student.quiz_attempts.aggregate(m=Max("created_at"))["m"],
        student.tutor_questions.aggregate(m=Max("created_at"))["m"],
    ]
    candidates = [c for c in candidates if c]
    return max(candidates) if candidates else None


def student_row(student: StudentProfile) -> dict:
    last = last_activity(student)
    done = VideoProgress.objects.filter(student=student, completed=True).count()
    sp = student.speaking_attempts.filter(status=AttemptStatus.DONE).aggregate(a=Avg("overall"))["a"]
    wr = student.writing_submissions.filter(status=AttemptStatus.DONE).aggregate(a=Avg("overall"))["a"]
    quizzes = list(student.quiz_attempts.all()[:20])
    qavg = round(sum(q.score_10 for q in quizzes) / len(quizzes), 1) if quizzes else None
    inactive = not last or last < timezone.now() - timedelta(days=INACTIVE_DAYS)
    return {
        "id": student.pk,
        "display_name": student.display_name,
        "persona": student.persona,
        "lessons_completed": done,
        "speaking_avg": round(sp, 1) if sp is not None else None,
        "writing_avg": round(wr, 1) if wr is not None else None,
        "quiz_avg": qavg,
        "last_activity": last.isoformat() if last else None,
        "inactive": inactive,
        "has_ai_consent": student.has_ai_consent(),
    }


def classroom_overview(classroom: Classroom) -> dict:
    students = list(classroom.students.all())
    rows = [student_row(s) for s in students]
    return {
        "students": rows,
        "weak_topics": weak_topics(students),
        "inactive": [r for r in rows if r["inactive"]],
        "flagged_questions": TutorQuestion.objects.filter(student__in=students, flagged_for_admin=True).count(),
    }


def student_detail(student: StudentProfile) -> dict:
    from apps.practice.serializers import QuizAttemptSerializer, SpeakingAttemptSerializer, WritingSubmissionSerializer
    from apps.tutor import limits

    return {
        **student_row(student),
        "classroom_id": student.classroom_id,
        "weak_topics": weak_topics([student]),
        "limits": limits.status(student),
        "limit_overrides": {
            "daily_speaking_seconds": student.daily_speaking_seconds,
            "daily_writing_texts": student.daily_writing_texts,
            "daily_tutor_questions": student.daily_tutor_questions,
        },
        "speaking": SpeakingAttemptSerializer(student.speaking_attempts.all()[:15], many=True).data,
        "writing": WritingSubmissionSerializer(student.writing_submissions.all()[:15], many=True).data,
        "quizzes": QuizAttemptSerializer(student.quiz_attempts.all()[:15], many=True).data,
        "questions": list(student.tutor_questions.values("id", "question", "verdict", "answer", "created_at")[:15]),
    }


def _test_avg(students, kind: str):
    attempts = QuizAttempt.objects.filter(student__in=students, quiz__kind=kind)
    vals = [a.score_10 for a in attempts]
    return round(sum(vals) / len(vals), 2) if vals else None


def pilot_metrics(classrooms) -> dict:
    """Sinov ko'rsatkichlari: platformali va nazorat sinflari, AI va o'qituvchi bahosi farqi, xarajat."""
    out = {"classes": [], "groups": {}}
    week_ago = timezone.now() - timedelta(days=7)
    by_group = {"platform": [], "control": []}
    for c in classrooms:
        students = list(c.students.all())
        active = sum(1 for s in students if (la := last_activity(s)) and la >= week_ago)
        cost = AICall.objects.filter(student__in=students).aggregate(s=Sum("cost_usd"))["s"] or Decimal(0)
        diffs = []
        for model in (SpeakingAttempt, WritingSubmission):
            for a in model.objects.filter(student__in=students, teacher_score__isnull=False, overall__isnull=False):
                diffs.append(abs(a.teacher_score - a.overall))
        pre, post = _test_avg(students, Quiz.Kind.PRETEST), _test_avg(students, Quiz.Kind.POSTTEST)
        row = {
            "classroom_id": c.pk,
            "name": str(c),
            "uses_platform": c.uses_platform,
            "students": len(students),
            "weekly_active_percent": round(100 * active / len(students), 1) if students else 0,
            "pretest_avg": pre,
            "posttest_avg": post,
            "growth": round(post - pre, 2) if pre is not None and post is not None else None,
            "ai_teacher_mean_abs_diff": round(sum(diffs) / len(diffs), 2) if diffs else None,
            "reviewed_attempts": len(diffs),
            "ai_cost_usd": float(cost),
            "ai_cost_per_student_uzs": round(float(cost) * settings.USD_TO_UZS / len(students)) if students else 0,
        }
        out["classes"].append(row)
        by_group["platform" if c.uses_platform else "control"].append(row)
    for key, rows in by_group.items():
        growths = [r["growth"] for r in rows if r["growth"] is not None]
        out["groups"][key] = {
            "classes": len(rows),
            "avg_growth": round(sum(growths) / len(growths), 2) if growths else None,
        }
    return out


def daily_costs(day) -> list[dict]:
    """Bir kunlik AI xarajati o'quvchi bo'yicha (so'mda)."""
    rows = (
        AICall.objects.filter(created_at__date=day, student__isnull=False)
        .values("student_id", "student__display_name")
        .annotate(usd=Sum("cost_usd"))
    )
    out = []
    for r in rows:
        uzs = float(r["usd"] or 0) * settings.USD_TO_UZS
        out.append({"student_id": r["student_id"], "name": r["student__display_name"], "uzs": round(uzs)})
    return sorted(out, key=lambda r: -r["uzs"])


def top_errors(students, limit: int = 10) -> list[tuple[str, int]]:
    c = Counter()
    for w in WritingSubmission.objects.filter(student__in=students, status=AttemptStatus.DONE):
        for e in w.errors:
            c[f"{e.get('original')} → {e.get('correction')}"] += 1
    return c.most_common(limit)
