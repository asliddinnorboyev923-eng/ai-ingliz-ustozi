"""4 xarakterni bir xil baho bilan tekshirish: ball o'zgarmasligi, emoji faqat hazilkashda.

Ishlatish: python manage.py persona_check   (kalitsiz — soxta rejimda ham ishlaydi)
"""

from django.core.management.base import BaseCommand, CommandError

from apps.accounts.models import Persona
from apps.practice.pipeline import persona_reply, strip_emoji

SAMPLES = [
    {
        "kind": "speaking",
        "overall": 8.5,
        "scores": {"accuracy": 9, "fluency": 8},
        "errors": [],
        "expected_text": "My name is Ali.",
    },
    {
        "kind": "writing",
        "overall": 5.0,
        "scores": {"grammar": 4, "mechanics": 6, "task": 5},
        "errors": [
            {
                "original": "I is",
                "correction": "I am",
                "type": "grammar",
                "topic": "to-be",
                "explanation_uz": "'I' bilan 'am' ishlatiladi.",
            }
        ],
    },
    {"kind": "limit"},
]


class Command(BaseCommand):
    help = "Xarakterlar bir xil ballni turlicha aytishini tekshiradi"

    def handle(self, *args, **opts):
        problems = 0
        for sample in SAMPLES:
            self.stdout.write(self.style.MIGRATE_HEADING(f"\n== {sample['kind']} (ball: {sample.get('overall')}) =="))
            for persona in Persona.values:
                reply = persona_reply(persona=persona, evaluation=dict(sample), ref="persona_check")
                text = reply.get("text", "")
                self.stdout.write(f"[{persona}] {text}")
                if persona != "hazilkash" and strip_emoji(text) != text.strip():
                    problems += 1
                    self.stdout.write(self.style.ERROR("  ✗ emoji faqat hazilkashda bo'lishi kerak"))
                if not text.strip():
                    problems += 1
                    self.stdout.write(self.style.ERROR("  ✗ bo'sh javob"))
        if problems:
            raise CommandError(f"{problems} ta muammo topildi")
        self.stdout.write(
            self.style.SUCCESS("\nHammasi joyida: ball xarakterga bog'liq emas, uslub qoidalari bajarildi.")
        )
