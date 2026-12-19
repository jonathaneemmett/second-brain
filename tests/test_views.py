import pytest
from django.test import Client

from assistant import views
from assistant.chat import DailyCapReached
from assistant.models import Conversation, Message

pytestmark = pytest.mark.django_db


@pytest.fixture
def user(django_user_model):
    return django_user_model.objects.create_user("tester", password="pw")


@pytest.fixture
def logged_in(client, user):
    client.force_login(user)
    return client


@pytest.fixture
def sent(monkeypatch):
    """Replace the real chat turn and record what the view sent to it."""
    calls = []

    def fake_reply(conversation, text):
        calls.append(text)
        return "ok"

    monkeypatch.setattr(views, "reply", fake_reply)
    return calls


def test_anonymous_users_are_sent_to_the_login_page(client):
    response = client.get("/")
    assert response.status_code == 302
    assert response.url.startswith("/accounts/login/")


def test_anonymous_post_never_reaches_the_agent(client, sent):
    response = client.post("/", {"message": "hello"})
    assert response.status_code == 302
    assert response.url.startswith("/accounts/login/")
    assert sent == []


def test_the_login_page_renders(client):
    response = client.get("/accounts/login/")
    assert response.status_code == 200
    assert b"Log in" in response.content


def test_password_reset_pages_are_not_exposed(client):
    assert client.get("/accounts/password_reset/").status_code == 404


def test_logging_in_lands_on_the_chat_page(client, user):
    response = client.post("/accounts/login/", {"username": "tester", "password": "pw"})
    assert response.status_code == 302
    assert response.url == "/"


def test_the_chat_page_shows_the_conversation(logged_in, user):
    conversation = Conversation.objects.create(owner=user)
    Message.objects.create(conversation=conversation, role="user", content="first")
    Message.objects.create(conversation=conversation, role="assistant", content="second")
    html = logged_in.get("/").content.decode()
    assert html.index("first") < html.index("second")


def test_message_text_is_escaped(logged_in, user):
    conversation = Conversation.objects.create(owner=user)
    attack = "<script>alert(1)</script>"
    Message.objects.create(conversation=conversation, role="assistant", content=attack)
    html = logged_in.get("/").content.decode()
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html


def test_posting_sends_the_text_to_the_agent_and_redirects(logged_in, sent):
    response = logged_in.post("/", {"message": "remember this"})
    assert response.status_code == 302
    assert response.url == "/"
    assert sent == ["remember this"]


def test_an_empty_message_shows_a_friendly_error(logged_in):
    response = logged_in.post("/", {"message": "   "}, follow=True)
    assert "Type a message first." in response.content.decode()


def test_the_daily_cap_message_is_shown(logged_in, monkeypatch):
    def over_the_cap(conversation, text):
        raise DailyCapReached("Daily limit of 50 messages reached.")

    monkeypatch.setattr(views, "reply", over_the_cap)
    response = logged_in.post("/", {"message": "hi"}, follow=True)
    assert "Daily limit of 50 messages reached." in response.content.decode()


def test_a_crash_shows_a_generic_error_not_the_details(logged_in, monkeypatch):
    def explode(conversation, text):
        raise RuntimeError("secret-key-sk-123")

    monkeypatch.setattr(views, "reply", explode)
    response = logged_in.post("/", {"message": "hi"}, follow=True)
    html = response.content.decode()
    assert "Something went wrong" in html
    assert "secret-key-sk-123" not in html


def test_posting_without_a_csrf_token_is_refused(user, sent):
    strict = Client(enforce_csrf_checks=True)
    strict.force_login(user)
    response = strict.post("/", {"message": "hi"})
    assert response.status_code == 403
    assert sent == []


def test_new_chat_starts_an_empty_conversation(logged_in, user):
    conversation = Conversation.objects.create(owner=user)
    Message.objects.create(conversation=conversation, role="user", content="old")
    response = logged_in.post("/new/")
    assert response.status_code == 302
    assert Conversation.objects.filter(owner=user).count() == 2
    assert "old" not in logged_in.get("/").content.decode()


def test_new_chat_needs_post(logged_in):
    assert logged_in.get("/new/").status_code == 405


def test_a_user_never_sees_someone_elses_messages(logged_in, django_user_model):
    other = django_user_model.objects.create_user("other", password="pw")
    theirs = Conversation.objects.create(owner=other)
    Message.objects.create(conversation=theirs, role="user", content="private note")
    assert "private note" not in logged_in.get("/").content.decode()


def test_logout_works_with_post(logged_in):
    response = logged_in.post("/accounts/logout/")
    assert response.status_code == 302
    assert logged_in.get("/").status_code == 302
