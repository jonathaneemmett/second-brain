from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.messages import SystemMessage, ToolMessage

from second_brain.agent import MAX_ROUNDS, SYSTEM, build_agent
from second_brain.vault import INBOX, NOTES
from tests.fakes import call, say, script


def ask(agent, text, **config):
    messages = [{"role": "user", "content": text}]
    return agent.invoke({"messages": messages}, config=config)


def test_the_agent_saves_a_note_when_the_model_asks(vault):
    model = script(call("capture_to_inbox", text="Call Dana"), say("Saved it."))
    result = ask(build_agent(model, vault), "remember: call Dana")
    assert result["messages"][-1].content == "Saved it."
    paths = vault.list_notes((INBOX,))
    assert len(paths) == 1
    assert vault.read(paths[0]).body == "Call Dana"


def test_the_agent_can_search_then_read_a_note(seeded):
    path = f"{NOTES}/Pricing Ideas.md"
    model = script(
        call("search_notes", query="pricing"),
        call("read_note", path=path),
        say("Annual billing goes at the top."),
    )
    result = ask(build_agent(model, seeded), "what did I note about pricing?")
    tool_output = [m.content for m in result["messages"] if isinstance(m, ToolMessage)]
    assert path in tool_output[0]
    assert tool_output[1] == "Annual billing at the top of pricing."
    assert result["messages"][-1].content == "Annual billing goes at the top."


def test_the_call_cap_stops_an_endless_tool_loop(seeded):
    model = script(*[call("search_notes", query="x") for _ in range(20)])
    result = ask(build_agent(model, seeded), "loop forever")
    assert result["messages"][-1].content.startswith("Model call limits exceeded")


def test_the_call_cap_limits_how_many_notes_a_runaway_model_can_write(vault):
    model = script(*[call("capture_to_inbox", text="spam") for _ in range(20)])
    ask(build_agent(model, vault), "spam me")
    assert len(vault.list_notes((INBOX,))) <= MAX_ROUNDS


class Spy(BaseCallbackHandler):
    """Records the messages each model call receives."""

    def __init__(self):
        self.calls = []

    def on_chat_model_start(self, serialized, messages, **kwargs):
        self.calls.append(messages[0])


def test_the_system_prompt_is_sent_to_the_model(vault):
    spy = Spy()
    ask(build_agent(script(say("hi")), vault), "hello", callbacks=[spy])
    first = spy.calls[0][0]
    assert isinstance(first, SystemMessage)
    assert first.content == SYSTEM
