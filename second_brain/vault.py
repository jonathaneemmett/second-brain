"""The vault: plain markdown files in a git repo. Everything else goes through here."""

import fcntl
import os
import re
import subprocess
import tempfile
import time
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
    # -- reading -------------------------------------------------------------
    def read(self, rel: str) -> Note:
        full = self.resolve(rel)
        if full.suffix != ".md" or not full.is_file():
            raise VaultError(f"not a markdown note: {rel!r}")
        meta, body = split_frontmatter(full.read_text(encoding="utf-8"))
        return Note(path=full.relative_to(self.root).as_posix(), body=body, meta=meta)

    def list_notes(self, folders: tuple[str, ...] | None = None) -> list[str]:
        out = []
        for path in sorted(self.root.rglob("*.md")):
            rel = path.relative_to(self.root)
            if any(p in SKIP_DIRS or p.startswith(".") for p in rel.parts):
                continue
            if folders and rel.parts[0] not in folders:
                continue
            out.append(rel.as_posix())
        return out

    def find_by_stem(self, stem: str) -> str | None:
        wanted = stem.strip().lower()
        for rel in self.list_notes():
            if Path(rel).stem.lower() == wanted:
                return rel
        return None

    def recent(self, hours: float, folders: tuple[str, ...] | None = None) -> list[str]:
        cutoff = time.time() - hours * 3600
        return [
            rel for rel in self.list_notes(folders) if (self.root / rel).stat().st_mtime >= cutoff
        ]

    def search(self, query: str, limit: int = 5) -> list[tuple[int, str]]:
        terms = [t for t in re.findall(r"\w+", query.lower()) if len(t) > 1]
        if not terms:
            return []
        scored = []
        
        for rel in self.list_notes():
            if rel.startswith((ARCHIVE + "/", DREAMS + "/")):
                continue  # proposals and archived notes are not knowledge
            note = self.read(rel)
            title = note.stem.lower()
            tags = " ".join(str(t) for t in note.meta.get("tags", []) or []).lower()
            body = note.body.lower()
            score = sum(3 * (t in title) + 2 * (t in tags) + min(body.count(t), 5) for t in terms)
            if score:
                scored.append((score, rel))
        scored.sort(key=lambda s: (-s[0], s[1]))
        return scored[:limit]

    # -- writing -------------------------------------------------------------
    def write(self, note: Note) -> None:
        """Write atomically: a crash mid-write never leaves half a note."""
        full = self.resolve(note.path)
        full.parent.mkdir(parents=True, exist_ok=True)
        text = join_frontmatter(note.meta, note.body)
        fd, tmp = tempfile.mkstemp(dir=full.parent, prefix=".tmp-", suffix=".md")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(text)
            os.replace(tmp, full)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise

    def move(self, src: str, dst: str) -> str:
        """Move a note, picking a free name if dst is taken. Returns the final path."""
        source = self.resolve(src)
        target = self.resolve(dst)
        target.parent.mkdir(parents=True, exist_ok=True)
        n = 2
        while target.exists():
            target = target.with_name(f"{Path(dst).stem} {n}{Path(dst).suffix}")
            n += 1
        os.replace(source, target)
        return target.relative_to(self.root).as_posix()