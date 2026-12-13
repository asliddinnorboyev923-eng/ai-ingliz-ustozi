"""Claude (Anthropic) LLM provayderi — rasmiy `anthropic` SDK orqali.

JSON javob structured outputs (output_config.format) bilan kafolatlanadi.
System prompt keshlanadi (prompt caching), chunki u har chaqiruvda bir xil.
"""

import json

import anthropic
from django.conf import settings

from ai.types import LLMResult, ProviderError


class AnthropicLLM:
    name = "anthropic"

    def __init__(self):
        if not settings.ANTHROPIC_API_KEY:
            raise ProviderError("ANTHROPIC_API_KEY o'rnatilmagan (yoki LLM_PROVIDER=fake qiling)")
        self.client = anthropic.Anthropic(
            api_key=settings.ANTHROPIC_API_KEY,
            base_url=settings.ANTHROPIC_BASE_URL,
            timeout=settings.AI_HTTP_TIMEOUT,
            max_retries=2,
        )

    def complete_json(self, *, task, system, user, schema, strong=False, max_tokens=2048):
        model = settings.ANTHROPIC_MODEL_STRONG if strong else settings.ANTHROPIC_MODEL
        try:
            response = self.client.messages.create(
                model=model,
                max_tokens=max_tokens,
                system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
                messages=[{"role": "user", "content": user}],
                output_config={
                    "effort": settings.ANTHROPIC_EFFORT,
                    "format": {"type": "json_schema", "schema": schema},
                },
            )
        except anthropic.APIConnectionError as exc:
            raise ProviderError(f"Claude bilan aloqa yo'q: {exc}") from exc
        except anthropic.APIStatusError as exc:
            raise ProviderError(f"Claude xatosi {exc.status_code}: {exc.message}") from exc

        if response.stop_reason == "refusal":
            raise ProviderError("Claude so'rovni rad etdi (refusal)")
        if response.stop_reason == "max_tokens":
            raise ProviderError("Javob max_tokens chegarasida kesildi")
        text = next((b.text for b in response.content if b.type == "text"), "")
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            raise ProviderError(f"Claude noto'g'ri JSON qaytardi: {text[:200]}") from exc
        usage = response.usage
        return LLMResult(
            data=data,
            model=model,
            input_tokens=(usage.input_tokens or 0)
            + (getattr(usage, "cache_read_input_tokens", 0) or 0)
            + (getattr(usage, "cache_creation_input_tokens", 0) or 0),
            output_tokens=usage.output_tokens or 0,
            raw_text=text,
        )
