from dataclasses import dataclass

from app.domain.enums.language import Language


@dataclass
class TranscriptionDTO:
    """
    Data Transfer Object carrying a transcription event from the STT adapter
    into the application use cases.

    Attributes:
        text:       The transcribed text.
        language:   The language detected for this segment.
        is_final:   True when the STT service has confirmed the utterance.
        confidence: Confidence score from the STT provider (0.0–1.0).
    """

    text: str
    language: Language
    is_final: bool
    confidence: float = 0.0
