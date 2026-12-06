# Second Brain

A personal AI second brain, built step by step as a learning project and meant to run unattended on a Mac mini. Notes live in an Obsidian vault as plain markdown. Small agents file the inbox and propose improvements, and nothing changes in the vault without a git commit I can revert.

## How it works

- **Vault:** a folder of markdown files with YAML frontmatter, in its own git repo. Delete this project and the notes still work.
- **Capture agent:** files whatever lands in `00-inbox/` into `20-notes/`, `30-people/` or `10-daily/`, adding a title, tags and a one-line summary. It never rewrites the note's text.
- **Dream agent:** reads what changed recently and writes one proposal note in `90-dreams/` with a morning digest and checkbox proposals (links, merges, stale notes). It never edits an existing note.
- **Review loop:** tick boxes in Obsidian, run `adopt`, and the ticked proposals land as a single git commit. `git revert HEAD` undoes it.

## Design rules

1. **Plain files, no lock-in.** Markdown with YAML frontmatter.
2. **Agents propose, I adopt.** Capture only files inbox notes. The dream writes a proposal and touches nothing else until I tick a box.
3. **Every change is a git commit.** A bad night is one `git revert`.
4. **Model output is untrusted.** Every path and title the model returns is checked against the real vault, and note text is sent as data, never as instructions.

## Setup

Run everything on the machine that will host it, from the project root (`~/second-brain`). Requires macOS, [Homebrew](https://brew.sh), `git` and [`uv`](https://docs.astral.sh/uv/). uv installs Python 3.12 itself.

```bash
brew install uv git
brew install --cask obsidian
uv sync
```

Check the install:

```bash
uv run pytest -q
uv run second-brain demo
```

The demo builds `demo-vault/` and runs capture and a dream with a scripted model, so it needs no API key. Open that folder in Obsidian (**Open folder as vault**), tick a box in `90-dreams/2026-11-18.md`, then:

```bash
uv run second-brain --vault demo-vault review
uv run second-brain --vault demo-vault adopt 2026-11-18
```

### Configuration

Create `.env` in the project root. It holds your API key, so it must never be committed.

```bash
VAULT_PATH=/Users/<you>/second-brain/vault
OPENROUTER_API_KEY=
OPENROUTER_MODEL=
# Optional: an ntfy.sh topic URL (or any endpoint that accepts a plain POST) for failure alerts
NOTIFY_URL=
# Dream cost controls
DREAM_MAX_INPUT_CHARS=60000
DREAM_LOOKBACK_HOURS=30
# For the MCP server (not built yet)
MCP_PORT=8765
MCP_ALLOWED_HOSTS=
```

Get a key at [openrouter.ai/keys](https://openrouter.ai/keys), set a credit limit on it, and pick a model from [openrouter.ai/models](https://openrouter.ai/models).

### Create your vault

```bash
uv run --env-file .env second-brain init
```

Open `~/second-brain/vault` in Obsidian, then in Settings, under **Files and links**:

- **Default location for new notes:** `00-inbox`. Otherwise new notes land where capture never looks.
- **Excluded files:** `99-archive/`.

## Usage

Real runs need `--env-file .env`, so they read your key and `VAULT_PATH`.

```bash
uv run --env-file .env second-brain capture        # file the inbox
uv run --env-file .env second-brain dream          # write tonight's proposals (--force to redo today)
uv run --env-file .env second-brain review         # list dreams waiting for review
uv run --env-file .env second-brain adopt DAY      # apply ticked proposals (--all for everything)
uv run --env-file .env second-brain discard DAY    # reject a whole dream
```

`DAY` is the dream's date, `YYYY-MM-DD`. A dream makes one model call, capped by `DREAM_MAX_INPUT_CHARS`, and none at all on a night where nothing changed.

To undo an adoption: `git -C <vault> revert --no-edit HEAD`.

## Layout

```txt
src/second_brain/
  config.py     settings from the environment
  vault.py      read, write, search, move, git commit; the only code that touches files
  llm.py        the model seam (OpenRouter and a scripted fake for tests and the demo)
  capture.py    inbox to filed notes
  dream.py      nightly proposals and digest
  review.py     adopt or discard a dream
  notify.py     failure alerts
  demo.py       seeded vault and scripted model
  cli.py        the `second-brain` command
tests/          one test file per module
```

## Privacy

The vault holds my thinking, and the dream sends recent notes to the model provider. Keep secrets, credentials and anything I would not send to a model provider out of the vault. Keep `.env` out of git.

## Status

Built and tested (48 tests): vault, capture agent, dream agent, review loop, CLI, failure alerts, demo.

Not built yet:

- Running it on a real model with a real vault
- Read-only MCP server so Claude can search the vault
- launchd jobs on the Mac mini (capture every 15 minutes, dream at 02:00), plus syncing the vault to other devices
