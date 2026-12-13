from dataclasses import dataclass, field


@dataclass
class LLMResult:
    data: dict
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    raw_text: str = ""


@dataclass
class STTResult:
    text: str
    model: str
    seconds: float = 0.0


@dataclass
class TTSResult:
    audio: bytes
    mime: str
    model: str
    characters: int = 0
    extra: dict = field(default_factory=dict)


class ProviderError(RuntimeError):
    """Provayder javob bermadi yoki noto'g'ri javob qaytardi."""
