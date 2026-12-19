from io import StringIO

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from assistant.models import Capture
from assistant.services import capture


@pytest.fixture(autouse=True)
def vault_setting(settings, vault):
    settings.VAULT_PATH = vault.root


@pytest.mark.django_db
def test_capture_writes_an_inbox_note_and_records_it(vault):
    record = capture("Priya prefers async updates.", source="web")
    assert record.source == "web"
    note = vault.read(record.inbox_path)
    assert note.body == "Priya prefers async updates."
    assert Capture.objects.count() == 1


@pytest.mark.django_db
def test_capture_refuses_an_unknown_source():
    with pytest.raises(ValueError):
        capture("hi", source="carrier-pigeon")
    assert Capture.objects.count() == 0


@pytest.mark.django_db
def test_capture_command_saves_text():
    out = StringIO()
    call_command("capture", "hello", "world", stdout=out)
    assert "Saved 00-inbox/" in out.getvalue()
    assert Capture.objects.count() == 1


@pytest.mark.django_db
def test_capture_command_refuses_empty_text():
    with pytest.raises(CommandError):
        call_command("capture", "   ")


def test_init_vault_command_creates_folders_and_repo(tmp_path, settings):
    settings.VAULT_PATH = tmp_path / "fresh"
    call_command("init_vault", stdout=StringIO())
    assert (tmp_path / "fresh" / "00-inbox").is_dir()
    assert (tmp_path / "fresh" / ".git").is_dir()
