from datetime import datetime

import pytest

from second_brain.inbox import MAX_NOTE_CHARS, save_to_inbox
from second_brain.vault import INBOX


def test_saves_an_inbox_note_and_commits(vault):
    path = save_to_inbox(vault, "Priya prefers async updates.", source="web")
    assert path.startswith(f"{INBOX}/")
    note = vault.read(path)
    assert note.body == "Priya prefers async updates."
    assert note.meta["source"] == "web"
    assert vault._git("status", "--porcelain").strip() == ""
    assert "capture: saved" in vault._git("log", "-1", "--format=%s")


def test_two_saves_in_the_same_second_never_overwrite(vault):
    now = datetime(2026, 12, 9, 8, 0, 0)
    a = save_to_inbox(vault, "one", now=now)
    b = save_to_inbox(vault, "two", now=now)
    assert a != b
    assert vault.read(a).body == "one"


def test_empty_text_is_refused(vault):
    with pytest.raises(ValueError):
        save_to_inbox(vault, "   ")


def test_long_text_is_capped(vault):
    path = save_to_inbox(vault, "x" * (MAX_NOTE_CHARS + 500))
    assert len(vault.read(path).body) == MAX_NOTE_CHARS


def test_source_cannot_escape_the_inbox(vault):
    path = save_to_inbox(vault, "hi", source="../../evil")
    assert path.startswith(f"{INBOX}/")
    assert "/" not in path.removeprefix(f"{INBOX}/")
