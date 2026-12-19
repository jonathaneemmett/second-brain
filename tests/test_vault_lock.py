import subprocess
import sys

from second_brain.vault import INBOX

WRITER = """
import sys
from pathlib import Path
from second_brain.vault import Note, Vault

vault, tag = Vault(Path(sys.argv[1])), sys.argv[2]
for i in range(10):
    vault.write(Note(path=f"{sys.argv[3]}/{tag}-{i}.md", body="x"))
    vault.commit(f"{tag} {i}")
"""


def test_separate_processes_can_commit_to_one_vault_at_the_same_time(vault):
    procs = [
        subprocess.Popen(
            [sys.executable, "-c", WRITER, str(vault.root), tag, INBOX],
            stderr=subprocess.PIPE,
            text=True,
        )
        for tag in ("a", "b", "c")
    ]
    errors = [p.communicate()[1] for p in procs]
    assert [p.returncode for p in procs] == [0, 0, 0], errors
    assert len(vault.list_notes((INBOX,))) == 30
    assert vault._git("status", "--porcelain").strip() == ""


def test_a_half_written_temp_file_is_never_committed(vault):
    (vault.root / INBOX / ".tmp-abc.md").write_text("half")
    assert vault.commit("nothing to see") is False
