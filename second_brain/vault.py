"""The vault: plain markdown files in a git repo. Everything else goes through here."""

import fcntl
import re
import subprocess
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path

import yaml

INBOX = "00-inbox"
DAILY = "10-daily"
NOTES = "20-notes"
PEOPLE = "30-people"
DREAMS = "90-dreams"
ARCHIVE = "99-archive"
FOLDERS = (INBOX, DAILY, NOTES, PEOPLE, DREAMS, ARCHIVE)
SKIP_DIRS = {".obsidian", ".git", ".trash"}

WIKILINK = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")
UNSAFE_NAME = re.compile(r'[\\/:*?"<>|#^\[\]]')


class VaultError(Exception):
    pass


@dataclass
class Note:
    path: str  # posix path relative to the vault root
    body: str
    meta: dict = field(default_factory=dict)

    @property
    def stem(self) -> str:
        return Path(self.path).stem

    @property
    def links(self) -> set[str]:
        return {m.strip() for m in WIKILINK.findall(self.body)}


def split_frontmatter(text: str) -> tuple[dict, str]:
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---\n", 4)
    if end == -1:
        return {}, text
    try:
        meta = yaml.safe_load(text[4:end]) or {}
    except yaml.YAMLError:
        return {}, text
    if not isinstance(meta, dict):
        return {}, text
    return meta, text[end + 5 :].lstrip("\n")


def join_frontmatter(meta: dict, body: str) -> str:
    if not meta:
        return body
    head = yaml.safe_dump(meta, sort_keys=False, allow_unicode=True).strip()
    return f"---\n{head}\n---\n\n{body}"


def safe_name(title: str, fallback: str = "untitled") -> str:
    name = UNSAFE_NAME.sub("", title).strip(". ")[:80].strip()
    return name or fallback


""" Vault Class """


class Vault:
    def __init__(self, root: Path):
        self.root = Path(root).resolve()

    # -- setup --------------------------------------------------
    def init(self) -> None:
        for folder in FOLDERS:
            (self.root / folder).mkdir(parents=True, exist_ok=True)
        gitignore = self.root / ".gitignore"
        if not gitignore.exists():
            gitignore.write_text(".obsidian/\n.trash/\n.DS_Store\n.tmp-*\n")
        if not (self.root / ".git").exists():
            self._git("init", "-b", "main")
        self.commit("init: vault structure")

    # -- paths --------------------------------------------------
    def resolve(self, rel: str) -> Path:
        """Turn a vole-relative path into an absolute one, refusing anything outside."""
        if not rel or Path(rel).is_absolute() or "\x00" in rel:
            raise VaultError(f"bad path: {rel!r}")
        full = (self.root / rel).resolve()
        if not full.is_relative_to(self.root):
            raise VaultError(f"path escapes the vault: {rel!r}")
        if any(part in SKIP_DIRS for part in full.relative_to(self.root).parts):
            raise VaultError(f"path is ot a note: {rel!r}")
        return full

    def exists(self, rel: str) -> bool:
        try:
            return self.resolve(rel).is_file()
        except VaultError:
            return False

    # -- git --------------------------------------------------
    def _git(self, *args: str) -> str:
        result = subprocess.run(
            [
                "git",
                "-c",
                "user.name=second-brain",
                "-c",
                "user.email=agent@localhost",
                *args,
            ],
            cwd=self.root,
            capture_output=True,
            text=True,
        )

        if result.returncode != 0:
            raise VaultError(f"git {' '.join(args)} failed: {result.stderr.strip()}")
        return result.stdout

    @contextmanager
    def _lock(self):
        """One git writer at a time, across processes. The lock file lives in .git, so
        it is never synced."""
        with open(self.root / ".git" / "second-brain.lock", "w") as handle:
            fcntl.flock(handle, fcntl.LOCK_EX)
            yield

    def commit(self, message: str) -> bool:
        """Commit everything that changed. Returns False when there was nothing to
        commit."""
        with self._lock():
            self._git("add", "-A")
            if not self._git("status", "--porcelain").strip():
                return False
            self._git("commit", "-m", message)
            return True
