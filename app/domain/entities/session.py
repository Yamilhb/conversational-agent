from __future__ import annotations

from dataclasses import dataclass, field

from app.domain.enums.language import Language
from app.domain.value_objects.transcript import Transcript


@dataclass
class Session:
    """
    Aggregate root that represents a single voice conversation session.

    Holds the ordered transcript history and the detected language for
    one WebSocket connection. Sessions are ephemeral: they live in RAM
    only and are discarded when the connection closes.

    Attributes:
        session_id:  Unique identifier assigned by the WebSocket controller.
        language:    The primary language detected so far in this session.
        transcripts: Ordered list of all Transcript value objects received.
    """

    session_id: str
    language: Language = Language.UNKNOWN
    transcripts: list[Transcript] = field(default_factory=list)

    def add_transcript(self, transcript: Transcript) -> None:
        """
        Append a transcript to the session history.

        Also promotes the session language when the transcript carries a
        known language, so the session always reflects the most recently
        detected language.

        Args:
            transcript: The Transcript value object to record.
        """
        self.transcripts.append(transcript)

        # Update session language only when the transcript provides a known value
        if transcript.language != Language.UNKNOWN:
            self.language = transcript.language

    def get_last_final_transcript(self) -> Transcript | None:
        """
        Return the most recent final (confirmed) transcript, or None.

        Iterates in reverse to avoid scanning the entire history on every call.
        """
        for transcript in reversed(self.transcripts):
            if transcript.is_final:
                return transcript
        return None
