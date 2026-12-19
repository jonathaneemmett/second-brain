import pytest
from langchain_core.messages import AIMessage, HumanMessage

from assistant import chat
from assistant.chat import (
    MAX_HISTORY,
    DailyCapReached,
    as_text,
    reply,
    spend_one_message,
)
from assistant.llm import ModelNotConfigured, get_model
from assistant.models import Conversation, Message, UsageDay
from second_brain.vault import INBOX
from tests.fakes import call, say, script

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def vault_setting(settings, vault):
    settings.VAULT_PATH = vault.root


@pytest.fixture
def conversation(django_user_model):
    user = django_user_model.objects.create_user("tester", password="x")
    return Conversation.objects.create(owner=user)


class StubAgent:
    """Stands in for the agent so a test can see what it was sent."""

    def __init__(self, answer="ok", error=None):
        self.answer = answer
        self.error = error
        self.seen = None
        self.calls = 0

    def invoke(self, state):
        self.calls += 1
        self.seen = state["messages"]
        if self.error:
            raise self.error
        return {"messages": [AIMessage(content=self.answer)]}


@pytest.fixture
def stub(monkeypatch):
    agent = StubAgent()
    monkeypatch.setattr(chat, "build_agent", lambda model, vault: agent)
    return agent


def add_messages(conversation, count):
    for i in range(count):
        role = Message.Role.USER if i % 2 == 0 else Message.Role.ASSISTANT
        Message.objects.create(conversation=conversation, role=role, content=f"m{i}")


def test_reply_returns_the_answer_and_stores_both_sides(conversation):
    answer = reply(conversation, "hello", model=script(say("Hi there")))
    assert answer == "Hi there"
    stored = list(Message.objects.filter(conversation=conversation))
    assert [(m.role, m.content) for m in stored] == [
        ("user", "hello"),
        ("assistant", "Hi there"),
    ]


def test_reply_runs_the_tools_against_the_vault(conversation, vault):
    model = script(call("capture_to_inbox", text="Call Dana"), say("Saved."))
    assert reply(conversation, "remember: call Dana", model=model) == "Saved."
    assert len(vault.list_notes((INBOX,))) == 1


def test_history_is_sent_to_the_model_oldest_first(conversation, stub):
    add_messages(conversation, 2)
    reply(conversation, "third", model=object())
    kinds = [type(m) for m in stub.seen]
    assert kinds == [HumanMessage, AIMessage, HumanMessage]
    assert [m.content for m in stub.seen] == ["m0", "m1", "third"]


def test_history_is_capped(conversation, stub):
    add_messages(conversation, MAX_HISTORY + 10)
    reply(conversation, "now", model=object())
    assert len(stub.seen) == MAX_HISTORY + 1
    assert stub.seen[-1].content == "now"
    assert stub.seen[0].content == "m10"


def test_empty_message_is_refused_and_not_counted(conversation, stub):
    with pytest.raises(ValueError):
        reply(conversation, "   ", model=object())
    assert stub.calls == 0
    assert UsageDay.objects.count() == 0


def test_each_message_counts_against_today(conversation, stub):
    reply(conversation, "one", model=object())
    reply(conversation, "two", model=object())
    assert UsageDay.objects.get().count == 2


def test_the_daily_cap_blocks_further_messages(conversation, stub, settings):
    settings.MAX_MESSAGES_PER_DAY = 2
    reply(conversation, "one", model=object())
    reply(conversation, "two", model=object())
    with pytest.raises(DailyCapReached):
        reply(conversation, "three", model=object())
    assert stub.calls == 2
    assert Message.objects.filter(conversation=conversation).count() == 4


def test_spend_one_message_stops_exactly_at_the_limit():
    spend_one_message(1)
    with pytest.raises(DailyCapReached):
        spend_one_message(1)
    assert UsageDay.objects.get().count == 1


def test_a_failed_model_call_stores_nothing_but_still_counts(conversation, monkeypatch):
    agent = StubAgent(error=RuntimeError("provider down"))
    monkeypatch.setattr(chat, "build_agent", lambda model, vault: agent)
    with pytest.raises(RuntimeError):
        reply(conversation, "hello", model=object())
    assert Message.objects.count() == 0
    assert UsageDay.objects.get().count == 1


def test_as_text_handles_plain_and_block_content():
    assert as_text("plain") == "plain"
    blocks = [{"type": "text", "text": "a"}, {"type": "text", "text": "b"}]
    assert as_text(blocks) == "ab"


def test_get_model_needs_a_key_and_a_model_name(settings):
    settings.OPENROUTER_API_KEY = ""
    settings.OPENROUTER_MODEL = ""
    with pytest.raises(ModelNotConfigured):
        get_model()


def test_get_model_builds_the_openrouter_model(settings):
    settings.OPENROUTER_API_KEY = "test-key"
    settings.OPENROUTER_MODEL = "some/model"
    assert get_model().model_name == "some/model"
