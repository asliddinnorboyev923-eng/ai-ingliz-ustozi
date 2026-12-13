"""Ovoz provayderlari (HTTP orqali, OpenAI'ga mos API).

STT: /audio/transcriptions (model: OPENAI_STT_MODEL).
TTS: /audio/speech — OpenAI'ga mos endpointi bor istalgan provayder (TTS_BASE_URL, TTS_MODEL).
Realtime API (gpt-realtime-*) WebSocket talab qiladi — kerak bo'lsa alohida TTSProvider yoziladi.
"""

import httpx
from django.conf import settings

from ai.types import ProviderError, STTResult, TTSResult


class OpenAISTT:
    name = "openai"

    def transcribe(self, *, audio, filename, language="en", hint_words=None):
        if not settings.OPENAI_API_KEY:
            raise ProviderError("OPENAI_API_KEY o'rnatilmagan (yoki STT_PROVIDER=fake qiling)")
        data = {"model": settings.OPENAI_STT_MODEL, "language": language, "response_format": "json"}
        if hint_words:
            # Darsdagi so'zlar ko'rsatma sifatida. Grammatikani "tuzatmaslik" so'raladi.
            data["prompt"] = (
                "Child speaking English, transcribe exactly as said, keep grammar mistakes. Words: "
                + ", ".join(hint_words[:40])
            )
        try:
            resp = httpx.post(
                f"{settings.OPENAI_BASE_URL.rstrip('/')}/audio/transcriptions",
                headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
                data=data,
                files={"file": (filename, audio)},
                timeout=settings.AI_HTTP_TIMEOUT,
            )
        except httpx.HTTPError as exc:
            raise ProviderError(f"STT bilan aloqa yo'q: {exc}") from exc
        if resp.status_code >= 400:
            raise ProviderError(f"STT xatosi {resp.status_code}: {resp.text[:300]}")
        body = resp.json()
        return STTResult(
            text=body.get("text", "").strip(), model=settings.OPENAI_STT_MODEL, seconds=float(body.get("duration") or 0)
        )


class OpenAICompatibleTTS:
    name = "openai_compatible"

    def synthesize(self, *, text, voice):
        if not settings.TTS_API_KEY or not settings.TTS_MODEL:
            raise ProviderError("TTS_API_KEY va TTS_MODEL o'rnatilmagan (yoki TTS_PROVIDER=fake qiling)")
        try:
            resp = httpx.post(
                f"{settings.TTS_BASE_URL.rstrip('/')}/audio/speech",
                headers={"Authorization": f"Bearer {settings.TTS_API_KEY}"},
                json={
                    "model": settings.TTS_MODEL,
                    "voice": voice,
                    "input": text,
                    "response_format": settings.TTS_FORMAT,
                },
                timeout=settings.AI_HTTP_TIMEOUT,
            )
        except httpx.HTTPError as exc:
            raise ProviderError(f"TTS bilan aloqa yo'q: {exc}") from exc
        if resp.status_code >= 400:
            raise ProviderError(f"TTS xatosi {resp.status_code}: {resp.text[:300]}")
        mime = {"mp3": "audio/mpeg", "wav": "audio/wav", "opus": "audio/ogg"}.get(settings.TTS_FORMAT, "audio/mpeg")
        return TTSResult(audio=resp.content, mime=mime, model=settings.TTS_MODEL, characters=len(text))
