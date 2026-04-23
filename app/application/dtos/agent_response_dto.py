from dataclasses import dataclass

from app.domain.enums.intent import Intent
from app.domain.enums.language import Language


@dataclass
class AgentResponseDTO:
    """
    Data Transfer Object carrying the agent's generated reply back to the
    infrastructure layer (WebSocket controller) after a use case completes.

    Attributes:
        text:       The generated plain-text response.
        language:   The language of the response (mirrors the session language).
        intent:     The intent that triggered this response.
        session_id: The session this response belongs to.
    """

    text: str
    language: Language
    intent: Intent
    session_id: str
