"""Speaking bahosi: transkriptni kutilgan matn bilan so'zma-so'z solishtirish.

STT bolaning grammatik xatosini "tuzatib" yozishi mumkin, shuning uchun 4–6-sinfda
ball deterministik hisoblanadi, LLM faqat izoh (xarakter javobi) yozadi.
"""

import re
from difflib import SequenceMatcher

CONTRACTIONS = {
    "i'm": "i am",
    "you're": "you are",
    "he's": "he is",
    "she's": "she is",
    "it's": "it is",
    "we're": "we are",
    "they're": "they are",
    "isn't": "is not",
    "aren't": "are not",
    "don't": "do not",
    "doesn't": "does not",
    "can't": "can not",
    "cannot": "can not",
    "i've": "i have",
    "haven't": "have not",
    "hasn't": "has not",
    "what's": "what is",
    "that's": "that is",
    "there's": "there is",
    "let's": "let us",
}
NUMBERS = {
    "1": "one",
    "2": "two",
    "3": "three",
    "4": "four",
    "5": "five",
    "6": "six",
    "7": "seven",
    "8": "eight",
    "9": "nine",
    "10": "ten",
    "11": "eleven",
    "12": "twelve",
}


def normalize(text: str) -> list[str]:
    text = text.lower().replace("’", "'")
    words = re.findall(r"[a-z0-9']+", text)
    out: list[str] = []
    for w in words:
        w = CONTRACTIONS.get(w, w)
        w = NUMBERS.get(w, w)
        out.extend(w.split())
    return out


def compare(transcript: str, expected: str) -> dict:
    said = normalize(transcript)
    exp = normalize(expected)
    if not exp:
        return {"ratio": 0.0, "matched": 0, "expected": 0, "said": len(said), "missing": [], "wrong": [], "extra": []}
    sm = SequenceMatcher(a=exp, b=said, autojunk=False)
    matched = sum(block.size for block in sm.get_matching_blocks())
    missing, wrong, extra = [], [], []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "delete":
            missing.extend(exp[i1:i2])
        elif op == "replace":
            wrong.append({"expected": " ".join(exp[i1:i2]), "said": " ".join(said[j1:j2])})
        elif op == "insert":
            extra.extend(said[j1:j2])
    return {
        "ratio": sm.ratio(),
        "matched": matched,
        "expected": len(exp),
        "said": len(said),
        "missing": missing,
        "wrong": wrong,
        "extra": extra,
    }


def score_expected(transcript: str, expected_texts: list[str], duration_seconds: float) -> dict:
    """Neytral baho (xarakterga bog'liq emas). 3 mezon, har biri 0–10."""
    if not expected_texts:
        raise ValueError("expected_texts bo'sh")
    best_expected, best = max(((e, compare(transcript, e)) for e in expected_texts), key=lambda x: x[1]["ratio"])
    accuracy = round(10 * best["ratio"], 1)
    completeness = round(10 * best["matched"] / best["expected"], 1) if best["expected"] else 0.0
    words = best["said"]
    if duration_seconds and words:
        wps = words / duration_seconds
        # Bolalar uchun qulay oraliq: sekundiga 0.7–3 so'z
        if 0.7 <= wps <= 3.0:
            fluency = 10.0
        elif wps < 0.7:
            fluency = round(max(2.0, 10 * wps / 0.7), 1)
        else:
            fluency = round(max(4.0, 10 - (wps - 3.0) * 3), 1)
    else:
        fluency = completeness
    scores = {"accuracy": accuracy, "completeness": completeness, "fluency": fluency}
    overall = round(sum(scores.values()) / 3, 1)

    errors = []
    for w in best["wrong"]:
        errors.append(
            {
                "original": w["said"],
                "correction": w["expected"],
                "type": "grammar",
                "explanation_uz": f'"{w["said"]}" emas, "{w["expected"]}" deyiladi.',
            }
        )
    if best["missing"]:
        miss = " ".join(best["missing"])
        errors.append(
            {
                "original": "—",
                "correction": miss,
                "type": "completeness",
                "explanation_uz": f'Gapda "{miss}" so\'zi tushib qoldi.',
            }
        )
    return {"scores": scores, "overall": overall, "errors": errors, "expected_text": best_expected, "diff": best}
