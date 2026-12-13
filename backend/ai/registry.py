from functools import lru_cache

from django.conf import settings


@lru_cache(maxsize=None)
def _llm(name: str):
    if name == "fake":
        from ai.providers.fake import FakeLLM

        return FakeLLM()
    if name == "anthropic":
        from ai.providers.anthropic import AnthropicLLM

        return AnthropicLLM()
    raise ValueError(f"Noma'lum LLM_PROVIDER: {name}")


@lru_cache(maxsize=None)
def _stt(name: str):
    if name == "fake":
        from ai.providers.fake import FakeSTT

        return FakeSTT()
    if name == "openai":
        from ai.providers.openai_audio import OpenAISTT

        return OpenAISTT()
    raise ValueError(f"Noma'lum STT_PROVIDER: {name}")


@lru_cache(maxsize=None)
def _tts(name: str):
    if name == "fake":
        from ai.providers.fake import FakeTTS

        return FakeTTS()
    if name == "openai_compatible":
        from ai.providers.openai_audio import OpenAICompatibleTTS

        return OpenAICompatibleTTS()
    raise ValueError(f"Noma'lum TTS_PROVIDER: {name}")


def get_llm():
    return _llm(settings.LLM_PROVIDER)


def get_stt():
    return _stt(settings.STT_PROVIDER)


def get_tts():
    return _tts(settings.TTS_PROVIDER)


def reset_cache():
    _llm.cache_clear()
    _stt.cache_clear()
    _tts.cache_clear()
