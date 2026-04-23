from enum import Enum


class Intent(str, Enum):
    """
    Possible intents detected in a user's spoken utterance.

    Business rule: the agent MUST respond only to QUESTION and PROBLEM.
    EXPLANATION and RESPONSE do not trigger an agent reply.
    UNKNOWN is used for interim transcripts or unrecognised classifier output.
    """

    QUESTION = "question"
    PROBLEM = "problem"
    EXPLANATION = "explanation"
    RESPONSE = "response"
    UNKNOWN = "unknown"
