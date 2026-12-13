"""Arzon va kuchli modelni o'qituvchi bahosi bilan solishtirish (pilot uchun).

CSV formati (sarlavha bilan): group,skill,text,teacher_score
Ishlatish:
  python manage.py compare_models namunalar.csv --out natija.csv
Har bir qator ikki marta baholanadi (arzon va kuchli model). Natijada o'rtacha
mutlaq farq (o'qituvchidan) va AI chaqiruvlari narxi chiqadi. Haqiqiy pul sarflanadi —
faqat LLM_PROVIDER=anthropic va kalit bo'lsa ma'noli.
"""

import csv
from decimal import Decimal

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.ops.models import AICall
from apps.practice.pipeline import score_open


class Command(BaseCommand):
    help = "Arzon va kuchli modelni o'qituvchi bahosiga nisbatan solishtiradi"

    def add_arguments(self, parser):
        parser.add_argument("csv_path")
        parser.add_argument("--out", default="compare_models_result.csv")
        parser.add_argument("--limit", type=int, default=0, help="Faqat birinchi N qator")

    def _run(self, row, strong: bool):
        old = settings.USE_STRONG_MODEL_FOR_WRITING
        settings.USE_STRONG_MODEL_FOR_WRITING = strong
        try:
            before = AICall.objects.count()
            res = score_open(text=row["text"], group=row["group"], skill=row["skill"], ref="compare_models")
            cost = sum((c.cost_usd for c in AICall.objects.order_by("id")[before:]), Decimal(0))
            return res["overall"], cost
        finally:
            settings.USE_STRONG_MODEL_FOR_WRITING = old

    def handle(self, *args, csv_path, out, limit, **opts):
        try:
            with open(csv_path, encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
        except FileNotFoundError as exc:
            raise CommandError(f"Fayl topilmadi: {csv_path}") from exc
        if limit:
            rows = rows[:limit]
        if not rows:
            raise CommandError("CSV bo'sh")
        results, diffs = [], {"cheap": [], "strong": []}
        costs = {"cheap": Decimal(0), "strong": Decimal(0)}
        for i, row in enumerate(rows, 1):
            teacher = float(row["teacher_score"])
            line = {"n": i, "group": row["group"], "skill": row["skill"], "teacher": teacher}
            for label, strong in (("cheap", False), ("strong", True)):
                score, cost = self._run(row, strong)
                line[label] = score
                diffs[label].append(abs(score - teacher))
                costs[label] += cost
            results.append(line)
            self.stdout.write(f"{i}: o'qituvchi={teacher} arzon={line['cheap']} kuchli={line['strong']}")
        with open(out, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["n", "group", "skill", "teacher", "cheap", "strong"])
            w.writeheader()
            w.writerows(results)
        for label in ("cheap", "strong"):
            mad = sum(diffs[label]) / len(diffs[label])
            uzs = float(costs[label]) * settings.USD_TO_UZS
            self.stdout.write(self.style.SUCCESS(f"{label}: o'rtacha farq {mad:.2f} ball, narx {uzs:,.0f} so'm"))
        self.stdout.write(f"Natija: {out}")
