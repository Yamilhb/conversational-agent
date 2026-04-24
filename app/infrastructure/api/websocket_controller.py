import json
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.application.dtos.transcription_dto import TranscriptionDTO
from app.application.ports.session_repository_port import SessionRepositoryPort
from app.application.services.conversation_orchestrator import ConversationOrchestrator
from app.infrastructure.adapters.deepgram_stt_adapter import DeepgramSTTAdapter

logger = logging.getLogger(__name__)


def build_websocket_router(
    orchestrator: ConversationOrchestrator,
    deepgram_api_key: str,
    deepgram_model: str,
    deepgram_language: str,
    session_repository: SessionRepositoryPort,
) -> APIRouter:
    """
    Build and return a FastAPI APIRouter containing the WebSocket endpoint.

    Dependencies are injected as parameters so the controller stays thin and
    testable without global state or direct imports from app.infrastructure.

    Args:
        orchestrator:      Application service that drives the conversation flow.
        deepgram_api_key:  API key used to create per-session Deepgram adapters.
        deepgram_model:    Deepgram model identifier (e.g. "nova-2").
        deepgram_language: Deepgram language setting (e.g. "multi").
        session_repository: Used to clean up session state on disconnect.

    Returns:
        An APIRouter with the /ws/{session_id} endpoint registered.
    """
    router = APIRouter()

    @router.websocket("/ws/{session_id}")
    async def websocket_endpoint(websocket: WebSocket, session_id: str) -> None:
        """
        WebSocket endpoint: manages the full lifecycle of a voice session.

        Streaming flow:
        1. Accept the WebSocket connection from the local client.
        2. Create a Deepgram STT adapter dedicated to this session.
        3. Register an async transcript callback that calls the orchestrator.
        4. Loop: receive audio bytes from the client → forward to Deepgram.
        5. When the orchestrator produces a response, send it back as text.
        6. On disconnect or error, close Deepgram and clean up the session.

        Args:
            websocket:  The FastAPI WebSocket connection from the client.
            session_id: Path parameter used as the unique session identifier.
        """
        await websocket.accept()
        logger.info("WebSocket connection accepted", extra={"session_id": session_id})

        # Create a fresh Deepgram adapter scoped to this session
        stt_adapter = DeepgramSTTAdapter(
            api_key=deepgram_api_key,
            model=deepgram_model,
            language=deepgram_language,
        )

        async def on_transcript(transcription: TranscriptionDTO) -> None:
            """
            Callback invoked by the STT adapter for every transcript event.

            Always forwards the transcript to the client (for live display),
            then delegates to the orchestrator; sends the agent response when
            the orchestrator decides a reply is needed.
            """
            # Forward every transcript to the frontend (interim + final)
            await websocket.send_text(
                json.dumps({
                    "type": "transcript",
                    "text": transcription.text,
                    "is_final": transcription.is_final,
                })
            )

            # Let the orchestrator classify and optionally generate a response
            response = await orchestrator.process_transcription(
                session_id, transcription
            )
            if response is not None:
                logger.info(
                    "Sending response to client",
                    extra={
                        "session_id": session_id,
                        "text_length": len(response.text),
                    },
                )
                await websocket.send_text(
                    json.dumps({"type": "response", "text": response.text})
                )

        # Open the Deepgram connection before entering the audio receive loop
        await stt_adapter.start_session(on_transcript)

        try:
            while True:
                # Block until the client sends the next audio chunk
                audio_chunk: bytes = await websocket.receive_bytes()
                logger.debug("Audio chunk received from browser: %d bytes", len(audio_chunk))
                # Forward raw bytes to Deepgram without any transformation
                await stt_adapter.send_audio(audio_chunk)

        except WebSocketDisconnect:
            logger.info(
                "WebSocket disconnected", extra={"session_id": session_id}
            )
        except Exception as exc:
            logger.error(
                "Unexpected error in WebSocket session",
                extra={"session_id": session_id, "error": str(exc)},
                exc_info=True,
            )
        finally:
            # Always tear down the Deepgram connection and remove session data
            await stt_adapter.end_session()
            session_repository.delete(session_id)
            logger.info("Session cleaned up", extra={"session_id": session_id})

    return router
