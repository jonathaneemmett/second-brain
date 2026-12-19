"""Several writers commit to one vault at the same time."""

import threading

from second_brain.inbox import save_to_inbox
from second_brain.vault import INBOX, Note, VaultError


def test_parallel_writers_never_collide_on_the_git_lock(vault):
    errors = []

    def inbox_writer():
        for i in range(15):
            try:
                save_to_inbox(vault, f"note {i}")
            except VaultError as exc:
                errors.append(exc)

    def other_writer():
        for i in range(15):
            try:
                vault.write(Note(path=f"20-notes/other {i}.md", body="x"))
                vault.commit(f"other {i}")
            except VaultError as exc:
                errors.append(exc)

    jobs = (inbox_writer, inbox_writer, other_writer)
    threads = [threading.Thread(target=job) for job in jobs]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert errors == []
    assert len(vault.list_notes((INBOX,))) == 30
    assert vault._git("status", "--porcelain").strip() == ""
