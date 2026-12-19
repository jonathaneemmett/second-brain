from django.core.management.base import BaseCommand, CommandError

from assistant.services import capture


class Command(BaseCommand):
    help = "Save text to the vault inbox."

    def add_arguments(self, parser):
        parser.add_argument("text", nargs="+")

    def handle(self, *args, **options):
        text = " ".join(options["text"])
        try:
            record = capture(text, source="cli")
        except ValueError as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(f"Saved {record.inbox_path}")
