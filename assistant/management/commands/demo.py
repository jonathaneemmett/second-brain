from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

from assistant.services import get_vault
from second_brain.demo import seed_vault


class Command(BaseCommand):
    help = "Set up a sample vault and a demo login. Needs DEMO_MODE=true."

    def handle(self, *args, **options):
        if not settings.DEMO_MODE:
            raise CommandError(
                "Refusing to run without DEMO_MODE=true, so your real vault "
                "and database are never touched."
            )

        executor = MigrationExecutor(connection)
        if executor.migration_plan(executor.loader.graph.leaf_nodes()):
            call_command("migrate", verbosity=0)

        vault = get_vault()
        vault.init()
        added = seed_vault(vault)

        user, _ = get_user_model().objects.get_or_create(username="demo")
        user.set_password("demo")
        user.save()

        self.stdout.write(f"Demo vault ready at {vault.root} ({added} notes added).")
        self.stdout.write("Log in as demo / demo. Try:")
        self.stdout.write("  what did we decide about pricing?")
        self.stdout.write("  remember: call Dana on Friday")
