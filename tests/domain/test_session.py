from app.domain.entities.session import Session
from app.domain.enums.language import Language
from app.domain.value_objects.transcript import Transcript


class TestSessionAddTranscript:
    def test_adds_transcript_to_history(self) -> None:
        """add_transcript should append the transcript to the session list."""
        session = Session(session_id="s1")
        transcript = Transcript(
            text="Hello", language=Language.ENGLISH, is_final=True
        )

        session.add_transcript(transcript)

        assert len(session.transcripts) == 1
        assert session.transcripts[0] is transcript

    def test_updates_language_when_known(self) -> None:
        """Session language should be updated when the transcript carries a known language."""
        session = Session(session_id="s1")  # starts as UNKNOWN
        transcript = Transcript(
            text="Hola", language=Language.SPANISH, is_final=True
        )

        session.add_transcript(transcript)

        assert session.language == Language.SPANISH

    def test_does_not_override_language_with_unknown(self) -> None:
        """Session language must not be reset when a transcript has UNKNOWN language."""
        session = Session(session_id="s1", language=Language.ENGLISH)
        transcript = Transcript(
            text="...", language=Language.UNKNOWN, is_final=False
        )

        session.add_transcript(transcript)

        assert session.language == Language.ENGLISH


class TestSessionGetLastFinalTranscript:
    def test_returns_none_when_no_transcripts(self) -> None:
        """Should return None when the session has no transcripts yet."""
        session = Session(session_id="s1")
        assert session.get_last_final_transcript() is None

    def test_returns_none_when_only_interim(self) -> None:
        """Should return None when only interim transcripts exist."""
        session = Session(session_id="s1")
        session.add_transcript(
            Transcript(text="Hello", language=Language.ENGLISH, is_final=False)
        )
        assert session.get_last_final_transcript() is None

    def test_returns_most_recent_final(self) -> None:
        """Should return the last final transcript, not the first one."""
        session = Session(session_id="s1")
        first = Transcript(text="First", language=Language.ENGLISH, is_final=True)
        second = Transcript(text="Second", language=Language.ENGLISH, is_final=True)
        session.add_transcript(first)
        session.add_transcript(second)

        result = session.get_last_final_transcript()

        assert result is second
