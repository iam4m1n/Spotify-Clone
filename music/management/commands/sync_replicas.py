import os
import shutil

from django.conf import settings
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Copy the primary SQLite DB to read replicas (demo read replicas)."

    def handle(self, *args, **options):
        primary = str(settings.DATABASES["default"]["NAME"])
        if not os.path.exists(primary):
            self.stdout.write(self.style.ERROR("Primary DB not found. Run migrate first."))
            return

        replicas = [alias for alias in settings.DATABASES if alias.startswith("replica")]
        if not replicas:
            self.stdout.write(self.style.WARNING("No replicas configured."))
            return

        for alias in replicas:
            target = str(settings.DATABASES[alias]["NAME"])
            shutil.copy2(primary, target)
            self.stdout.write(self.style.SUCCESS(f"Synced {alias} -> {target}"))
