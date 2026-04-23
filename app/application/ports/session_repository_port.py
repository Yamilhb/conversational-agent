from abc import ABC, abstractmethod
from typing import Optional

from app.domain.entities.session import Session


class SessionRepositoryPort(ABC):
    """
    Port (interface) for session state persistence.

    For the MVP the implementation is in-memory only. Future implementations
    (Redis, database) can be swapped in without touching the application layer.
    """

    @abstractmethod
    def save(self, session: Session) -> None:
        """
        Persist (insert or update) a session in the repository.

        Args:
            session: The session entity to store.
        """
        ...

    @abstractmethod
    def find_by_id(self, session_id: str) -> Optional[Session]:
        """
        Retrieve a session by its unique identifier.

        Args:
            session_id: The session's unique identifier.

        Returns:
            The Session if found, or None if it does not exist.
        """
        ...

    @abstractmethod
    def delete(self, session_id: str) -> None:
        """
        Remove a session from the repository when the connection closes.

        Args:
            session_id: The session's unique identifier to remove.
        """
        ...
