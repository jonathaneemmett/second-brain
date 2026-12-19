from django.core.management.base import BaseCommand

from assistant.services import get_vault


class Command(BaseCommand):
    help = "Create the vault folders and git repo if they do not exist."

    def handle(self, *args, **options):
        vault = get_vault()
        vault.init()
        self.stdout.write(f"Vault ready at {vault.root}")
