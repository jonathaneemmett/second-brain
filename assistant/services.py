from django.conf import settings

from second_brain.inbox import save_to_inbox
from second_brain.vault import Vault

from .models import Capture


def get_vault() -> Vault:
    return Vault(settings.VAULT_PATH)


def capture(text: str, source: str = "cli") -> Capture:
    """Save text to the vault inbox and record that it happened."""
    if source not in Capture.Source.values:
        raise ValueError(f"unknown source: {source!r}")
    path = save_to_inbox(get_vault(), text, source=source)
    return Capture.objects.create(source=source, inbox_path=path)
