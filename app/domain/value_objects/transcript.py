from dataclasses import dataclass

from app.domain.enums.language import Language


@dataclass(frozen=True)
class Transcript:
    """
    Immutable value object representing a single piece of transcribed text.

    Marked frozen so it can be safely added to collections without
    accidental mutation after the fact.

    Attributes:
        text:       The transcribed text from the STT service.
        language:   The language detected for this transcript segment.
        is_final:   True when the STT service has confirmed the utterance
                    (no further revisions expected); False for interim results.
        confidence: Confidence score reported by the STT service (0.0–1.0).
    """

    text: str
    language: Language
    is_final: bool
    confidence: float = 0.0
