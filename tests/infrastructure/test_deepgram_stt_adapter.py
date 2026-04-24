from types import SimpleNamespace

from app.domain.enums.language import Language
from app.infrastructure.adapters.deepgram_stt_adapter import (
    _extract_confidence,
    _extract_language,
)


class TestDeepgramSTTAdapterHelpers:
    def test_extract_confidence_supports_dict_words(self) -> None:
        """Confidence must be averaged when Deepgram words arrive as dicts."""
        words = [
            {"word": "Hola", "confidence": 0.9},
            {"word": "mundo", "confidence": 0.7},
        ]

        result = _extract_confidence(words)

        assert result == 0.8

    def test_extract_confidence_supports_object_words(self) -> None:
        """Confidence must also work with SDK objects exposing .confidence."""
        words = [
            SimpleNamespace(confidence=0.6),
            SimpleNamespace(confidence=1.0),
        ]

        result = _extract_confidence(words)

        assert result == 0.8

    def test_extract_language_uses_languages_list_when_language_attr_missing(self) -> None:
        """Language must be read from Deepgram's languages list fallback."""
        message = SimpleNamespace(languages=["es"])

        result = _extract_language(message)

        assert result == Language.SPANISH