from functools import cache
from pathlib import Path

from django.conf import settings


@cache
def load_prompt(name: str) -> str:
    path = Path(settings.PROMPTS_DIR) / f"{name}.md"
    return path.read_text(encoding="utf-8")


def persona_prompt(persona: str) -> str:
    return load_prompt(f"personas/{persona}")
