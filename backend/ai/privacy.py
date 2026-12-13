"""AI provayderlariga bolaning ismi, maktabi yoki telefoni yuborilmaydi.

Bola o'z matnida ismini yozsa ham ("My name is Ali"), tashqariga yuborishdan oldin
[NAME] bilan almashtiriladi.
"""

import re


def redact_pii(text: str, *, names: list[str] | None = None, extra: list[str] | None = None) -> str:
    out = text
    for value in (names or []) + (extra or []):
        for part in {value, *value.split()}:
            part = part.strip()
            if len(part) < 2:
                continue
            out = re.sub(rf"\b{re.escape(part)}\b", "[NAME]", out, flags=re.IGNORECASE)
    # Telefon raqamlari
    out = re.sub(r"\+?\d[\d\s\-()]{7,}\d", "[PHONE]", out)
    return out
