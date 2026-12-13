"""AI chaqiruvlarining yagona kirish nuqtasi.

QOIDA: ilova kodi provayder SDK'sini to'g'ridan-to'g'ri chaqirmaydi — faqat shu
funksiyalar orqali. Har chaqiruv AICall jadvaliga yoziladi (model, tokenlar,
soniyalar, narx), xato bo'lsa ham.
"""

import hashlib
import logging
import time
from decimal import Decimal

from django.conf import settings
from django.core.files.base import ContentFile

from ai.registry import get_llm, get_stt, get_tts
from ai.types import LLMResult, ProviderError, STTResult
from apps.ops.models import AICall, TTSCache

log = logging.getLogger(__name__)


def _price_llm(input_tokens: int, output_tokens: int, strong: bool) -> Decimal:
    p = settings.AI_PRICES
    if strong:
        cost = input_tokens * p["llm_strong_input_per_mtok"] + output_tokens * p["llm_strong_output_per_mtok"]
    else:
        cost = input_tokens * p["llm_input_per_mtok"] + output_tokens * p["llm_output_per_mtok"]
    return Decimal(str(round(cost / 1_000_000, 6)))


def llm_json(
    *,
    task: str,
    system: str,
    user: str,
    schema: dict,
    student=None,
    ref: str = "",
    strong: bool = False,
    max_tokens: int = 2048,
) -> LLMResult:
    provider = get_llm()
    started = time.monotonic()
    call = AICall(kind=AICall.Kind.LLM, provider=provider.name, purpose=task, student=student, attempt_ref=ref)
    try:
        result = provider.complete_json(
            task=task, system=system, user=user, schema=schema, strong=strong, max_tokens=max_tokens
        )
    except Exception as exc:
        call.success = False
        call.error = str(exc)[:2000]
        call.latency_ms = int((time.monotonic() - started) * 1000)
        call.save()
        raise
    call.model = result.model
    call.input_tokens = result.input_tokens
    call.output_tokens = result.output_tokens
    call.cost_usd = (
        Decimal(0) if provider.name == "fake" else _price_llm(result.input_tokens, result.output_tokens, strong)
    )
    call.latency_ms = int((time.monotonic() - started) * 1000)
    call.save()
    return result


def transcribe(*, audio: bytes, filename: str, hint_words=None, student=None, ref: str = "") -> STTResult:
    provider = get_stt()
    started = time.monotonic()
    call = AICall(
        kind=AICall.Kind.STT, provider=provider.name, purpose="speaking_stt", student=student, attempt_ref=ref
    )
    try:
        result = provider.transcribe(audio=audio, filename=filename, language="en", hint_words=hint_words)
    except Exception as exc:
        call.success = False
        call.error = str(exc)[:2000]
        call.latency_ms = int((time.monotonic() - started) * 1000)
        call.save()
        raise
    call.model = result.model
    call.audio_seconds = result.seconds
    if provider.name != "fake":
        call.cost_usd = Decimal(str(round(result.seconds / 60 * settings.AI_PRICES["stt_per_minute"], 6)))
    call.latency_ms = int((time.monotonic() - started) * 1000)
    call.save()
    return result


def tts_cache_key(text: str, voice: str, provider: str, model: str = "") -> str:
    return hashlib.sha256(f"{provider}|{model}|{voice}|{text.strip()}".encode()).hexdigest()


def synthesize(*, text: str, voice: str, student=None, ref: str = "", prerecorded: bool = False) -> TTSCache:
    """Matnni ovozga aylantiradi. Bir xil matn+ovoz keshdan olinadi (pul to'lanmaydi)."""
    provider = get_tts()
    key = tts_cache_key(text, voice, provider.name, settings.TTS_MODEL)
    cached = TTSCache.objects.filter(key=key).first()
    if cached:
        TTSCache.objects.filter(pk=cached.pk).update(hits=cached.hits + 1)
        AICall.objects.create(
            kind=AICall.Kind.TTS,
            provider=provider.name,
            model=settings.TTS_MODEL,
            purpose="tts",
            student=student,
            attempt_ref=ref,
            characters=len(text),
            cached=True,
        )
        return cached
    started = time.monotonic()
    call = AICall(
        kind=AICall.Kind.TTS,
        provider=provider.name,
        purpose="tts",
        student=student,
        attempt_ref=ref,
        characters=len(text),
    )
    try:
        result = provider.synthesize(text=text, voice=voice)
    except Exception as exc:
        call.success = False
        call.error = str(exc)[:2000]
        call.latency_ms = int((time.monotonic() - started) * 1000)
        call.save()
        raise
    call.model = result.model
    if provider.name != "fake":
        call.cost_usd = Decimal(str(round(len(text) / 1_000_000 * settings.AI_PRICES["tts_per_mchar"], 6)))
    call.latency_ms = int((time.monotonic() - started) * 1000)
    call.save()
    ext = {"audio/mpeg": "mp3", "audio/wav": "wav", "audio/ogg": "ogg"}.get(result.mime, "bin")
    entry = TTSCache(key=key, provider=provider.name, voice=voice, text=text, prerecorded=prerecorded)
    entry.audio.save(f"{key[:16]}.{ext}", ContentFile(result.audio), save=False)
    entry.save()
    return entry


__all__ = ["ProviderError", "llm_json", "synthesize", "transcribe"]
