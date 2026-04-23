import logging

from app.application.dtos.transcription_dto import TranscriptionDTO
from app.application.ports.intent_classifier_port import IntentClassifierPort
from app.application.ports.session_repository_port import SessionRepositoryPort
from app.domain.entities.session import Session
from app.domain.enums.intent import Intent
from app.domain.value_objects.transcript import Transcript

logger = logging.getLogger(__name__)


class HandleTranscriptionUseCase:
    """
    Use case: process an incoming transcription event from the STT layer.

    Responsibilities:
    1. Retrieve the session for the given session_id, or create it on first call.
    2. Record the transcript in the session history.
    3. If the transcript is final, classify its intent via the classifier port.
    4. Return the Intent so the caller (orchestrator) can decide next steps.
    """

    def __init__(
        self,
        session_repository: SessionRepositoryPort,
        intent_classifier: IntentClassifierPort,
    ) -> None:
        # Dependencies injected as ports; no concrete adapter leaks into this layer
        self._session_repository = session_repository
        self._intent_classifier = intent_classifier

    async def execute(
        self,
        session_id: str,
        transcription: TranscriptionDTO,
    ) -> Intent:
        """
        Process a transcription event for the given session.

        Args:
            session_id:    Unique identifier of the active session.
            transcription: DTO carrying the transcription data from the STT service.

        Returns:
            The classified Intent. Returns Intent.UNKNOWN for interim transcripts
            to avoid unnecessary LLM calls while the user is still speaking.
        """
        # Load the existing session or create a fresh one on the first transcript
        session = self._session_repository.find_by_id(session_id)
        if session is None:
            logger.info("Creating new session", extra={"session_id": session_id})
            session = Session(session_id=session_id)

        # Build the immutable value object and append it to session history
        transcript = Transcript(
            text=transcription.text,
            language=transcription.language,
            is_final=transcription.is_final,
            confidence=transcription.confidence,
        )
        session.add_transcript(transcript)
        self._session_repository.save(session)

        # Skip intent classification for interim (non-final) transcripts
        if not transcription.is_final:
            logger.debug(
                "Interim transcript, skipping classification",
                extra={"session_id": session_id, "text": transcription.text},
            )
            return Intent.UNKNOWN

        # Classify the intent of the confirmed final transcript
        logger.info(
            "Classifying final transcript",
            extra={"session_id": session_id, "text": transcription.text},
        )
        intent = await self._intent_classifier.classify(
            transcription.text,
            transcription.language,
        )
        logger.info(
            "Intent classified",
            extra={"session_id": session_id, "intent": intent.value},
        )
        return intent
