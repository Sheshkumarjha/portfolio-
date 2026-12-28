from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Prompt once for local administrator details if there is no active administrator."

    def handle(self, *args, **kwargs):
        existing = get_user_model().objects.filter(is_staff=True, is_active=True, is_superuser=True)
        if not existing.exists():
            self.stdout.write("Create your private admin login. The password stays hidden while typing.")
            call_command("createsuperuser", interactive=True)
            if not existing.exists():
                raise CommandError("No administrator created. Please run the launcher in a terminal.")
