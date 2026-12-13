"""Haftalik hisobot: statistika + shablon matn (AI chaqirilmaydi, pul ketmaydi)."""

from datetime import datetime, time, timedelta

from django.db.models import Avg

from apps.ops.models import VideoProgress
from apps.practice.analytics import weak_topics
from apps.practice.models import AttemptStatus
from apps.tutor.limits import TASHKENT, tashkent_today


def week_bounds(today=None):
    today = today or tashkent_today()
    start = today - timedelta(days=today.weekday())  # dushanba
    begin = datetime.combine(start, time.min, tzinfo=TASHKENT)
    return start, begin, begin + timedelta(days=7)


def build_stats(student, today=None) -> dict:
    start, begin, end = week_bounds(today)
    rng = {"created_at__gte": begin, "created_at__lt": end}
    sp = student.speaking_attempts.filter(status=AttemptStatus.DONE, **rng)
    wr = student.writing_submissions.filter(status=AttemptStatus.DONE, **rng)
    quizzes = list(student.quiz_attempts.filter(**rng))
    lessons = VideoProgress.objects.filter(student=student, completed=True, updated_at__gte=begin, updated_at__lt=end)
    sp_avg = sp.aggregate(a=Avg("overall"))["a"]
    wr_avg = wr.aggregate(a=Avg("overall"))["a"]
    return {
        "week_start": start.isoformat(),
        "lessons_completed": lessons.count(),
        "lesson_titles": list(lessons.values_list("lesson__title", flat=True)),
        "speaking_count": sp.count(),
        "speaking_minutes": round(sum(a.duration_seconds for a in sp) / 60, 1),
        "speaking_avg": round(sp_avg, 1) if sp_avg is not None else None,
        "writing_count": wr.count(),
        "writing_avg": round(wr_avg, 1) if wr_avg is not None else None,
        "quiz_avg": round(sum(q.score_10 for q in quizzes) / len(quizzes), 1) if quizzes else None,
        "weak_topics": [t["name_uz"] for t in weak_topics([student], top=2)],
    }


def render_text(student, stats: dict) -> str:
    name = student.display_name.split()[0]
    lines = [f"📚 {name}ning haftalik natijalari ({stats['week_start']} haftasi)", ""]
    if not (stats["lessons_completed"] or stats["speaking_count"] or stats["writing_count"]):
        lines.append("Bu hafta platformada mashg'ulot bo'lmadi. Farzandingizni bitta qisqa darsga undab ko'ring.")
        return "\n".join(lines)
    lines.append(f"• Ko'rilgan darslar: {stats['lessons_completed']}")
    if stats["lesson_titles"]:
        lines.append("  " + ", ".join(stats["lesson_titles"][:4]))
    if stats["speaking_count"]:
        lines.append(
            f"• Gapirish mashqlari: {stats['speaking_count']} ta, {stats['speaking_minutes']} daqiqa, "
            f"o'rtacha {stats['speaking_avg']}/10"
        )
    if stats["writing_count"]:
        lines.append(f"• Yozma ishlar: {stats['writing_count']} ta, o'rtacha {stats['writing_avg']}/10")
    if stats["quiz_avg"] is not None:
        lines.append(f"• Testlar: o'rtacha {stats['quiz_avg']}/10")
    if stats["weak_topics"]:
        lines += ["", "Ko'proq mashq qilish kerak: " + ", ".join(stats["weak_topics"])]
    return "\n".join(lines)
