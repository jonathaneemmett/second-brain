"""The vault: plain markdown files in a git repo. Everything else goes through here."""

import re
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
