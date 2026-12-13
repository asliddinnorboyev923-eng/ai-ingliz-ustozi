"""STT sinovi: 10 bola ovozini provayderlar bo'yicha solishtirish (WER).

Tayyorlash:
  spikes/stt/samples/ papkasiga yozuvlar (wav/mp3/webm) va expected.csv:
    file,expected
    ali_01.wav,My name is Ali
Ishlatish (backend papkasidan):
  python ../spikes/stt/run.py --provider openai --out ../spikes/stt/results.csv
Yozuvlar repoga qo'shilmaydi (.gitignore). Ota-ona roziligi bo'lgan bolalardan yozib oling.
"""

import argparse
import csv
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "backend"))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")


def words(text: str) -> list[str]:
    return re.findall(r"[a-z']+", text.lower())


def wer(ref: str, hyp: str) -> float:
    r, h = words(ref), words(hyp)
    if not r:
        return 0.0 if not h else 1.0
    d = list(range(len(h) + 1))
    for i, rw in enumerate(r, 1):
        prev, d[0] = d[0], i
        for j, hw in enumerate(h, 1):
            cur = min(d[j] + 1, d[j - 1] + 1, prev + (rw != hw))
            prev, d[j] = d[j], cur
    return d[len(h)] / len(r)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--provider", default=None, help="fake | openai (standart: STT_PROVIDER)")
    p.add_argument("--samples", default=str(HERE / "samples"))
    p.add_argument("--out", default=str(HERE / "results.csv"))
    args = p.parse_args()
    if args.provider:
        os.environ["STT_PROVIDER"] = args.provider

    import django

    django.setup()
    from ai.registry import get_stt

    stt = get_stt()
    samples = Path(args.samples)
    rows = list(csv.DictReader(open(samples / "expected.csv", encoding="utf-8")))
    out, total = [], 0.0
    for row in rows:
        audio = (samples / row["file"]).read_bytes()
        res = stt.transcribe(audio=audio, filename=row["file"], hint_words=words(row["expected"]))
        score = wer(row["expected"], res.text)
        total += score
        out.append({"file": row["file"], "expected": row["expected"], "heard": res.text, "wer": f"{score:.2f}"})
        print(f"{row['file']}: WER {score:.2f} | {res.text}")
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["file", "expected", "heard", "wer"])
        w.writeheader()
        w.writerows(out)
    print(f"\nProvayder: {stt.name}, o'rtacha WER: {total / max(len(rows), 1):.2f} ({len(rows)} ta yozuv)")
    print("Mezon: o'rtacha WER 0.25 dan past bo'lsa, gapirish mashqi uchun yaroqli.")


if __name__ == "__main__":
    main()
