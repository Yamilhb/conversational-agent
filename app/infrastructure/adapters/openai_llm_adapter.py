import logging

from openai import AsyncOpenAI

from app.application.ports.llm_port import LLMPort

logger = logging.getLogger(__name__)


class OpenAILLMAdapter(LLMPort):
    """
    Infrastructure adapter for LLM text generation via the OpenAI Chat API.

    Implements LLMPort so the application layer never imports the OpenAI SDK.
    The configurable base_url allows swapping to any OpenAI-compatible provider
    (e.g. Azure OpenAI, local Ollama, Groq) without changing application code.
    """

    def __init__(self, api_key: str, model: str, base_url: str) -> None:
        """
        Initialise the adapter with credentials and model configuration.

        Args:
            api_key:  The API key for the LLM provider (from settings).
            model:    The model identifier (e.g. "gpt-4o-mini").
            base_url: The API base URL; enables OpenAI-compatible providers.
        """
        # AsyncOpenAI enables non-blocking calls within the FastAPI event loop
        self._client = AsyncOpenAI(api_key=api_key, base_url=base_url)
        self._model = model

    async def generate(self, system_prompt: str, user_message: str) -> str:
        """
        Call the LLM to generate a text response for the given input.

        Builds a standard chat-completions request with a system and user turn.

        Args:
            system_prompt: Instruction that shapes the model's behaviour.
            user_message:  The user's transcribed utterance to respond to.

        Returns:
            The model's plain-text response string.
        """
        logger.debug(
            "Calling LLM",
            extra={"model": self._model, "input_length": len(user_message)},
        )

        # Use the chat completions endpoint following OpenAI's message format
        completion = await self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            temperature=0.7,
        )

        # Extract the first choice's text content; default to empty string if absent
        text: str = completion.choices[0].message.content or ""
        logger.debug("LLM response received", extra={"output_length": len(text)})
        return text
