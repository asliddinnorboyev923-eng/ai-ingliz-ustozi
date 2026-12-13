"""AI provayderlariga bolaning ismi, maktabi yoki telefoni yuborilmaydi.

Bola o'z matnida ismini yozsa ham ("My name is Ali"), tashqariga yuborishdan oldin
[NAME] bilan almashtiriladi. Javob qaytgach, restore_pii bilan joyiga qo'yiladi
(faqat bizning bazada, AI'ga emas).
"""

import re

PLACEHOLDER_RE = re.compile(r"\[(NAME|PHONE)\]")
PHONE_RE = re.compile(r"\+?\d[\d\s\-()]{7,}\d")


def _name_patterns(names: list[str]) -> list[re.Pattern]:
    parts = set()
    for value in names:
        for part in {value, *value.split()}:
            part = part.strip()
            if len(part) >= 2:
                parts.add(part)
    # uzunlari birinchi: "Aziz Karimov" butunligicha almashsin
    return [re.compile(rf"\b{re.escape(p)}\b", re.IGNORECASE) for p in sorted(parts, key=len, reverse=True)]


def redact_with_map(text: str, *, names: list[str] | None = None, extra: list[str] | None = None):
    """(yashirilgan matn, [(placeholder, asl qiymat), ...] matndagi tartibda)."""
    spans = []  # (start, end, kind)
    for pat in _name_patterns((names or []) + (extra or [])):
        for m in pat.finditer(text):
            if not any(s < m.end() and m.start() < e for s, e, _ in spans):
                spans.append((m.start(), m.end(), "NAME"))
    for m in PHONE_RE.finditer(text):
        if not any(s < m.end() and m.start() < e for s, e, _ in spans):
            spans.append((m.start(), m.end(), "PHONE"))
    spans.sort()
    out, cursor, mapping = [], 0, []
    for s, e, kind in spans:
        out.append(text[cursor:s])
        out.append(f"[{kind}]")
        mapping.append((kind, text[s:e]))
        cursor = e
    out.append(text[cursor:])
    return "".join(out), mapping


def redact_pii(text: str, *, names: list[str] | None = None, extra: list[str] | None = None) -> str:
    return redact_with_map(text, names=names, extra=extra)[0]


def restore_pii(text: str, mapping: list[tuple[str, str]]) -> str:
    """AI javobidagi [NAME]/[PHONE] belgilarini asl qiymatlar bilan tartib bo'yicha qaytaradi."""
    queues = {"NAME": [v for k, v in mapping if k == "NAME"], "PHONE": [v for k, v in mapping if k == "PHONE"]}
    last = {k: (q[-1] if q else None) for k, q in queues.items()}

    def repl(m):
        kind = m.group(1)
        if queues[kind]:
            return queues[kind].pop(0)
        return last[kind] or m.group(0)

    return PLACEHOLDER_RE.sub(repl, text)
