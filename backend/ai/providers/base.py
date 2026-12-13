"""Provayder interfeyslari. Yangi provayder qo'shish = shu sinflardan birini yozish
va ai/registry.py'da ro'yxatga olish. Ilova kodi faqat apps/ops/services.py orqali chaqiradi."""

from typing import Protocol

from ai.types import LLMResult, STTResult, TTSResult


class LLMProvider(Protocol):
    name: str

    def complete_json(
        self, *, task: str, system: str, user: str, schema: dict, strong: bool = False, max_tokens: int = 1024
    ) -> LLMResult:
        """JSON qaytaradi. `task` — fake provayder uchun dispatch kaliti, haqiqiy provayder e'tiborsiz qoldiradi."""


class STTProvider(Protocol):
    name: str

    def transcribe(self, *, audio: bytes, filename: str, language: str = "en", hint_words: list[str] | None = None) -> STTResult:
        ...


class TTSProvider(Protocol):
    name: str

    def synthesize(self, *, text: str, voice: str) -> TTSResult:
        ...
