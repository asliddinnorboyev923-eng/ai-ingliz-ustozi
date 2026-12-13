import pytest

from ai.privacy import redact_with_map, restore_pii
from apps.practice import pipeline
from apps.practice.models import WritingSubmission, WritingTask

PERSONAS = ["hazilkash", "qattiqqol", "mehribon", "sarguzashtchi"]


def test_redact_and_restore():
    text = "My name is Aziz Karimov. Call +998 90 123 45 67. Aziz likes tea."
    safe, mapping = redact_with_map(text, names=["Aziz Karimov"])
    assert "Aziz" not in safe and "123" not in safe
    assert safe.count("[NAME]") == 2 and "[PHONE]" in safe
    assert restore_pii(safe, mapping) == text


@pytest.mark.django_db
def test_same_score_for_all_personas(student):
    task = WritingTask.objects.get(lesson__slug="a-02")
    results = {}
    for persona in PERSONAS:
        sub = WritingSubmission.objects.create(
            student=student, task=task, persona=persona, text="I is a student. He are tall. i like apples"
        )
        pipeline.evaluate_writing(sub)
        results[persona] = (sub.overall, sub.scores, sub.feedback_text)
    scores = {v[0] for v in results.values()}
    assert len(scores) == 1, results
    texts = {v[2] for v in results.values()}
    assert len(texts) == 4  # uslub har xil


@pytest.mark.django_db
def test_emoji_only_for_hazilkash():
    evaluation = {"overall": 9, "scores": {}, "errors": []}
    for persona in PERSONAS:
        text = pipeline.persona_reply(persona=persona, evaluation=evaluation)["text"]
        has_emoji = text != pipeline.strip_emoji(text)
        assert has_emoji == (persona == "hazilkash"), (persona, text)


@pytest.mark.django_db
def test_limit_message_per_persona():
    msgs = {p: pipeline.limit_message(p) for p in PERSONAS}
    assert len(set(msgs.values())) == 4 and all(msgs.values())
