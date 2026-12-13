"""Kalitsiz, deterministik provayderlar.

Testlar, CI va lokal demo shu provayderlar bilan to'liq ishlaydi. Ular haqiqiy
AI emas: writing — qoidalar bilan, "Ustozdan so'rash" — kalit so'zlar bilan,
xarakter javoblari — shablonlar bilan. Real kalitlar kelganda .env'da
LLM_PROVIDER=anthropic, STT_PROVIDER=openai, TTS_PROVIDER=openai_compatible qilinadi.
"""

import io
import json
import math
import re
import struct
import wave

from ai import rules
from ai.types import LLMResult, STTResult, TTSResult

INAPPROPRIATE_WORDS = {
    "kill",
    "gun",
    "sex",
    "drug",
    "drugs",
    "stupid",
    "idiot",
    "fuck",
    "shit",
    "o'ldir",
    "jinni",
    "ahmoq",
    "qurol",
    "giyohvand",
    "aroq",
    "beer",
    "vodka",
    "nude",
}
QUESTION_WORDS_UZ = (
    "nima",
    "qanday",
    "qachon",
    "nega",
    "nimaga",
    "farqi",
    "ma'nosi",
    "anglatadi",
    "tushunmadim",
    "qaysi",
    "qayerda",
    "misol",
    "why",
    "what",
    "how",
    "when",
    "which",
    "mean",
)

PERSONA_TEMPLATES = {
    "hazilkash": {
        "great": "Voy-bo', zo'r! 🎉 {score}/10 — inglizlar sizga havas qiladi! {tip}",
        "good": "Yaxshi chiqdi! 😄 {score}/10. {fix} Endi bir marta baland ovozda ayting!",
        "low": "Voy, {orig} — bu inglizlarni yig'latadi! 😅 To'g'risi: {corr}. {why} Yana urinib ko'ramizmi?",
        "limit": "Bugungi AI energiyamiz tugadi! 🔋 Ertaga yana hazillashamiz. Hozircha videoni ko'ring yoki test ishlang.",
    },
    "qattiqqol": {
        "great": "Yaxshi. {score}/10. Shu tempni ushlang. {tip}",
        "good": "{score}/10. {fix} Yana bir marta, xatosiz.",
        "low": "Xato. {orig} emas, {corr}. {why} Yana 3 marta takrorlang.",
        "limit": "Bugungi limit tugadi. Ertaga davom etamiz. Hozir video va testlar bilan ishlang.",
    },
    "mehribon": {
        "great": "Barakalla, juda zo'r! {score}/10. Siz bilan faxrlanaman. {tip}",
        "good": "Juda yaxshi urinish! {score}/10. Faqat bitta narsa: {fix}",
        "low": "Juda yaxshi urinish! Faqat bitta narsa: {orig} emas, {corr} deymiz. {why} Siz albatta uddalaysiz!",
        "limit": "Bugun juda ko'p ishladingiz, barakalla! AI mashqlar ertaga yana ochiladi. Hozir videoni qayta ko'rishingiz mumkin.",
    },
    "sarguzashtchi": {
        "great": "Kapitan, xazina topildi! {score}/10 — kema oldinga suzmoqda! {tip}",
        "good": "Kapitan, kema yurmoqda! {score}/10. {fix} Keyingi orolga tayyormisiz?",
        "low": "Kapitan, kema to'xtab qoldi! Uni yurgizish uchun to'g'ri so'z kerak: {orig} emas, {corr}. {why} Qani, yana bir urinish!",
        "limit": "Kapitan, bugungi yoqilg'i tugadi! Kema ertaga yana suzadi. Hozircha xaritani (videoni) o'rganing.",
    },
}

GENERIC_TIPS = [
    "Endi gapni tezroq aytib ko'ring.",
    "Keyingi topshiriqqa o'tamiz.",
    "Bitta yangi so'z qo'shib gapiring.",
]


def _payload(user: str) -> dict:
    try:
        return json.loads(user)
    except (TypeError, ValueError):
        return {"text": user}


def _tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-zA-Z']+", text.lower()) if len(t) > 1}


class FakeLLM:
    name = "fake"

    def complete_json(self, *, task, system, user, schema, strong=False, max_tokens=1024):
        payload = _payload(user)
        handler = getattr(self, f"_task_{task}", None)
        if handler is None:
            raise ValueError(f"FakeLLM: noma'lum task {task}")
        data = handler(payload)
        return LLMResult(
            data=data,
            model="fake-llm",
            input_tokens=len(system + user) // 4,
            output_tokens=len(json.dumps(data, ensure_ascii=False)) // 4,
        )

    # --- writing ---------------------------------------------------------
    def _task_writing_check(self, p: dict) -> dict:
        text = p.get("text", "")
        errors = rules.check_text(text)
        grammar = sum(1 for e in errors if e["type"] in {"grammar", "vocabulary"})
        mechanics = sum(1 for e in errors if e["type"] == "mechanics")
        n = rules.count_sentences(text)
        lo, hi = p.get("min_sentences", 1), p.get("max_sentences", 5)
        task_score = 10 if lo <= n <= hi else max(4, 10 - 2 * min(abs(n - lo), abs(n - hi)))
        return {
            "errors": [
                {k: e[k] for k in ("original", "correction", "type", "topic", "explanation_uz")} for e in errors
            ],
            "scores": {
                "grammar": max(0, 10 - 2 * grammar),
                "mechanics": max(0, 10 - mechanics),
                "task": task_score,
            },
            "corrected_text": rules.apply_corrections(text, errors),
        }

    # --- open speaking / mock writing rubric -----------------------------
    def _task_open_score(self, p: dict) -> dict:
        text = p.get("text", "")
        words = re.findall(r"[A-Za-z']+", text)
        errors = rules.check_text(text)
        criteria = p.get("criteria") or [{"key": "overall"}]
        base = min(10, 3 + len(words) // 6) - min(4, len(errors))
        base = max(0, base)
        return {
            "scores": {c["key"]: base for c in criteria},
            "errors": [
                {k: e[k] for k in ("original", "correction", "type", "topic", "explanation_uz")} for e in errors
            ],
            "summary_uz": "Javob mezonlar bo'yicha baholandi (demo rejim).",
        }

    # --- persona ---------------------------------------------------------
    def _task_persona_reply(self, p: dict) -> dict:
        persona = p.get("persona", "mehribon")
        tpl = PERSONA_TEMPLATES.get(persona, PERSONA_TEMPLATES["mehribon"])
        if p.get("kind") == "limit":
            return {"text": tpl["limit"]}
        score = p.get("overall", 0)
        errors = p.get("errors") or []
        first = errors[0] if errors else None
        tip = GENERIC_TIPS[int(score) % len(GENERIC_TIPS)]
        if first and score < 8:
            fix = f"{first['original']} emas, {first['correction']}."
            key = "low" if score < 6 else "good"
            text = tpl[key].format(
                score=score,
                orig=f'"{first["original"]}"',
                corr=f'"{first["correction"]}"',
                why=first.get("explanation_uz", ""),
                fix=fix,
                tip=tip,
            )
        elif score >= 8:
            text = tpl["great"].format(score=score, tip=tip)
        else:
            text = tpl["good"].format(score=score, fix="Yana bir oz aniqroq ayting.", tip=tip)
        example = first["correction"] if first else p.get("expected_text", "")
        return {"text": re.sub(r"\s+", " ", text).strip(), "example_en": example or ""}

    # --- "Ustozdan so'rash" ----------------------------------------------
    def _task_tutor_classify(self, p: dict) -> dict:
        q = p.get("question", "").lower()
        if _tokens(q) & INAPPROPRIATE_WORDS or any(w in q for w in INAPPROPRIATE_WORDS if "'" in w):
            return {"verdict": "inappropriate", "reason": "nomaqbul so'z"}
        context_words = _tokens(" ".join([p.get("segment_text", ""), " ".join(p.get("vocabulary", []))]))
        topic_words = _tokens(" ".join(p.get("covered_topics", [])))
        q_words = _tokens(q)
        overlap = q_words & (context_words | topic_words)
        if overlap or (any(w in q for w in QUESTION_WORDS_UZ) and q_words & context_words):
            return {"verdict": "in_scope", "reason": "dars kontekstida"}
        if any(w in q for w in ("dars", "video", "shu", "bu so'z", "bu gap")):
            return {"verdict": "in_scope", "reason": "joriy daqiqa haqida"}
        return {"verdict": "out_of_scope", "reason": "o'tilgan mavzulardan tashqari"}

    def _task_tutor_answer(self, p: dict) -> dict:
        seg = (p.get("segment_text_uz") or p.get("segment_text") or "").strip()
        example = (p.get("segment_text_en") or "").strip()
        answer = "Yaxshi savol! "
        if seg:
            answer += seg.split(".")[0].strip() + ". "
        if example:
            answer += f"Misol: {example.splitlines()[0]}"
        words = answer.split()
        return {"answer": " ".join(words[:80])}


class FakeSTT:
    """Fake STT: agar audio "TEXT:" bilan boshlansa — o'sha matnni qaytaradi (testlar uchun),
    aks holda kutilgan matnning birinchi variantini (hint) qaytaradi."""

    name = "fake"

    def transcribe(self, *, audio, filename, language="en", hint_words=None):
        head = audio[:500]
        if head.startswith(b"TEXT:"):
            text = head[5:].split(b"\n", 1)[0].decode("utf-8", "ignore").strip()
        else:
            text = " ".join(hint_words or [])
        return STTResult(text=text, model="fake-stt", seconds=_guess_seconds(audio))


def _guess_seconds(audio: bytes) -> float:
    try:
        with wave.open(io.BytesIO(audio)) as w:
            return w.getnframes() / float(w.getframerate())
    except Exception:
        return 0.0


class FakeTTS:
    """Qisqa "beep" WAV yaratadi (uzunligi matnga mutanosib)."""

    name = "fake"

    def synthesize(self, *, text, voice):
        rate = 8000
        seconds = min(4.0, 0.3 + len(text) / 60)
        n = int(rate * seconds)
        buf = io.BytesIO()
        with wave.open(buf, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(rate)
            freq = 440 + (sum(map(ord, voice)) % 200)
            frames = b"".join(
                struct.pack(
                    "<h", int(3000 * math.sin(2 * math.pi * freq * i / rate) * (1 if (i // 800) % 2 == 0 else 0))
                )
                for i in range(n)
            )
            w.writeframes(frames)
        return TTSResult(audio=buf.getvalue(), mime="audio/wav", model="fake-tts", characters=len(text))
