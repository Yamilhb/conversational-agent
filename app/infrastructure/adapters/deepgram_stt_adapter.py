import asyncio
import logging
from typing import Any, Awaitable, Callable, Optional

from deepgram import AsyncDeepgramClient
from deepgram.core.events import EventType
from deepgram.listen.v2.types import ListenV2FatalError, ListenV2TurnInfo

from app.application.dtos.transcription_dto import TranscriptionDTO
from app.application.ports.stt_port import STTPort
from app.domain.enums.language import Language

logger = logging.getLogger(__name__)

# Only emit to the application layer for events that represent a complete turn
_FINAL_EVENTS = frozenset({"EndOfTurn"})
# Emit but mark as interim for events that may still change
_INTERIM_EVENTS = frozenset({"Update", "StartOfTurn", "EagerEndOfTurn", "TurnResumed"})


def _map_language(raw: Optional[str]) -> Language:
    """
    Normalise a Deepgram language tag to the domain Language enum.

    Deepgram returns BCP-47 tags (e.g. "en-US", "es-ES"). We match on
    the two-letter prefix so regional variants are handled transparently.

    Args:
        raw: The raw language string from the Deepgram response, or None.

    Returns:
        The matching Language enum value, or Language.UNKNOWN.
    """
    if not raw:
        return Language.UNKNOWN
    if raw.startswith("en"):
        return Language.ENGLISH
    if raw.startswith("es"):
        return Language.SPANISH
    return Language.UNKNOWN


class DeepgramSTTAdapter(STTPort):
    """
    Infrastructure adapter for Deepgram's Flux v2 streaming transcription API.

    Implements STTPort so the application layer is fully decoupled from the
    Deepgram SDK. One instance is created per WebSocket session.

    Uses deepgram-sdk v6 async context manager pattern: the connection is kept
    open between start_session() and end_session() via manual __aenter__/__aexit__,
    and inbound messages are processed on a background asyncio task.
    """

    def __init__(self, api_key: str, model: str, language: str) -> None:
        """
        Initialise the adapter with Deepgram credentials and model options.

        Args:
            api_key:  The Deepgram API key from application settings.
            model:    The Deepgram model identifier (e.g. "flux-general-multi").
            language: Kept for interface compatibility; language detection is
                      automatic with Flux models and not passed to v2 connect.
        """
        self._api_key = api_key
        self._model = model
        self._language = language
        self._socket: Any = None
        self._cm: Any = None
        self._listen_task: Optional[asyncio.Task] = None  # type: ignore[type-arg]

    async def start_session(
        self,
        on_transcript: Callable[[TranscriptionDTO], Awaitable[None]],
    ) -> None:
        """
        Open a Deepgram v2 streaming connection and register the transcript callback.

        The connection context manager is entered manually so the socket stays
        open across multiple send_audio() calls. A background asyncio task drives
        the SDK's start_listening() loop which fires MESSAGE events.

        Args:
            on_transcript: Async callback invoked for every EndOfTurn transcript.
        """
        logger.info("Starting Deepgram v2 streaming session (model=%s)", self._model)

        client = AsyncDeepgramClient(api_key=self._api_key)

        # Enter the async context manager manually so the connection stays open
        # outside of a single `async with` block.
        self._cm = client.listen.v2.connect(
            model=self._model,
            encoding="linear16",
            sample_rate=16000,
        )
        self._socket = await self._cm.__aenter__()

        async def _on_message(message: Any) -> None:
            if isinstance(message, ListenV2TurnInfo):
                text = message.transcript.strip()
                if not text:
                    return

                event = message.event
                if event not in _FINAL_EVENTS and event not in _INTERIM_EVENTS:
                    return

                is_final = event in _FINAL_EVENTS

                # language may be present as an undocumented extra field on Flux
                raw_lang: Optional[str] = getattr(message, "language", None)
                language = _map_language(raw_lang)

                confidence = 0.0
                if message.words:
                    confidence = sum(w.confidence for w in message.words) / len(message.words)

                dto = TranscriptionDTO(
                    text=text,
                    language=language,
                    is_final=is_final,
                    confidence=confidence,
                )
                logger.debug(
                    "Transcript received",
                    extra={"text": text, "event": event, "is_final": is_final},
                )
                await on_transcript(dto)

            elif isinstance(message, ListenV2FatalError):
                logger.error("Deepgram fatal error: %s", message)

        self._socket.on(EventType.MESSAGE, _on_message)

        # Drive the receive loop in a background task; it exits when the
        # connection closes or an error occurs.
        self._listen_task = asyncio.create_task(self._socket.start_listening())
        logger.info("Deepgram v2 streaming session started")

    async def send_audio(self, audio_chunk: bytes) -> None:
        """
        Forward a raw audio chunk to the active Deepgram connection.

        Args:
            audio_chunk: Raw audio bytes (linear16 PCM) from the client.
        """
        if self._socket is None:
            logger.warning("send_audio called before start_session — chunk dropped")
            return
        await self._socket.send_media(audio_chunk)

    async def end_session(self) -> None:
        """
        Gracefully close the Deepgram v2 connection and release resources.

        Sends a CloseStream signal, cancels the background listener task,
        and exits the SDK context manager.
        """
        if self._socket is None:
            return

        logger.info("Ending Deepgram v2 streaming session")

        try:
            await self._socket.send_close_stream()
        except Exception:
            logger.debug("send_close_stream failed — connection may already be closed")

        if self._listen_task and not self._listen_task.done():
            self._listen_task.cancel()
            try:
                await self._listen_task
            except (asyncio.CancelledError, Exception):
                pass

        if self._cm is not None:
            try:
                await self._cm.__aexit__(None, None, None)
            except Exception:
                logger.debug("Context manager exit raised — ignoring")

        self._socket = None
        self._cm = None
        self._listen_task = None
