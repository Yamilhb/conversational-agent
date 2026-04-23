import pytest

from app.domain.entities.session import Session
from app.domain.enums.language import Language
from app.domain.enums.intent import Intent
from app.domain.value_objects.transcript import Transcript
from app.application.dtos.transcription_dto import TranscriptionDTO


# ── Domain fixtures ──────────────────────────────────────────────────────────

@pytest.fixture
def english_session() -> Session:
    """A fresh session with English as the detected language."""
    return Session(session_id="test-session-en", language=Language.ENGLISH)


@pytest.fixture
def spanish_session() -> Session:
    """A fresh session with Spanish as the detected language."""
    return Session(session_id="test-session-es", language=Language.SPANISH)


@pytest.fixture
def final_question_dto() -> TranscriptionDTO:
    """A final English transcription that contains a question."""
    return TranscriptionDTO(
        text="How do I reset my password?",
        language=Language.ENGLISH,
        is_final=True,
        confidence=0.95,
    )


@pytest.fixture
def interim_transcript_dto() -> TranscriptionDTO:
    """An interim (non-final) transcription event."""
    return TranscriptionDTO(
        text="How do I",
        language=Language.ENGLISH,
        is_final=False,
        confidence=0.70,
    )


@pytest.fixture
def final_transcript() -> Transcript:
    """A final English Transcript value object."""
    return Transcript(
        text="How do I reset my password?",
        language=Language.ENGLISH,
        is_final=True,
        confidence=0.95,
    )
