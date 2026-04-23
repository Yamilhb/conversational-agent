from abc import ABC, abstractmethod


class LLMPort(ABC):
    """
    Port (interface) for Large Language Model text generation.

    The application layer depends on this abstraction only. Infrastructure
    provides concrete implementations (e.g. OpenAILLMAdapter).
    Used both for response generation and, indirectly, for intent classification.
    """

    @abstractmethod
    async def generate(self, system_prompt: str, user_message: str) -> str:
        """
        Generate a text completion from the LLM.

        Args:
            system_prompt: Instruction that defines the model's role and behaviour.
            user_message:  The user's input text to respond to.

        Returns:
            The model's plain-text response.
        """
        ...
