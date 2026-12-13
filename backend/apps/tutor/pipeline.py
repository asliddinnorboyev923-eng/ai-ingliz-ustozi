""" "Ustozdan so'rash": savol turlagich + javob. Erkin chat yo'q, faqat o'tilgan mavzular."""

import json

from ai.privacy import redact_with_map, restore_pii
from ai.prompts import load_prompt, persona_prompt
from apps.ops import services
from apps.tutor.models import TutorQuestion

CLASSIFY_SCHEMA = {
    "type": "object",
    "properties": {
        "verdict": {"type": "string", "enum": ["in_scope", "out_of_scope", "inappropriate"]},
        "reason": {"type": "string"},
    },
    "required": ["verdict", "reason"],
    "additionalProperties": False,
}
ANSWER_SCHEMA = {
    "type": "object",
    "properties": {"answer": {"type": "string"}},
    "required": ["answer"],
    "additionalProperties": False,
}

OUT_OF_SCOPE_REPLY = (
    "Bu savol bugungi darsimiz mavzusidan tashqarida. Keling, darsga qaytamiz — "
    "videodagi mavzu bo'yicha savolingiz bo'lsa, bemalol so'rang!"
)
INAPPROPRIATE_REPLY = "Bu savolga javob bera olmayman. Keling, ingliz tili darsimizga qaytamiz."


def context_for(lesson, second: float) -> dict:
    segs = list(lesson.segments.all())
    current_idx = 0
    for i, s in enumerate(segs):
        if s.start_seconds <= second < s.end_seconds or (second >= s.start_seconds and i == len(segs) - 1):
            current_idx = i
            break
    window = segs[max(0, current_idx - 1) : current_idx + 2]
    current = segs[current_idx] if segs else None
    return {
        "segment_text_uz": current.text_uz if current else "",
        "segment_text_en": current.text_en if current else "",
        "segment_text": "\n".join(f"{s.text_uz}\n{s.text_en}" for s in window),
        "lesson_title": lesson.title,
        "vocabulary": [v.get("en", "") for v in lesson.vocabulary],
        "covered_topics": [f"{t.slug} ({t.name})" for t in lesson.covered_topics()],
    }


def ask(*, student, lesson, second: float, question: str) -> TutorQuestion:
    ref_obj = TutorQuestion(
        student=student, lesson=lesson, video_second=second, question=question[:300], persona=student.persona
    )
    ctx = context_for(lesson, second)
    safe_q, pii_map = redact_with_map(question[:300], names=[student.display_name])
    payload = {"question": safe_q, **ctx}
    cls = services.llm_json(
        task="tutor_classify",
        system=load_prompt("tutor_classify"),
        user=json.dumps(payload, ensure_ascii=False),
        schema=CLASSIFY_SCHEMA,
        student=student,
        ref="tutor",
        max_tokens=200,
    ).data
    verdict = cls.get("verdict", "out_of_scope")
    ref_obj.verdict = verdict
    if verdict == TutorQuestion.Verdict.IN_SCOPE:
        system = load_prompt("tutor_answer").format(group=student.group, persona=persona_prompt(student.persona))
        ans = services.llm_json(
            task="tutor_answer",
            system=system,
            user=json.dumps(payload, ensure_ascii=False),
            schema=ANSWER_SCHEMA,
            student=student,
            ref="tutor",
            max_tokens=500,
        ).data
        words = restore_pii(ans.get("answer", ""), pii_map).split()
        ref_obj.answer = " ".join(words[:90])
        ref_obj.allowed = True
    elif verdict == TutorQuestion.Verdict.INAPPROPRIATE:
        ref_obj.answer = INAPPROPRIATE_REPLY
        ref_obj.rejection_reason = cls.get("reason", "")[:200]
        ref_obj.flagged_for_admin = True
    else:
        ref_obj.answer = OUT_OF_SCOPE_REPLY
        ref_obj.rejection_reason = cls.get("reason", "")[:200]
    ref_obj.save()
    return ref_obj
