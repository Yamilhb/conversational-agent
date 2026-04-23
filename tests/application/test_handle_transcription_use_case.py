import pytest
from unittest.mock import AsyncMock, MagicMock

from app.application.use_cases.handle_transcription_use_case import HandleTranscriptionUseCase
from app.application.dtos.transcription_dto import TranscriptionDTO
from app.domain.enums.intent import Intent
from app.domain.enums.language import Language
from app.domain.entities.session import Session


@pytest.fixture
def mock_session_repo() -> MagicMock:
    """Session repository mock that returns None (no existing session) by default."""
    repo = MagicMock()
    repo.find_by_id.return_value = None
    return repo


@pytest.fixture
def mock_classifier() -> AsyncMock:
    """Intent classifier mock that defaults to QUESTION."""
    classifier = AsyncMock()
    classifier.classify.return_value = Intent.QUESTION
    return classifier


@pytest.fixture
def use_case(mock_session_repo: MagicMock, mock_classifier: AsyncMock) -> HandleTranscriptionUseCase:
    return HandleTranscriptionUseCase(
        session_repository=mock_session_repo,
        intent_classifier=mock_classifier,
    )


class TestHandleTranscriptionUseCase:
    @pytest.mark.asyncio
    async def test_returns_unknown_for_interim_transcript(
        self,
        use_case: HandleTranscriptionUseCase,
        mock_classifier: AsyncMock,
    ) -> None:
        """Interim transcripts must not trigger the classifier."""
        dto = TranscriptionDTO(
            text="How do I", language=Language.ENGLISH, is_final=False
        )

        result = await use_case.execute("session-1", dto)

        assert result == Intent.UNKNOWN
        mock_classifier.classify.assert_not_called()

    @pytest.mark.asyncio
    async def test_classifies_final_transcript(
        self,
        use_case: HandleTranscriptionUseCase,
        mock_classifier: AsyncMock,
    ) -> None:
        """A final transcript must be forwarded to the classifier."""
        dto = TranscriptionDTO(
            text="How do I reset my password?",
            language=Language.ENGLISH,
            is_final=True,
        )

        result = await use_case.execute("session-1", dto)

        assert result == Intent.QUESTION
        mock_classifier.classify.assert_awaited_once_with(dto.text, dto.language)

    @pytest.mark.asyncio
    async def test_creates_new_session_when_missing(
        self,
        use_case: HandleTranscriptionUseCase,
        mock_session_repo: MagicMock,
    ) -> None:
        """A new session must be created and saved when none exists."""
        dto = TranscriptionDTO(
            text="My computer is broken", language=Language.ENGLISH, is_final=True
        )

        await use_case.execute("new-session", dto)

        mock_session_repo.save.assert_called_once()
        saved_session: Session = mock_session_repo.save.call_args[0][0]
        assert saved_session.session_id == "new-session"

    @pytest.mark.asyncio
    async def test_reuses_existing_session(
        self,
        use_case: HandleTranscriptionUseCase,
        mock_session_repo: MagicMock,
    ) -> None:
        """An existing session must be reused, not replaced."""
        existing = Session(session_id="s1", language=Language.ENGLISH)
        mock_session_repo.find_by_id.return_value = existing

        dto = TranscriptionDTO(
            text="What time is it?", language=Language.ENGLISH, is_final=True
        )
        await use_case.execute("s1", dto)

        saved: Session = mock_session_repo.save.call_args[0][0]
        assert saved is existing
