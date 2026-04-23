from abc import ABC, abstractmethod
from typing import Awaitable, Callable

from app.application.dtos.transcription_dto import TranscriptionDTO


class STTPort(ABC):
    """
    Port (interface) for Speech-to-Text streaming services.

    The application layer depends on this abstraction only. The infrastructure
    layer provides concrete implementations (e.g. DeepgramSTTAdapter).
    One instance is expected per active WebSocket session.
    """

    @abstractmethod
    async def start_session(
        self,
        on_transcript: Callable[[TranscriptionDTO], Awaitable[None]],
    ) -> None:
        """
        Open a streaming STT session and register the transcript callback.

        The callback is invoked by the adapter for every transcript event
        (both interim and final) received from the STT provider.

        Args:
            on_transcript: Async callable that receives a TranscriptionDTO
                           each time the STT service emits a result.
        """
        ...

    @abstractmethod
    async def send_audio(self, audio_chunk: bytes) -> None:
        """
        Forward a raw audio chunk to the active STT session.

        Args:
            audio_chunk: Raw audio bytes received from the client microphone.
        """
        ...

    @abstractmethod
    async def end_session(self) -> None:
        """
        Gracefully terminate the streaming STT session and release resources.
        """
        ...
