"""The agent's three tools. One writes (inbox only); two read."""

from langchain.tools import tool

from second_brain.inbox import save_to_inbox
from second_brain.vault import ARCHIVE, Vault, VaultError

MAX_READ_CHARS = 6_000


def first_line(text: str) -> str:
    for line in text.splitlines():
        if line.strip():
            return line.strip()[:100]
    return ""


def make_tools(vault: Vault, source: str = "web"):
    @tool
    def capture_to_inbox(text: str) -> str:
        """Save a note to the owner's second-brain inbox. It is filed later."""
        try:
            path = save_to_inbox(vault, text, source=source)
        except ValueError as exc:
            return f"Error: {exc}"
        return f"Saved to {path}"

    @tool
    def search_notes(query: str) -> str:
        """Search the owner's notes. Returns paths and a one-line summary."""
        hits = vault.search(query)
        if not hits:
            return "No matching notes."
        lines = []
        for _score, rel in hits:
            lines.append(f"{rel}: {first_line(vault.read(rel).body)}")
        return "\n".join(lines)

    @tool
    def read_note(path: str) -> str:
        """Read one note by its vault path, for example 20-notes/Pricing.md."""
        try:
            full = vault.resolve(path)
            if full.relative_to(vault.root).parts[:1] == (ARCHIVE,):
                return "Error: archived notes are not available"
            return vault.read(path).body[:MAX_READ_CHARS]
        except VaultError as exc:
            return f"Error: {exc}"

    return [capture_to_inbox, search_notes, read_note]
