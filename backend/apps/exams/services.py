"""Mock imtihon bo'limlarini baholash."""

import logging

from django.utils import timezone

from apps.exams.models import MockSectionResult, Skill
from apps.ops import services as ai
from apps.practice import pipeline
from apps.practice.models import AttemptStatus
from apps.practice.quiz import check_answer

log = logging.getLogger(__name__)


def grade_objective(result: MockSectionResult, answers: dict) -> MockSectionResult:
    quiz = result.section.quiz
    items, score = [], 0
    questions = list(quiz.questions.prefetch_related("choices")) if quiz else []
    for q in questions:
        given = answers.get(str(q.pk))
        ok = check_answer(q, given)
        score += int(ok)
        items.append({"question": q.pk, "answer": given, "correct": ok})
    result.answers = items
    result.scores = {"correct": score, "total": len(questions)}
    result.score_10 = round(10 * score / len(questions), 1) if questions else 0.0
    result.status = AttemptStatus.DONE
    result.save()
    return result


def evaluate_open(result: MockSectionResult) -> MockSectionResult:
    student = result.attempt.student
    section = result.section
    ref = f"mock:{result.pk}"
    result.status = AttemptStatus.PROCESSING
    result.save(update_fields=["status"])
    try:
        text = result.text
        if section.skill == Skill.SPEAKING:
            result.audio.open("rb")
            audio = result.audio.read()
            result.audio.close()
            stt = ai.transcribe(
                audio=audio, filename=result.audio.name.rsplit("/", 1)[-1], hint_words=[], student=student, ref=ref
            )
            text = result.transcript = stt.text
        evaluation = pipeline.score_open(
            text=text, group=section.exam.group, skill=section.skill, student=student, ref=ref, rubric=section.rubric
        )
        result.scores = evaluation["scores"]
        result.score_10 = evaluation["overall"]
        result.feedback_uz = evaluation.get("summary_uz", "")
        result.answers = evaluation["errors"]
        result.status = AttemptStatus.DONE
    except Exception as exc:
        log.exception("Mock baholash xatosi %s", ref)
        result.status = AttemptStatus.FAILED
        result.error_message = str(exc)[:1000]
    result.save()
    attempt = result.attempt
    total = attempt.exam.sections.count()
    if attempt.section_results.filter(status=AttemptStatus.DONE).count() == total and not attempt.finished_at:
        attempt.finished_at = timezone.now()
        attempt.save(update_fields=["finished_at"])
    return result
