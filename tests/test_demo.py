from io import StringIO

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from assistant.llm import get_model
from second_brain.agent import build_agent
from second_brain.demo import SEED_NOTES, DemoModel, seed_vault
from second_brain.vault import INBOX
from tests.test_agent import ask


def last_text(result):
    return result["messages"][-1].content


def test_demo_model_saves_a_note_when_told_to_remember(vault):
    agent = build_agent(DemoModel(), vault)
    result = ask(agent, "remember: call Dana on Friday")
    assert last_text(result).startswith("Saved to your inbox")
    paths = vault.list_notes((INBOX,))
    assert len(paths) == 1
    assert vault.read(paths[0]).body == "call Dana on Friday"


def test_demo_model_answers_from_the_notes(vault):
    seed_vault(vault)
    agent = build_agent(DemoModel(), vault)
    result = ask(agent, "what did we decide about pricing?")
    assert "annual" in last_text(result).lower()


def test_demo_model_admits_when_it_finds_nothing(vault):
    seed_vault(vault)
    result = ask(build_agent(DemoModel(), vault), "zzzz qqqq")
    assert "couldn't find" in last_text(result)


def test_seeding_twice_adds_nothing_the_second_time(vault):
    assert seed_vault(vault) == len(SEED_NOTES)
    assert seed_vault(vault) == 0


def test_get_model_returns_the_demo_model_in_demo_mode(settings):
    settings.DEMO_MODE = True
    assert isinstance(get_model(), DemoModel)


def test_the_demo_command_refuses_outside_demo_mode(settings):
    settings.DEMO_MODE = False
    with pytest.raises(CommandError):
        call_command("demo", stdout=StringIO())


@pytest.mark.django_db
def test_the_demo_command_seeds_the_vault_and_creates_a_login(
    settings, tmp_path, django_user_model
):
    settings.DEMO_MODE = True
    settings.VAULT_PATH = tmp_path / "demo-vault"
    call_command("demo", stdout=StringIO())
    assert (tmp_path / "demo-vault" / "20-notes" / "Pricing Ideas.md").exists()
    assert django_user_model.objects.get(username="demo").check_password("demo")
