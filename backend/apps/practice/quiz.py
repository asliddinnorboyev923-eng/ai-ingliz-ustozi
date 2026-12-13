"""Test savollarini tekshirish (AI'siz, aniq javoblar)."""

import re

from apps.practice.models import Question, Quiz, QuizAttempt


def _norm(s: str) -> str:
    s = (s or "").strip().lower().replace("’", "'")
    return re.sub(r"\s+", " ", s).strip(" .!?")


def check_answer(q: Question, answer) -> bool:
    if q.kind == Question.Kind.CHOICE:
        try:
            choice_id = int(answer)
        except (TypeError, ValueError):
            return False
        return q.choices.filter(pk=choice_id, is_correct=True).exists()
    if q.kind == Question.Kind.FILL:
        accepted = {_norm(a) for a in q.data.get("accepted", [])}
        return _norm(str(answer)) in accepted
    if q.kind == Question.Kind.MATCH:
        if not isinstance(answer, dict):
            return False
        pairs = {p["left"]: p["right"] for p in q.data.get("pairs", [])}
        return bool(pairs) and all(_norm(str(answer.get(k, ""))) == _norm(v) for k, v in pairs.items())
    return False


def correct_answer(q: Question):
    if q.kind == Question.Kind.CHOICE:
        c = q.choices.filter(is_correct=True).first()
        return c.text if c else None
    if q.kind == Question.Kind.FILL:
        return (q.data.get("accepted") or [None])[0]
    return {p["left"]: p["right"] for p in q.data.get("pairs", [])}


def grade(student, quiz: Quiz, answers: dict) -> QuizAttempt:
    """answers: {"<question_id>": answer}."""
    items, score = [], 0
    questions = list(quiz.questions.prefetch_related("choices"))
    for q in questions:
        given = answers.get(str(q.pk), answers.get(q.pk))
        ok = check_answer(q, given)
        score += int(ok)
        items.append(
            {
                "question": q.pk,
                "answer": given,
                "correct": ok,
                "topic": q.topic_slug,
                "correct_answer": None if ok else correct_answer(q),
                "explanation_uz": "" if ok else q.explanation_uz,
            }
        )
    return QuizAttempt.objects.create(student=student, quiz=quiz, score=score, max_score=len(questions), answers=items)
