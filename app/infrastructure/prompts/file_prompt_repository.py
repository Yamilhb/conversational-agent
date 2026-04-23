import logging
from pathlib import Path

from app.application.ports.prompt_repository_port import PromptRepositoryPort
from app.domain.enums.language import Language

logger = logging.getLogger(__name__)

# Maps each Language to the corresponding prompt file name.
# Extend these dicts when adding support for new languages.
_CLASSIFICATION_FILES: dict[Language, str] = {
    Language.ENGLISH: "classification_en.txt",
    Language.SPANISH: "classification_es.txt",
}

_RESPONSE_FILES: dict[Language, str] = {
    Language.ENGLISH: "response_en.txt",
    Language.SPANISH: "response_es.txt",
}


class FilePromptRepository(PromptRepositoryPort):
    """
    Infrastructure adapter that loads prompts from plain .txt files on disk.

    Implements PromptRepositoryPort, keeping the application layer fully
    decoupled from the filesystem. Files are read lazily and then cached
    in memory to avoid redundant I/O during a session.
    """

    def __init__(self, prompts_dir: str) -> None:
        """
        Initialise the repository pointing at the prompts directory.

        Args:
            prompts_dir: Path to the directory containing prompt .txt files,
                         relative to the project root (e.g. "prompts").
        """
        self._prompts_dir = Path(prompts_dir)
        # In-memory cache keyed by filename to avoid repeated disk reads
        self._cache: dict[str, str] = {}

    def _load(self, filename: str) -> str:
        """
        Load a prompt file, returning the cached version when available.

        Args:
            filename: The name of the .txt file inside prompts_dir.

        Returns:
            The full file contents as a plain string.

        Raises:
            FileNotFoundError: If the prompt file does not exist on disk.
        """
        if filename in self._cache:
            # Serve from cache to avoid repeated disk I/O
            return self._cache[filename]

        path = self._prompts_dir / filename
        logger.debug("Loading prompt file", extra={"path": str(path)})
        content = path.read_text(encoding="utf-8")
        self._cache[filename] = content
        return content

    def get_classification_prompt(self, language: Language) -> str:
        """
        Return the intent classification prompt for the given language.

        Falls back to English for any language not in the mapping,
        so the system degrades gracefully on unsupported languages.

        Args:
            language: The detected language of the conversation.

        Returns:
            The classification prompt text.
        """
        filename = _CLASSIFICATION_FILES.get(
            language, _CLASSIFICATION_FILES[Language.ENGLISH]
        )
        return self._load(filename)

    def get_response_prompt(self, language: Language) -> str:
        """
        Return the response generation prompt for the given language.

        Falls back to English for any language not in the mapping.

        Args:
            language: The detected language of the conversation.

        Returns:
            The response prompt text.
        """
        filename = _RESPONSE_FILES.get(language, _RESPONSE_FILES[Language.ENGLISH])
        return self._load(filename)
