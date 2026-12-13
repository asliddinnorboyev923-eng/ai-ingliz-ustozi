"""Qoidaga asoslangan oddiy ingliz grammatika tekshiruvi.

Kalitsiz (fake) rejimda writing tekshiruvi shu bilan ishlaydi; haqiqiy LLM
rejimida esa qo'shimcha "xavfsizlik to'ri" sifatida ishlatilishi mumkin.
4–6-sinf uchun eng ko'p uchraydigan xatolarni qamraydi.
"""

import re
from dataclasses import asdict, dataclass

THIRD_PERSON_VERBS = {
    "go": "goes",
    "do": "does",
    "have": "has",
    "like": "likes",
    "play": "plays",
    "watch": "watches",
    "eat": "eats",
    "drink": "drinks",
    "read": "reads",
    "live": "lives",
    "want": "wants",
    "love": "loves",
    "swim": "swims",
    "run": "runs",
    "get": "gets",
    "make": "makes",
    "work": "works",
    "study": "studies",
    "speak": "speaks",
    "write": "writes",
    "see": "sees",
    "come": "comes",
    "sleep": "sleeps",
}


@dataclass
class RuleError:
    original: str
    correction: str
    start: int
    end: int
    type: str
    topic: str
    explanation_uz: str

    def as_dict(self) -> dict:
        return asdict(self)


def _word_re(pattern: str) -> re.Pattern:
    return re.compile(pattern, re.IGNORECASE)


_RULES: list[tuple[re.Pattern, callable, str, str, str]] = []


def _rule(pattern, fix, type_, topic, explanation):
    _RULES.append((_word_re(pattern), fix, type_, topic, explanation))


def _keep_case(src: str, dst: str) -> str:
    return dst[0].upper() + dst[1:] if src[:1].isupper() else dst


_rule(r"\bI (is|are)\b", lambda m: "I am", "grammar", "to-be", '"I" (men) bilan doim "am" ishlatiladi: I am.')
_rule(
    r"\b(he|she|it) (am|are)\b",
    lambda m: f"{m.group(1)} is",
    "grammar",
    "to-be",
    'He/She/It (u) bilan "is" ishlatiladi.',
)
_rule(
    r"\b(you|we|they) (is|am)\b",
    lambda m: f"{m.group(1)} are",
    "grammar",
    "to-be",
    'You/We/They bilan "are" ishlatiladi.',
)
_rule(
    r"\bI has\b",
    lambda m: "I have",
    "grammar",
    "have-got",
    '"I" bilan "have" ishlatiladi, "has" faqat he/she/it bilan.',
)
_rule(
    r"\b(he|she|it) have\b", lambda m: f"{m.group(1)} has", "grammar", "have-got", 'He/She/It bilan "has" ishlatiladi.'
)
_rule(
    r"\b(he|she|it) don't\b",
    lambda m: f"{m.group(1)} doesn't",
    "grammar",
    "present-simple",
    "He/She/It bilan inkor shakli \"doesn't\" bo'ladi.",
)
_rule(
    r"\b(he|she|it|my (?:mother|father|sister|brother|friend|cat|dog)) (" + "|".join(THIRD_PERSON_VERBS) + r")\b",
    lambda m: f"{m.group(1)} {THIRD_PERSON_VERBS[m.group(2).lower()]}",
    "grammar",
    "present-simple",
    "Present Simple'da he/she/it bilan fe'lga -s yoki -es qo'shiladi.",
)
_rule(
    r"\ba (?!uni|use|usu|eu|one|once)([aeiou]\w*)\b",
    lambda m: f"an {m.group(1)}",
    "grammar",
    "articles",
    'Unli tovush bilan boshlanadigan so\'zdan oldin "a" emas, "an" ishlatiladi.',
)
_rule(
    r"\ban (?!hour|honest|honou?r|heir)([bcdfgjklmnpqrstvwxz]\w*)\b",
    lambda m: f"a {m.group(1)}",
    "grammar",
    "articles",
    'Undosh tovush bilan boshlanadigan so\'zdan oldin "an" emas, "a" ishlatiladi.',
)
_rule(
    r"\b(\w+) years\b(?! old)",
    lambda m: f"{m.group(1)} years old",
    "vocabulary",
    "numbers-age",
    'Yoshni aytganda "years old" deyiladi: I am ten years old.',
)


def check_text(text: str) -> list[dict]:
    errors: list[RuleError] = []
    taken: list[tuple[int, int]] = []

    def overlaps(a, b):
        return any(not (b <= s or a >= e) for s, e in taken)

    for pattern, fix, type_, topic, explanation in _RULES:
        for m in pattern.finditer(text):
            if overlaps(m.start(), m.end()):
                continue
            correction = _keep_case(m.group(0), fix(m))
            if correction == m.group(0):
                continue
            errors.append(RuleError(m.group(0), correction, m.start(), m.end(), type_, topic, explanation))
            taken.append((m.start(), m.end()))

    # Kichik "i" -> "I"
    for m in re.finditer(r"(?<![\w'])i(?![\w'])", text):
        if not overlaps(m.start(), m.end()):
            errors.append(
                RuleError(
                    "i",
                    "I",
                    m.start(),
                    m.end(),
                    "mechanics",
                    "capital-letters",
                    '"I" (men) har doim katta harf bilan yoziladi.',
                )
            )
            taken.append((m.start(), m.end()))

    # Gap boshidagi kichik harf
    for m in re.finditer(r"(^|[.!?]\s+)([a-z])", text):
        s = m.start(2)
        if not overlaps(s, s + 1):
            errors.append(
                RuleError(
                    m.group(2),
                    m.group(2).upper(),
                    s,
                    s + 1,
                    "mechanics",
                    "capital-letters",
                    "Gap katta harf bilan boshlanadi.",
                )
            )
            taken.append((s, s + 1))

    stripped = text.rstrip()
    if stripped and stripped[-1] not in ".!?":
        last = re.search(r"(\S+)\s*$", stripped)
        if last:
            errors.append(
                RuleError(
                    last.group(1),
                    last.group(1) + ".",
                    last.start(1),
                    last.end(1),
                    "mechanics",
                    "punctuation",
                    "Gap oxirida nuqta (yoki ! ?) qo'yiladi.",
                )
            )

    errors.sort(key=lambda e: e.start)
    return [e.as_dict() for e in errors]


def apply_corrections(text: str, errors: list[dict]) -> str:
    out = text
    for err in sorted(errors, key=lambda e: e.get("start", -1), reverse=True):
        s, e = err.get("start"), err.get("end")
        if s is None or e is None or s < 0:
            continue
        out = out[:s] + err["correction"] + out[e:]
    return out


def count_sentences(text: str) -> int:
    parts = [p for p in re.split(r"[.!?]+", text) if p.strip()]
    return len(parts)
