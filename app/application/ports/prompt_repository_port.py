from abc import ABC, abstractmethod

from app.domain.enums.language import Language


class PromptRepositoryPort(ABC):
    """
    Port (interface) for loading prompts by type and language.

    Decouples the application layer from how prompts are stored
    (filesystem, database, remote service, …).
    """

    @abstractmethod
    def get_classification_prompt(self, language: Language) -> str:
        """
        Return the intent classification system prompt for the given language.

        Args:
            language: The detected language of the conversation.

        Returns:
            The classification prompt as a plain string.
        """
        ...

    @abstractmethod
    def get_response_prompt(self, language: Language) -> str:
        """
        Return the response generation system prompt for the given language.

        Args:
            language: The detected language of the conversation.

        Returns:
            The response prompt as a plain string.
        """
        ...
