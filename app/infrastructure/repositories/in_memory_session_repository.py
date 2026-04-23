import logging
from typing import Optional

from app.application.ports.session_repository_port import SessionRepositoryPort
from app.domain.entities.session import Session

logger = logging.getLogger(__name__)


class InMemorySessionRepository(SessionRepositoryPort):
    """
    In-memory implementation of SessionRepositoryPort.

    Stores sessions in a plain Python dict keyed by session_id.
    Sufficient for the single-process MVP; sessions are lost on server restart.

    To scale or persist sessions in the future, replace this class with a
    Redis-backed or database-backed adapter without touching the application layer.
    """

    def __init__(self) -> None:
        # Plain dict is enough for a single-process, in-memory MVP
        self._store: dict[str, Session] = {}

    def save(self, session: Session) -> None:
        """
        Insert or overwrite the given session in the store.

        Args:
            session: The session entity to persist.
        """
        self._store[session.session_id] = session
        logger.debug("Session saved", extra={"session_id": session.session_id})

    def find_by_id(self, session_id: str) -> Optional[Session]:
        """
        Look up a session by its unique identifier.

        Args:
            session_id: The session's unique identifier.

        Returns:
            The Session if found, or None if it does not exist.
        """
        session = self._store.get(session_id)
        if session is None:
            logger.debug("Session not found", extra={"session_id": session_id})
        return session

    def delete(self, session_id: str) -> None:
        """
        Remove a session from the store on connection close.

        Logs a warning instead of raising if the session does not exist,
        since a double-delete on error paths is not fatal.

        Args:
            session_id: The session's unique identifier to remove.
        """
        if session_id in self._store:
            del self._store[session_id]
            logger.info("Session deleted", extra={"session_id": session_id})
        else:
            logger.warning(
                "Attempted to delete non-existent session",
                extra={"session_id": session_id},
            )
