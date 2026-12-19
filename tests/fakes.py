"""A scripted stand-in for a chat model, so tests and demos need no API key."""

import itertools

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, ToolCall

_ids = itertools.count(1)


class FakeToolCallingModel(GenericFakeChatModel):
    """Replays scripted messages. create_agent calls bind_tools, so accept it."""

    def bind_tools(self, tools, **kwargs):
        return self


def say(text: str) -> AIMessage:
    """A final answer from the model."""
    return AIMessage(content=text)


def call(name: str, **args) -> AIMessage:
    """The model asking for one tool to be run."""
    tool_call = ToolCall(name=name, args=args, id=f"call-{next(_ids)}")
    return AIMessage(content="", tool_calls=[tool_call])


def script(*messages: AIMessage) -> FakeToolCallingModel:
    """A fake model that returns these messages, one per model call."""
    return FakeToolCallingModel(messages=iter(messages))
