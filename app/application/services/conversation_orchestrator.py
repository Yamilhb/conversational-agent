import logging
from typing import Optional

from app.application.dtos.agent_response_dto import AgentResponseDTO
from app.application.dtos.transcription_dto import TranscriptionDTO
from app.application.use_cases.generate_response_use_case import GenerateResponseUseCase
from app.application.use_cases.handle_transcription_use_case import HandleTranscriptionUseCase
from app.domain.enums.intent import Intent

logger = logging.getLogger(__name__)

# The set of intents that require the agent to generate a reply.
# Business rule: respond only to questions and problems.
_ACTIONABLE_INTENTS: frozenset[Intent] = frozenset({Intent.QUESTION, Intent.PROBLEM})


class ConversationOrchestrator:
    """
    Application service that coordinates the full transcription → response flow.

    The WebSocket controller calls this single entry point for every transcript
    event. The orchestrator decides whether a response must be generated and
    returns it when needed, keeping the controller thin and free of business logic.
    """

    def __init__(
        self,
        handle_transcription: HandleTranscriptionUseCase,
        generate_response: GenerateResponseUseCase,
    ) -> None:
        # Both use cases are injected; no infrastructure concern leaks here
        self._handle_transcription = handle_transcription
        self._generate_response = generate_response

    async def process_transcription(
        self,
        session_id: str,
        transcription: TranscriptionDTO,
    ) -> Optional[AgentResponseDTO]:
        """
        Handle a transcription event end-to-end.

        Flow:
        1. Delegate to HandleTranscriptionUseCase (save + classify intent).
        2. If the intent is not actionable, return None immediately.
        3. Otherwise delegate to GenerateResponseUseCase and return the DTO.

        Args:
            session_id:    Unique identifier of the active session.
            transcription: DTO from the STT adapter.

        Returns:
            AgentResponseDTO if a response was generated, None otherwise.
        """
        # Step 1: persist the transcript and classify intent
        intent = await self._handle_transcription.execute(session_id, transcription)

        # Step 2: skip generation when the intent does not require a reply
        if intent not in _ACTIONABLE_INTENTS:
            logger.debug(
                "Intent not actionable, skipping response",
                extra={"session_id": session_id, "intent": intent.value},
            )
            return None

        # Step 3: intent is actionable — generate and return the agent response
        logger.info(
            "Actionable intent detected, generating response",
            extra={"session_id": session_id, "intent": intent.value},
        )
        return await self._generate_response.execute(session_id, transcription, intent)
