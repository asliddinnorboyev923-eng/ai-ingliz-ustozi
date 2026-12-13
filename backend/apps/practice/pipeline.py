"""AI ustoz pipeline: neytral baho → xarakter javobi → ovoz.

Asosiy dizayn qarori: baho bir marta neytral hisoblanadi (xarakterga bog'liq emas),
keyin xarakter uslubida qayta yoziladi. Shuning uchun 4 xarakterda ham ball bir xil.
"""

import json
import logging

from django.conf import settings
from django.utils import timezone

from ai import rules
from ai.privacy import redact_pii, redact_with_map, restore_pii
from ai.prompts import load_prompt, persona_prompt
from apps.accounts.models import Group
from apps.ops import services
from apps.practice import scoring
from apps.practice.models import AttemptStatus, SpeakingAttempt, SpeakingTask, WritingSubmission
from apps.tutor import limits

log = logging.getLogger(__name__)

LEVELS = {Group.A: "A0–A2, grades 4–6", Group.B: "A2–B1, grades 7–9", Group.C: "B1–B2, grades 10–11"}

ERROR_ITEM = {
    "type": "object",
    "properties": {
        "original": {"type": "string"},
        "correction": {"type": "string"},
        "type": {"type": "string"},
        "topic": {"type": "string"},
        "explanation_uz": {"type": "string"},
    },
    "required": ["original", "correction", "type", "topic", "explanation_uz"],
    "additionalProperties": False,
}


def _scores_schema(keys: list[str]) -> dict:
    return {
        "type": "object",
        "properties": {k: {"type": "integer"} for k in keys},
        "required": keys,
        "additionalProperties": False,
    }


PERSONA_SCHEMA = {
    "type": "object",
    "properties": {"text": {"type": "string"}, "example_en": {"type": "string"}},
    "required": ["text", "example_en"],
    "additionalProperties": False,
}

WRITING_CRITERIA = ["grammar", "mechanics", "task"]


# --- Xarakter javobi -------------------------------------------------------
def persona_reply(*, persona: str, evaluation: dict, student=None, ref: str = "") -> dict:
    """evaluation: {"overall", "scores", "errors", "kind"?, "expected_text"?}. Ballga tegmaydi."""
    system = load_prompt("persona_reply").format(persona=persona_prompt(persona))
    payload = {
        "persona": persona,
        "kind": evaluation.get("kind", "feedback"),
        "overall": evaluation.get("overall"),
        "scores": evaluation.get("scores", {}),
        "errors": (evaluation.get("errors") or [])[:3],
        "expected_text": evaluation.get("expected_text", ""),
    }
    result = services.llm_json(
        task="persona_reply",
        system=system,
        user=json.dumps(payload, ensure_ascii=False),
        schema=PERSONA_SCHEMA,
        student=student,
        ref=ref,
        max_tokens=400,
    )
    data = result.data
    if persona != "hazilkash":
        data["text"] = strip_emoji(data.get("text", ""))
    return data


def limit_message(persona: str, student=None) -> str:
    return persona_reply(persona=persona, evaluation={"kind": "limit"}, student=student, ref="limit")["text"]


def strip_emoji(text: str) -> str:
    return "".join(ch for ch in text if not (0x1F000 <= ord(ch) <= 0x1FFFF or 0x2600 <= ord(ch) <= 0x27BF)).strip()


# --- Speaking --------------------------------------------------------------
def evaluate_speaking(attempt: SpeakingAttempt) -> SpeakingAttempt:
    attempt.status = AttemptStatus.PROCESSING
    attempt.save(update_fields=["status"])
    student = attempt.student
    task: SpeakingTask = attempt.task
    ref = f"speaking:{attempt.pk}"
    try:
        attempt.audio.open("rb")
        audio = attempt.audio.read()
        attempt.audio.close()
        hint = list(task.keywords) or (task.expected_texts[:1] if task.expected_texts else [])
        stt = services.transcribe(
            audio=audio, filename=attempt.audio.name.rsplit("/", 1)[-1], hint_words=hint, student=student, ref=ref
        )
        attempt.transcript = stt.text
        if stt.seconds and not attempt.duration_seconds:
            attempt.duration_seconds = stt.seconds

        if task.expected_texts:
            evaluation = scoring.score_expected(stt.text, task.expected_texts, attempt.duration_seconds)
        else:
            evaluation = score_open(text=stt.text, group=student.group, skill="speaking", student=student, ref=ref)

        attempt.scores = evaluation["scores"]
        attempt.overall = evaluation["overall"]
        attempt.errors = evaluation["errors"]
        attempt.topic_slugs = sorted(
            set(task.topic_slugs) | {e.get("topic") for e in evaluation["errors"] if e.get("topic")}
        )
        reply = persona_reply(persona=attempt.persona, evaluation=evaluation, student=student, ref=ref)
        attempt.feedback_text = reply["text"]
        try:
            entry = services.synthesize(
                text=reply["text"], voice=settings.TTS_VOICES.get(attempt.persona, "alloy"), student=student, ref=ref
            )
            attempt.feedback_audio.name = entry.audio.name
        except Exception as exc:
            log.warning("TTS ishlamadi (%s): %s", ref, exc)
        attempt.status = AttemptStatus.DONE
    except Exception as exc:
        log.exception("Speaking baholashda xato %s", ref)
        attempt.status = AttemptStatus.FAILED
        attempt.error_message = str(exc)[:1000]
    attempt.finished_at = timezone.now()
    attempt.save()
    if attempt.status == AttemptStatus.DONE:
        extra = 0.0
        if settings.COUNT_TUTOR_AUDIO_IN_LIMIT and attempt.feedback_text:
            extra = len(attempt.feedback_text) / 15  # ~15 belgi/soniya
        limits.add_speaking(student, attempt.duration_seconds + extra)
    return attempt


def score_open(*, text: str, group: str, skill: str, student=None, ref: str = "", rubric=None) -> dict:
    """Erkin javob (B/C guruh, mock): LLM rubrika bo'yicha baholaydi."""
    from apps.exams.models import Rubric

    rubric = rubric or Rubric.objects.filter(group=group, skill=skill).first()
    criteria = (
        rubric.criteria
        if rubric
        else [
            {"key": "task", "name_uz": "Topshiriqni bajarish", "max": 10},
            {"key": "grammar", "name_uz": "Grammatika", "max": 10},
            {"key": "vocabulary", "name_uz": "Lug'at", "max": 10},
        ]
    )
    keys = [c["key"] for c in criteria]
    rubric_text = "\n".join(f"- {c['key']}: {c.get('name_uz', '')} — {c.get('description', '')}" for c in criteria)
    system = load_prompt("open_score").format(skill=skill, group=group, rubric=rubric_text)
    schema = {
        "type": "object",
        "properties": {
            "scores": _scores_schema(keys),
            "errors": {"type": "array", "items": ERROR_ITEM},
            "summary_uz": {"type": "string"},
        },
        "required": ["scores", "errors", "summary_uz"],
        "additionalProperties": False,
    }
    names = [student.display_name] if student else []
    payload = {"text": redact_pii(text, names=names), "criteria": criteria}
    result = services.llm_json(
        task="open_score",
        system=system,
        user=json.dumps(payload, ensure_ascii=False),
        schema=schema,
        student=student,
        ref=ref,
        strong=settings.USE_STRONG_MODEL_FOR_WRITING,
    )
    scores = {k: max(0, min(10, int(result.data["scores"].get(k, 0)))) for k in keys}
    overall = round(sum(scores.values()) / len(scores), 1) if scores else 0.0
    return {
        "scores": scores,
        "overall": overall,
        "errors": result.data.get("errors", [])[:5],
        "summary_uz": result.data.get("summary_uz", ""),
    }


# --- Writing ---------------------------------------------------------------
def locate_errors(text: str, errors: list[dict]) -> list[dict]:
    """LLM 'original' satrini matndan topib, start/end qo'yadi (ekranda belgilash uchun)."""
    out, cursor = [], 0
    lower = text.lower()
    for err in errors:
        original = (err.get("original") or "").strip()
        start = lower.find(original.lower(), cursor) if original else -1
        if start < 0 and original:
            start = lower.find(original.lower())
        item = dict(err)
        if start >= 0:
            item["start"], item["end"] = start, start + len(original)
            cursor = item["end"]
        else:
            item["start"], item["end"] = -1, -1
        out.append(item)
    return out


def evaluate_writing(sub: WritingSubmission) -> WritingSubmission:
    sub.status = AttemptStatus.PROCESSING
    sub.save(update_fields=["status"])
    student = sub.student
    ref = f"writing:{sub.pk}"
    task = sub.task
    try:
        from apps.content.models import Topic

        topics = list(Topic.objects.filter(group=student.group).values_list("slug", flat=True))
        min_s, max_s = (task.min_sentences, task.max_sentences) if task else (1, 5)
        system = load_prompt("writing_check").format(
            group=student.group,
            level=LEVELS[student.group],
            topics=", ".join(topics) or "other",
            criteria=", ".join(WRITING_CRITERIA),
            min_sentences=min_s,
            max_sentences=max_s,
        )
        schema = {
            "type": "object",
            "properties": {
                "errors": {"type": "array", "items": ERROR_ITEM},
                "scores": _scores_schema(WRITING_CRITERIA),
                "corrected_text": {"type": "string"},
            },
            "required": ["errors", "scores", "corrected_text"],
            "additionalProperties": False,
        }
        safe_text, pii_map = redact_with_map(sub.text, names=[student.display_name])
        payload = {
            "text": safe_text,
            "min_sentences": min_s,
            "max_sentences": max_s,
            "task": task.prompt_en if task else "",
        }
        result = services.llm_json(
            task="writing_check",
            system=system,
            user=json.dumps(payload, ensure_ascii=False),
            schema=schema,
            student=student,
            ref=ref,
            strong=settings.USE_STRONG_MODEL_FOR_WRITING,
        )
        data = result.data
        restored = [
            {
                **e,
                "original": restore_pii(e.get("original", ""), pii_map),
                "correction": restore_pii(e.get("correction", ""), pii_map),
            }
            for e in data.get("errors", [])
        ]
        errors = locate_errors(sub.text, restored)
        scores = {k: max(0, min(10, int(data["scores"].get(k, 0)))) for k in WRITING_CRITERIA}
        sub.errors = errors
        sub.scores = scores
        sub.overall = round(sum(scores.values()) / len(scores), 1)
        sub.corrected_text = restore_pii(data.get("corrected_text", ""), pii_map) or rules.apply_corrections(
            sub.text, errors
        )
        sub.topic_slugs = sorted(
            {e.get("topic") for e in errors if e.get("topic") and e.get("topic") != "other"}
            | set(task.topic_slugs if task else [])
        )
        reply = persona_reply(
            persona=sub.persona,
            evaluation={"overall": sub.overall, "scores": scores, "errors": errors},
            student=student,
            ref=ref,
        )
        sub.feedback_text = reply["text"]
        sub.status = AttemptStatus.DONE
    except Exception as exc:
        log.exception("Writing tekshiruvida xato %s", ref)
        sub.status = AttemptStatus.FAILED
        sub.error_message = str(exc)[:1000]
    sub.finished_at = timezone.now()
    sub.save()
    return sub
