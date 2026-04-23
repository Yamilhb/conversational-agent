import logging

from app.application.dtos.agent_response_dto import AgentResponseDTO
from app.application.dtos.transcription_dto import TranscriptionDTO
from app.application.ports.llm_port import LLMPort
from app.application.ports.prompt_repository_port import PromptRepositoryPort
from app.application.ports.session_repository_port import SessionRepositoryPort
from app.domain.enums.intent import Intent
from app.domain.enums.language import Language

logger = logging.getLogger(__name__)


class GenerateResponseUseCase:
    """
    Use case: generate a text response when the agent decides it must reply.

    Called only after the intent has been determined to be QUESTION or PROBLEM.
    Selects the appropriate prompt by language, then delegates generation to
    the LLM port.
    """

    def __init__(
        self,
        llm: LLMPort,
        session_repository: SessionRepositoryPort,
        prompt_repository: PromptRepositoryPort,
    ) -> None:
        # Dependencies injected as ports; no concrete adapter leaks into this layer
        self._llm = llm
        self._session_repository = session_repository
        self._prompt_repository = prompt_repository

    async def execute(
        self,
        session_id: str,
        transcription: TranscriptionDTO,
        intent: Intent,
    ) -> AgentResponseDTO:
        """
        Generate a response for the given transcription and intent.

        Args:
            session_id:    Unique identifier of the active session.
            transcription: The final transcript that triggered the response.
            intent:        The classified intent (QUESTION or PROBLEM).

        Returns:
            An AgentResponseDTO with the generated text and metadata.
        """
        # Resolve the response language, falling back to English when unknown
        language = transcription.language
        if language == Language.UNKNOWN:
            logger.warning(
                "Language unknown, defaulting to English for response",
                extra={"session_id": session_id},
            )
            language = Language.ENGLISH

        # Load the language-appropriate response prompt from the repository
        system_prompt = self._prompt_repository.get_response_prompt(language)

        logger.info(
            "Generating LLM response",
            extra={
                "session_id": session_id,
                "language": language.value,
                "intent": intent.value,
            },
        )

        # Delegate text generation to the LLM port
        response_text = await self._llm.generate(
            system_prompt=system_prompt,
            user_message=transcription.text,
        )

        logger.info(
            "Response generated",
            extra={
                "session_id": session_id,
                "response_length": len(response_text),
            },
        )

        return AgentResponseDTO(
            text=response_text,
            language=language,
            intent=intent,
            session_id=session_id,
        )
