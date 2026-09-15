from pathlib import Path

from nickel.models import DocumentSession
from nickel.recovery import RECOVERY_SCHEMA_VERSION, RecoveryService


def test_renamed_app_finds_legacy_recovery_drafts(tmp_path, monkeypatch):
    import nickel.recovery as recovery

    monkeypatch.setattr(recovery, "sys_platform", lambda: "linux")
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    assert recovery.default_recovery_directory() == tmp_path / "Nickel" / "recovery"
    legacy = tmp_path / "WType" / "recovery"
    legacy.mkdir(parents=True)
    session = DocumentSession()
    session.current_markdown = "Unsaved WType draft"
    RecoveryService(legacy).save(session)
    service = RecoveryService()
    assert service.directory == legacy
    assert service.pending()[0].markdown == session.current_markdown


def test_dirty_document_round_trips_through_recovery(tmp_path: Path) -> None:
    service = RecoveryService(tmp_path / "recovery")
    session = DocumentSession(
        document_id="draft-1",
        path=tmp_path / "notes.md",
        current_markdown="unsaved سلام",
        saved_markdown="saved",
    )

    saved = service.save(session)
    pending = service.pending()

    assert saved is not None
    assert saved.schema_version == RECOVERY_SCHEMA_VERSION
    assert pending == [saved]


def test_clean_document_removes_recovery(tmp_path: Path) -> None:
    service = RecoveryService(tmp_path / "recovery")
    session = DocumentSession(
        document_id="draft-2",
        current_markdown="changed",
        saved_markdown="saved",
    )
    service.save(session)
    session.saved_markdown = session.current_markdown

    assert service.save(session) is None
    assert service.pending() == []


def test_corrupt_and_future_records_are_ignored(tmp_path: Path) -> None:
    directory = tmp_path / "recovery"
    directory.mkdir()
    (directory / "broken.json").write_text("not json", encoding="utf-8")
    (directory / "future.json").write_text(
        '{"schema_version":999,"document_id":"future","source_path":null,'
        '"markdown":"x","saved_markdown":"","updated_at":1}',
        encoding="utf-8",
    )

    assert RecoveryService(directory).pending() == []
