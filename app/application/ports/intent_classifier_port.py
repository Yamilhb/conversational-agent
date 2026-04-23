from abc import ABC, abstractmethod

from app.domain.enums.intent import Intent
from app.domain.enums.language import Language


class IntentClassifierPort(ABC):
    """
    Port (interface) for classifying the intent of a user's utterance.

    Hides the classification mechanism (LLM call, rule engine, ML model, …)
    from the application layer. Infrastructure provides the implementation.
    """

    @abstractmethod
    async def classify(self, text: str, language: Language) -> Intent:
        """
        Classify the intent of the given transcribed text.

        Args:
            text:     The user's final transcribed utterance.
            language: The detected language, used to select the right prompt.

        Returns:
            The classified Intent enum value.
        """
        ...
