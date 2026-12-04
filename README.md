# Second Brain

A personal AI second brain that runs on a Mac mini (Apple M4, 16GB). Notes live in an Obsidian vault as plain markdown, and small agents keep it organized while I sleep.

Based on [Project 1 of the Python AI Native tutorials](../Development/tutorials/projects/01-ai-second-brain.md).

## What it does

- **Vault:** a folder of markdown files with YAML frontmatter, its own git repo. No lock-in: delete this project and the notes still work.
- **Capture agent:** every 15 minutes, files whatever lands in the inbox into the right folder.
- **Dream agent:** every night at 02:00, reads what changed and writes a proposal note (merges, links, a morning digest). It never edits notes itself.
- **Review loop:** tick boxes in Obsidian, run one command, and the adopted changes land as a single git commit that can be reverted.
- **MCP server:** read-only search over the vault, so Claude can use my notes.
- **launchd jobs:** all of the above run unattended on the Mac mini, with failure alerts.

```txt
 phone / laptop (Obsidian) ──sync──►  Mac mini: ~/second-brain/vault   (plain markdown + git)
                                        ├─ launchd, every 15 min: capture agent  (inbox → filed notes)
                                        ├─ launchd, 02:00:        dream agent    (proposals + digest)
                                        ├─ launchd, always on:    MCP server     (read-only search)
                                        └─ OpenRouter: the model behind capture and dream
```

## Design rules

1. **Plain files, no lock-in.** Markdown with YAML frontmatter.
2. **Agents propose, I adopt.** Capture only files inbox notes. The dream writes a proposal and touches nothing else until I tick a box.
3. **Every change is a git commit.** A bad night is one `git revert`.
4. **Model output is untrusted.** Paths and titles from the model are checked against the real vault, and note text is sent as data, never as instructions.

## Goals

- Learn how to run an agent unattended on my own hardware.
- Make a job that reads untrusted text safe to leave running.
- Go beyond the tutorial: semantic search with embeddings, an importer for meeting transcripts, and local models for capture and embeddings.

## Privacy

The vault holds my thinking, and the dream sends recent notes to the model provider. Keep secrets, credentials and anything I would not send to a model provider out of the vault. The MCP server has no login of its own, so keep access limited to my own devices on the tailnet.

## Stack

Python 3.12, uv, OpenRouter, the `mcp` SDK, Obsidian, launchd, Tailscale.

## Status

Just started. Working through the tutorial step by step.
