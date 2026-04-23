from app.domain.entities.session import Session
from app.domain.enums.language import Language
from app.infrastructure.repositories.in_memory_session_repository import InMemorySessionRepository


class TestInMemorySessionRepository:
    def _make_repo(self) -> InMemorySessionRepository:
        return InMemorySessionRepository()

    def test_save_and_find(self) -> None:
        """A saved session must be retrievable by its session_id."""
        repo = self._make_repo()
        session = Session(session_id="abc", language=Language.ENGLISH)

        repo.save(session)
        result = repo.find_by_id("abc")

        assert result is session

    def test_find_returns_none_for_missing_session(self) -> None:
        """find_by_id must return None when the session does not exist."""
        repo = self._make_repo()
        assert repo.find_by_id("nonexistent") is None

    def test_save_overwrites_existing_session(self) -> None:
        """Saving a session with the same id must replace the previous entry."""
        repo = self._make_repo()
        original = Session(session_id="s1", language=Language.ENGLISH)
        updated = Session(session_id="s1", language=Language.SPANISH)

        repo.save(original)
        repo.save(updated)

        assert repo.find_by_id("s1") is updated

    def test_delete_removes_session(self) -> None:
        """After deletion the session must no longer be findable."""
        repo = self._make_repo()
        session = Session(session_id="s1")
        repo.save(session)

        repo.delete("s1")

        assert repo.find_by_id("s1") is None

    def test_delete_nonexistent_does_not_raise(self) -> None:
        """Deleting a session that does not exist must not raise an exception."""
        repo = self._make_repo()
        repo.delete("ghost-session")  # should not raise
