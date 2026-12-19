"""One chat turn: enforce the daily cap, call the agent, store both sides."""

from typing import Any

from django.conf import settings
from django.db.models import F
from django.utils import timezone
from langchain_core.messages import AIMessage, AnyMessage, HumanMessage

from second_brain.agent import build_agent

from .llm import get_model
from .models import Conversation, Message, UsageDay
from .services import get_vault

MAX_HISTORY = 20


class DailyCapReached(Exception):
    pass


def spend_one_message(limit: int) -> None:
    """Count one message against today's cap. Safe under concurrent requests."""
    today = timezone.localdate()
    UsageDay.objects.get_or_create(day=today)
    updated = UsageDay.objects.filter(day=today, count__lt=limit).update(count=F("count") + 1)
    if not updated:
        raise DailyCapReached(f"Daily limit of {limit} messages reached.")


def as_text(content) -> str:
    if isinstance(content, str):
        return content
    return "".join(b.get("text", "") for b in content if isinstance(b, dict))


def to_message(m: Message) -> AnyMessage:
    if m.role == Message.Role.USER:
        return HumanMessage(content=m.content)
    return AIMessage(content=m.content)


def reply(conversation: Conversation, text: str, model=None) -> str:
    text = text.strip()
    if not text:
        raise ValueError("empty message")
    spend_one_message(settings.MAX_MESSAGES_PER_DAY)

    recent = Message.objects.filter(conversation=conversation).order_by("-id")[:MAX_HISTORY]
    messages: list[AnyMessage | dict[str, Any]] = [
        to_message(m) for m in reversed(recent)
    ]
    messages.append(HumanMessage(content=text))

    agent = build_agent(model or get_model(), get_vault())
    result = agent.invoke({"messages": messages})
    answer = as_text(result["messages"][-1].content)

    Message.objects.create(conversation=conversation, role=Message.Role.USER, content=text)
    Message.objects.create(conversation=conversation, role=Message.Role.ASSISTANT, content=answer)
    return answer
