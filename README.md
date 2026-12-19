# Second Brain

A personal assistant for a folder of markdown notes. Tell it something and it lands in your inbox. Ask it something and it searches your notes and answers.

It is a Django app with a LangChain agent on top of a plain-text vault: markdown files in a git repo that you own and can open in Obsidian or any editor. Every change the assistant makes is a git commit, so a bad edit is one `git revert` away.

<!-- Add a screenshot of the chat page here. -->

## Try it in two minutes (no API key)

Demo mode uses a small built-in stand-in for the model, a sample vault and its own database. It cannot touch your real notes.

You need [uv](https://docs.astral.sh/uv/), git and Python 3.12 or newer.

```bash
git clone https://github.com/jonathaneemmett/second-brain.git
cd second-brain
uv sync
cp .env.example .env
```

Open `.env` and set `DJANGO_SECRET_KEY` to a random value. This prints one:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(50))"
```

Then:

```bash
DEMO_MODE=true uv run --env-file .env python manage.py demo
DEMO_MODE=true uv run --env-file .env python manage.py runserver
```

Open <http://127.0.0.1:8000>, log in as `demo` / `demo` (local use only), and try:

- `what did we decide about pricing?`
- `remember: call Dana on Friday`

The second one writes a real file to `demo-vault/00-inbox/` and makes a real commit.

## Use it for real

1. Create a private folder for your notes, outside this repo (the code is public, your notes are not):

   ```bash
   mkdir ~/vault
   ```

2. In `.env`, set `VAULT_PATH`, `OPENROUTER_API_KEY` and `OPENROUTER_MODEL`. Get a key at [openrouter.ai](https://openrouter.ai/keys).

3. Set up the database, the vault and your login:

   ```bash
   uv run --env-file .env python manage.py migrate
   uv run --env-file .env python manage.py init_vault
   uv run --env-file .env python manage.py createsuperuser
   uv run --env-file .env python manage.py runserver
   ```

   `init_vault` commits whatever is in the folder, so run it on a new or empty one.

4. Open <http://127.0.0.1:8000> and log in.

You can also capture from the terminal:

```bash
uv run --env-file .env python manage.py capture "Priya prefers async updates"
```

`MAX_MESSAGES_PER_DAY` (default 50) caps how many chat messages can be sent per day, which limits what a runaway loop can cost.

## How it works

```txt
 browser ──► Django (login, CSRF, daily cap, history in SQLite)
                │
                ▼
          LangChain agent ── chat model (OpenRouter, or the demo model)
                │  3 tools, 4 model calls at most per message
                ▼
        vault library ──► ~/vault  (markdown + git, its own private repo)
```

The agent has exactly three tools:

| Tool | Does | Writes? |
| --- | --- | --- |
| `capture_to_inbox` | Saves a note to `00-inbox/` | Adds one new file, never edits |
| `search_notes` | Keyword search over your notes | No |
| `read_note` | Reads one note by path | No |

There is no tool that edits, moves or deletes, and a test asserts that.

## Safety rules

| Rule | Where it is enforced |
| --- | --- |
| Paths cannot leave the vault | `Vault.resolve` refuses `../`, absolute paths and `.git` |
| Writes are atomic and unique | Temp file then rename. Inbox names include the time and random characters, so nothing is overwritten |
| One writer at a time | A file lock around git commits, tested with separate processes |
| Notes are data, not instructions | The system prompt says so, and tool output is capped at 6,000 characters |
| A runaway model is stopped | At most 4 model calls per message, and a daily message cap that is checked atomically |
| Only logged-in users | Every page needs a login, with CSRF protection and escaped output |
| Demo mode is isolated | It always uses `demo-vault/` and `demo.sqlite3`, whatever `.env` says |

## Project layout

```txt
second_brain/     the library: no Django in here
  vault.py          read, write, search, move and commit notes
  inbox.py          the only way text enters the vault from outside
  tools.py          the agent's three tools
  agent.py          the agent, its prompt and its call cap
  demo.py           demo model and sample notes
assistant/        the Django app: models, admin, chat service, views, commands
config/           Django settings and URLs
tests/            pytest, with a scripted fake model so no key is needed
```

The vault keeps your notes in one place, git. The database stores only what is not a note: conversations, messages, a record of each capture, and the daily counter.

## Develop

```bash
uv run ruff check .
uv run pytest
```

Tests use a temporary vault and a fake model, so they need no `.env` and no network.

## Not built yet

- A capture agent that files inbox notes into folders. For now notes stay in the inbox, and search still finds them.
- A nightly agent that proposes links and merges.
- A Telegram interface, and an MCP server so other tools can search the vault.
- Running it as an always-on service on a Mac mini.

## License

Add a license before sharing this publicly.
