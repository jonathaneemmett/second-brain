import pytest

from second_brain.tools import MAX_READ_CHARS, make_tools
from second_brain.vault import ARCHIVE, INBOX, NOTES, Note


def tools_by_name(vault):
    return {t.name: t for t in make_tools(vault)}


def test_there_is_no_tool_that_edits_moves_or_deletes(vault):
    names = set(tools_by_name(vault))
    assert names == {"capture_to_inbox", "search_notes", "read_note"}


def test_capture_writes_one_inbox_file(vault):
    out = tools_by_name(vault)["capture_to_inbox"].invoke({"text": "Call Dana"})
    assert out.startswith(f"Saved to {INBOX}/")
    assert len(vault.list_notes((INBOX,))) == 1


def test_capture_refuses_empty_text(vault):
    out = tools_by_name(vault)["capture_to_inbox"].invoke({"text": "   "})
    assert out.startswith("Error")
    assert vault.list_notes((INBOX,)) == []


def test_search_returns_paths_and_a_summary(seeded):
    out = tools_by_name(seeded)["search_notes"].invoke({"query": "pricing"})
    assert f"{NOTES}/Pricing Ideas.md: Annual billing" in out


def test_search_with_no_match_says_so(seeded):
    out = tools_by_name(seeded)["search_notes"].invoke({"query": "zzzz"})
    assert out == "No matching notes."


def test_read_returns_the_note_body(seeded):
    read = tools_by_name(seeded)["read_note"]
    out = read.invoke({"path": f"{NOTES}/Pricing Ideas.md"})
    assert out == "Annual billing at the top of pricing."


@pytest.mark.parametrize("bad", ["../x.md", "/etc/passwd", ".git/config", ""])
def test_read_refuses_paths_outside_the_vault(seeded, bad):
    out = tools_by_name(seeded)["read_note"].invoke({"path": bad})
    assert out.startswith("Error:")


def test_read_refuses_the_archive(seeded):
    seeded.write(Note(path=f"{ARCHIVE}/Old.md", body="old"))
    out = tools_by_name(seeded)["read_note"].invoke({"path": f"{ARCHIVE}/Old.md"})
    assert out.startswith("Error:")


def test_read_caps_the_length(vault):
    vault.write(Note(path=f"{NOTES}/Big.md", body="x" * (MAX_READ_CHARS + 500)))
    out = tools_by_name(vault)["read_note"].invoke({"path": f"{NOTES}/Big.md"})
    assert len(out) == MAX_READ_CHARS
