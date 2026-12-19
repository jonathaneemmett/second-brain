"""Demo mode: a tiny rule-based stand-in for a chat model, plus sample notes.

It needs no API key. It still goes through the real agent and the real tools,
so a visitor sees the actual capture, search and read behaviour.
"""

import re
import uuid

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, ToolCall, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult

from second_brain.vault import DAILY, NOTES, PEOPLE, Note, Vault

REMEMBER = re.compile(r"^(remember|note|save)\b[:\s,]*(that\s+)?", re.IGNORECASE)

SEED_NOTES = {
    f"{NOTES}/Pricing Ideas.md": (
        "Put annual billing at the top of the pricing page.\n"
        "Dana says customers keep asking about discounts for paying yearly."
    ),
    f"{NOTES}/Onboarding Checklist.md": (
        "1. Send the welcome email.\n2. Book a kickoff call.\n"
        "3. Share the getting-started guide."
    ),
    f"{PEOPLE}/Dana Reyes.md": (
        "Customer success lead. Prefers async updates over meetings.\n"
        "Owns the pricing feedback list."
    ),
    f"{DAILY}/2026-12-01.md": (
        "Talked to Dana about pricing. Decided to test the annual toggle "
        "next week. See [[Pricing Ideas]]."
    ),
}


def seed_vault(vault: Vault) -> int:
    """Add the sample notes that are not there yet. Returns how many were added."""
    added = 0
    for path, body in SEED_NOTES.items():
        if not vault.exists(path):
            vault.write(Note(path=path, body=body, meta={"tags": ["demo"]}))
            added += 1
    vault.commit("demo: sample notes")
    return added


def say(text: str) -> AIMessage:
    return AIMessage(content=text)


def ask_tool(name: str, **args) -> AIMessage:
    call = ToolCall(name=name, args=args, id=f"demo-{uuid.uuid4().hex[:8]}")
    return AIMessage(content="", tool_calls=[call])


def decide(messages) -> AIMessage:
    last = messages[-1]
    if isinstance(last, ToolMessage):
        content = str(last.content)
        if last.name == "capture_to_inbox":
            return say("Saved to your inbox. (Demo mode: no model is filing it.)")
        if last.name == "search_notes":
            if content.startswith("No matching"):
                return say("I couldn't find anything about that in your notes.")
            return ask_tool("read_note", path=content.splitlines()[0].split(":")[0])
        if last.name == "read_note":
            return say(f"From your notes:\n\n{content}")
        return say("Done.")
    text = str(last.content).strip()
    match = REMEMBER.match(text)
    if match:
        return ask_tool("capture_to_inbox", text=text[match.end() :] or text)
    return ask_tool("search_notes", query=text)


class DemoModel(BaseChatModel):
    @property
    def _llm_type(self) -> str:
        return "demo"

    def bind_tools(self, tools, **kwargs):
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        return ChatResult(generations=[ChatGeneration(message=decide(messages))])
