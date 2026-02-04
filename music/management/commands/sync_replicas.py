import os
import shutil
import tempfile

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Copy the primary SQLite DB to read replicas (demo read replicas)."

    def handle(self, *args, **options):
        engine = str(settings.DATABASES["default"].get("ENGINE", ""))
        if not engine.endswith("sqlite3"):
            replicas = [alias for alias in settings.DATABASES if alias.startswith("replica")]
            if not replicas:
                self.stdout.write(self.style.WARNING("No replicas configured."))
                return

            with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tmp:
                dump_path = tmp.name

            with open(dump_path, "w") as dump_file:
                call_command(
                    "dumpdata",
                    database="default",
                    exclude=["contenttypes", "auth.permission"],
                    stdout=dump_file,
                )

            for alias in replicas:
                self.stdout.write(self.style.WARNING(f"Syncing Postgres replica: {alias}"))
                call_command("migrate", database=alias, interactive=False, verbosity=0)
                call_command("flush", database=alias, interactive=False, verbosity=0)
                call_command("loaddata", dump_path, database=alias, verbosity=0)
                self.stdout.write(self.style.SUCCESS(f"Replica {alias} synced."))

            os.remove(dump_path)
            return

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
