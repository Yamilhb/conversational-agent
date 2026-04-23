from enum import Enum


class Language(str, Enum):
    """
    Supported languages for transcription and agent responses.

    Using str as a mixin allows the value to be serialised directly
    (e.g. for logging or JSON output) without an extra .value call.
    """

    ENGLISH = "en"
    SPANISH = "es"
    UNKNOWN = "unknown"
