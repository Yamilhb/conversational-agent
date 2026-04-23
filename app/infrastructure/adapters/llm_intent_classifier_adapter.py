import logging

from app.application.ports.intent_classifier_port import IntentClassifierPort
from app.application.ports.llm_port import LLMPort
from app.application.ports.prompt_repository_port import PromptRepositoryPort
from app.domain.enums.intent import Intent
from app.domain.enums.language import Language

logger = logging.getLogger(__name__)

# Maps the LLM's raw text output to domain Intent values.
# Keys are normalised to lowercase to be resilient to minor model inconsistencies.
_INTENT_MAP: dict[str, Intent] = {
    "question": Intent.QUESTION,
    "problem": Intent.PROBLEM,
    "explanation": Intent.EXPLANATION,
    "response": Intent.RESPONSE,
}


class LLMIntentClassifierAdapter(IntentClassifierPort):
    """
    Infrastructure adapter that uses an LLM to classify user intent.

    Implements IntentClassifierPort by combining:
    - LLMPort: generates the classification label.
    - PromptRepositoryPort: supplies the language-appropriate system prompt.

    The classification prompt instructs the model to return a single label
    from a fixed vocabulary, making the output straightforward to parse.
    """

    def __init__(
        self,
        llm: LLMPort,
        prompt_repository: PromptRepositoryPort,
    ) -> None:
        """
        Initialise with the LLM and prompt repository ports.

        Args:
            llm:               Port used for LLM text generation.
            prompt_repository: Port used to load classification prompts by language.
        """
        # Both are ports — no concrete adapter is imported at this level
        self._llm = llm
        self._prompt_repository = prompt_repository

    async def classify(self, text: str, language: Language) -> Intent:
        """
        Use the LLM to classify the intent of the given utterance.

        Loads the language-specific classification prompt, calls the LLM,
        then maps the raw response text to a domain Intent enum value.

        Args:
            text:     The user's final transcribed utterance.
            language: Detected language; selects the appropriate prompt.

        Returns:
            The classified Intent. Falls back to Intent.UNKNOWN when the
            model returns an unrecognised label.
        """
        # Retrieve the prompt that instructs the LLM to output a single label
        system_prompt = self._prompt_repository.get_classification_prompt(language)

        logger.debug(
            "Classifying intent via LLM",
            extra={"language": language.value, "text": text},
        )

        # Ask the LLM for a single-word classification label
        raw_response = await self._llm.generate(
            system_prompt=system_prompt,
            user_message=text,
        )

        # Normalise: lowercase + strip whitespace to handle minor model variations
        normalised = raw_response.strip().lower()

        # Map the label to a domain enum; use UNKNOWN for any unexpected output
        intent = _INTENT_MAP.get(normalised, Intent.UNKNOWN)

        logger.info(
            "Intent classification result",
            extra={"raw": normalised, "intent": intent.value},
        )
        return intent
