import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from .chat import DailyCapReached, reply
from .llm import ModelNotConfigured
from .models import Conversation, Message

log = logging.getLogger(__name__)


def current_conversation(user) -> Conversation:
    """The user's newest conversation, created on first use."""
    return Conversation.objects.filter(owner=user).first() or (
        Conversation.objects.create(owner=user)
    )


@login_required
@require_http_methods(["GET", "POST"])
def chat(request):
    conversation = current_conversation(request.user)
    if request.method == "POST":
        text = request.POST.get("message", "")
        try:
            reply(conversation, text)
        except (DailyCapReached, ModelNotConfigured) as exc:
            messages.error(request, str(exc))
        except ValueError:
            messages.error(request, "Type a message first.")
        except Exception:
            log.exception("chat turn failed")
            messages.error(request, "Something went wrong. Try again.")
        return redirect("chat")
    transcript = Message.objects.filter(conversation=conversation)
    return render(request, "assistant/chat.html", {"transcript": transcript})


@login_required
@require_POST
def new_chat(request):
    Conversation.objects.create(owner=request.user)
    return redirect("chat")
