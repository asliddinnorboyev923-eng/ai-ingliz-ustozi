"""content/ YAML fayllarini bazaga yuklash. YAML — video va AI ustoz uchun yagona manba. Qayta ishlatsa bo'ladi."""

from pathlib import Path

import yaml
from django.conf import settings
from django.db import transaction

from apps.content.models import Course, Lesson, LessonSegment, Module, Topic
from apps.practice.models import Choice, Question, Quiz, SpeakingTask, WritingTask


def read_yaml(path: Path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def build_segments(scenes: list[dict]) -> list[dict]:
    """Sahna davomiyliklaridan boshlanish/tugash soniyalari (Remotion bilan bir xil hisob)."""
    t, out = 0.0, []
    for i, sc in enumerate(scenes):
        dur = float(sc.get("duration", 10))
        out.append(
            {
                "order": i,
                "kind": sc.get("kind", "board"),
                "start_seconds": t,
                "end_seconds": t + dur,
                "text_uz": sc.get("text_uz", ""),
                "text_en": sc.get("text_en", ""),
                "topic_slugs": sc.get("topics", []),
            }
        )
        t += dur
    return out


def load_topics(base: Path) -> int:
    data = read_yaml(base / "topics.yaml")
    n = 0
    for group, items in data.items():
        for t in items:
            Topic.objects.update_or_create(
                slug=t["slug"], defaults={"name": t["name"], "name_uz": t.get("name_uz", ""), "group": group}
            )
            n += 1
    return n


def load_courses(base: Path) -> int:
    for c in read_yaml(base / "courses.yaml"):
        course, _ = Course.objects.update_or_create(
            group=c["group"], defaults={"title": c["title"], "description": c.get("description", "")}
        )
        for m in c.get("modules", []):
            Module.objects.update_or_create(
                slug=m["slug"], defaults={"course": course, "title": m["title"], "order": m.get("order", 0)}
            )
    return Course.objects.count()


def _questions(quiz: Quiz, items: list[dict]) -> None:
    quiz.questions.all().delete()
    for i, q in enumerate(items):
        kind = q.get("kind", "choice")
        data = {}
        if kind == "fill":
            data = {"accepted": [str(a) for a in q.get("accepted", [])]}
        elif kind == "match":
            data = {"pairs": [{"left": str(p["left"]), "right": str(p["right"])} for p in q.get("pairs", [])]}
        question = Question.objects.create(
            quiz=quiz,
            order=i,
            kind=kind,
            prompt=str(q["prompt"]),
            prompt_uz=q.get("prompt_uz", ""),
            image_url=q.get("image_url", ""),
            data=data,
            topic_slug=q.get("topic", ""),
            explanation_uz=q.get("explanation_uz", ""),
        )
        if kind == "choice":
            for j, text in enumerate(q.get("choices", [])):
                Choice.objects.create(question=question, text=str(text), order=j, is_correct=(j == q.get("answer", 0)))


@transaction.atomic
def load_lesson(path: Path) -> Lesson:
    d = read_yaml(path)
    module = Module.objects.get(slug=d["module"])
    script = {k: d.get(k) for k in ("scenes", "dialog_cards") if d.get(k) is not None}
    segments = build_segments(d.get("scenes", []))
    defaults = {
        "module": module,
        "title": d["title"],
        "title_en": d.get("title_en", ""),
        "order": d.get("order", 0),
        "vocabulary": d.get("vocabulary", []),
        "script": script,
        "duration_seconds": int(segments[-1]["end_seconds"]) if segments else 0,
    }
    # Render qilingan video havolasi YAML'da bo'lsa yoziladi; bo'lmasa admin'da qo'yilgani saqlanadi
    if d.get("video_url"):
        defaults["video_url"] = d["video_url"]
    lesson, _ = Lesson.objects.update_or_create(slug=d["slug"], defaults=defaults)
    lesson.topics.set(Topic.objects.filter(slug__in=d.get("topics", [])))
    lesson.segments.all().delete()
    LessonSegment.objects.bulk_create([LessonSegment(lesson=lesson, **s) for s in segments])

    quiz, _ = Quiz.objects.update_or_create(
        slug=f"{lesson.slug}-quiz",
        defaults={"kind": Quiz.Kind.LESSON, "lesson": lesson, "title": f"{lesson.title}: mini test"},
    )
    _questions(quiz, d.get("quiz", []))

    lesson.speaking_tasks.all().delete()
    for i, s in enumerate(d.get("speaking", [])):
        SpeakingTask.objects.create(
            lesson=lesson,
            order=i,
            kind=s.get("kind", "repeat"),
            prompt_uz=s["prompt_uz"],
            prompt_en=s.get("prompt_en", ""),
            image_url=s.get("image_url", ""),
            expected_texts=s.get("expected", []),
            keywords=s.get("keywords", []),
            topic_slugs=s.get("topics", []),
            max_seconds=s.get("max_seconds", 30),
        )
    lesson.writing_tasks.filter(submissions__isnull=True).delete()
    for i, w in enumerate(d.get("writing", [])):
        WritingTask.objects.update_or_create(
            lesson=lesson,
            order=i,
            defaults={
                "prompt_uz": w["prompt_uz"],
                "prompt_en": w.get("prompt_en", ""),
                "min_sentences": w.get("min_sentences", 1),
                "max_sentences": w.get("max_sentences", 5),
                "topic_slugs": w.get("topics", []),
            },
        )
    return lesson


@transaction.atomic
def load_quizzes(path: Path) -> int:
    n = 0
    for q in read_yaml(path):
        module = Module.objects.filter(slug=q.get("module")).first() if q.get("module") else None
        quiz, _ = Quiz.objects.update_or_create(
            slug=q["slug"], defaults={"kind": q["kind"], "module": module, "title": q["title"]}
        )
        _questions(quiz, q["questions"])
        n += 1
    return n


@transaction.atomic
def load_exams(base: Path) -> int:
    from apps.exams.models import MockExam, MockSection, Rubric

    rubrics = base / "exams" / "rubrics.yaml"
    if rubrics.exists():
        for r in read_yaml(rubrics):
            Rubric.objects.update_or_create(
                slug=r["slug"],
                defaults={
                    "group": r["group"],
                    "skill": r["skill"],
                    "title": r["title"],
                    "criteria": r["criteria"],
                    "source_note": r.get("source_note", ""),
                },
            )
    n = 0
    for path in sorted((base / "exams").glob("*.yaml")):
        if path.name == "rubrics.yaml":
            continue
        d = read_yaml(path)
        exam, _ = MockExam.objects.update_or_create(
            slug=d["slug"], defaults={"title": d["title"], "group": d.get("group", "C")}
        )
        exam.sections.all().delete()
        for s in d["sections"]:
            quiz = None
            if s.get("questions"):
                quiz, _ = Quiz.objects.update_or_create(
                    slug=f"{exam.slug}-{s['skill']}",
                    defaults={"kind": Quiz.Kind.MODULE, "title": f"{exam.title}: {s['title']}"},
                )
                _questions(quiz, s["questions"])
            MockSection.objects.create(
                exam=exam,
                order=s.get("order", 0),
                skill=s["skill"],
                title=s["title"],
                instructions_uz=s.get("instructions_uz", ""),
                time_limit_minutes=s.get("time_limit_minutes", 30),
                passage=s.get("passage", "") or s.get("transcript", ""),
                audio_url=s.get("audio_url", ""),
                quiz=quiz,
                prompts=s.get("prompts", []),
                rubric=Rubric.objects.filter(slug=s.get("rubric")).first() if s.get("rubric") else None,
            )
        n += 1
    return n


def load_plans() -> int:
    from apps.billing.models import Plan

    plans = [
        ("individual", "Individual", 79_000, 1),
        ("oila-2", "Oila: 2 farzand", 139_000, 2),
        ("oila-3", "Oila: 3 farzand", 189_000, 3),
    ]
    for code, name, price, n in plans:
        Plan.objects.update_or_create(code=code, defaults={"name": name, "monthly_price_uzs": price, "max_students": n})
    return len(plans)


def load_all(base: Path | None = None) -> dict:
    base = Path(base or settings.CONTENT_DIR)
    out = {"topics": load_topics(base), "courses": load_courses(base), "lessons": 0, "quizzes": 0}
    for path in sorted((base / "lessons").glob("*.yaml")):
        load_lesson(path)
        out["lessons"] += 1
    for path in sorted((base / "quizzes").glob("*.yaml")):
        out["quizzes"] += load_quizzes(path)
    out["exams"] = load_exams(base)
    out["plans"] = load_plans()
    return out
