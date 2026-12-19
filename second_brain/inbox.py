"""The only way notes enter the vault from outside: a new file in the inbox."""

import secrets
from datetime import datetime

from second_brain.vault import INBOX, Note, Vault, safe_name

MAX_NOTE_CHARS = 8_000


def save_to_inbox(
    vault: Vault,
    text: str,
    source: str = "cli",
    now: datetime | None = None,
) -> str:
    """Write one inbox note and commit it. Returns the vault path.

    The name is unique, so this can never overwrite another note. The text
    is stored as given (trimmed and capped); capture decides where it goes.
    """
    body = text.strip()[:MAX_NOTE_CHARS]
    if not body:
        raise ValueError("nothing to save")
    now = now or datetime.now()
    label = safe_name(source, "unknown")
    name = f"{now:%Y-%m-%d %H%M%S} {label} {secrets.token_hex(2)}.md"
    note = Note(
        path=f"{INBOX}/{name}",
        body=body,
        meta={
            "source": label,
            "captured": now.isoformat(timespec="seconds"),
        },
    )
    vault.write(note)
    vault.commit(f"capture: saved a note from {label}")
    return note.path
