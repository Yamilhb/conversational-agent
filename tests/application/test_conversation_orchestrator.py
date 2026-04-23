import pytest
from unittest.mock import AsyncMock

from app.application.dtos.agent_response_dto import AgentResponseDTO
from app.application.dtos.transcription_dto import TranscriptionDTO
from app.application.services.conversation_orchestrator import ConversationOrchestrator
from app.domain.enums.intent import Intent
from app.domain.enums.language import Language


def _make_orchestrator(
    intent: Intent,
    response: AgentResponseDTO | None = None,
) -> ConversationOrchestrator:
    """Helper that builds an orchestrator with pre-configured mock use cases."""
    handle = AsyncMock()
    handle.execute.return_value = intent

    generate = AsyncMock()
    generate.execute.return_value = response

    return ConversationOrchestrator(
        handle_transcription=handle,
        generate_response=generate,
    )


@pytest.fixture
def sample_dto() -> TranscriptionDTO:
    return TranscriptionDTO(
        text="How do I reset my password?",
        language=Language.ENGLISH,
        is_final=True,
    )


@pytest.fixture
def sample_response() -> AgentResponseDTO:
    return AgentResponseDTO(
        text="You can reset it via the settings page.",
        language=Language.ENGLISH,
        intent=Intent.QUESTION,
        session_id="s1",
    )


class TestConversationOrchestrator:
    @pytest.mark.asyncio
    async def test_returns_response_for_question(
        self,
        sample_dto: TranscriptionDTO,
        sample_response: AgentResponseDTO,
    ) -> None:
        """QUESTION intent must produce a response."""
        orchestrator = _make_orchestrator(Intent.QUESTION, sample_response)

        result = await orchestrator.process_transcription("s1", sample_dto)

        assert result is sample_response

    @pytest.mark.asyncio
    async def test_returns_response_for_problem(
        self,
        sample_dto: TranscriptionDTO,
        sample_response: AgentResponseDTO,
    ) -> None:
        """PROBLEM intent must produce a response."""
        orchestrator = _make_orchestrator(Intent.PROBLEM, sample_response)

        result = await orchestrator.process_transcription("s1", sample_dto)

        assert result is sample_response

    @pytest.mark.asyncio
    async def test_returns_none_for_explanation(
        self,
        sample_dto: TranscriptionDTO,
    ) -> None:
        """EXPLANATION intent must not trigger response generation."""
        orchestrator = _make_orchestrator(Intent.EXPLANATION)

        result = await orchestrator.process_transcription("s1", sample_dto)

        assert result is None
        orchestrator._generate_response.execute.assert_not_called()

    @pytest.mark.asyncio
    async def test_returns_none_for_response_intent(
        self,
        sample_dto: TranscriptionDTO,
    ) -> None:
        """RESPONSE intent (user answering) must not trigger response generation."""
        orchestrator = _make_orchestrator(Intent.RESPONSE)

        result = await orchestrator.process_transcription("s1", sample_dto)

        assert result is None
        orchestrator._generate_response.execute.assert_not_called()

    @pytest.mark.asyncio
    async def test_returns_none_for_unknown_intent(
        self,
        sample_dto: TranscriptionDTO,
    ) -> None:
        """UNKNOWN intent (interim transcript) must not trigger response generation."""
        orchestrator = _make_orchestrator(Intent.UNKNOWN)

        result = await orchestrator.process_transcription("s1", sample_dto)

        assert result is None
