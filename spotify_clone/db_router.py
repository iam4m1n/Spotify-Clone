import os
import random

from django.conf import settings
from django.db import connections

READ_REPLICA_ALIASES = ["replica1", "replica2"]
_REPLICA_READY = {}
_READ_REPLICA_ENABLED = os.environ.get("READ_REPLICA_ENABLED", "1") == "1"


def _available_replicas():
    if not _READ_REPLICA_ENABLED:
        return []
    available = []
    for alias in READ_REPLICA_ALIASES:
        cfg = settings.DATABASES.get(alias)
        if not cfg:
            continue
        engine = str(cfg.get("ENGINE", ""))
        if engine.endswith("sqlite3"):
            name = str(cfg.get("NAME"))
            if name and os.path.exists(name):
                available.append(alias)
            continue

        if _REPLICA_READY.get(alias):
            available.append(alias)
            continue

        try:
            conn = connections[alias]
            with conn.cursor() as cursor:
                tables = set(conn.introspection.table_names(cursor))
            required = {"django_migrations", "auth_user", "music_song"}
            if not required.issubset(tables):
                raise RuntimeError("migrations not applied")
            _REPLICA_READY[alias] = True
            available.append(alias)
        except Exception:
            # Replica not ready yet; fall back to default.
            _REPLICA_READY.pop(alias, None)
    return available


class ReadReplicaRouter:
    """Route reads to replicas (if available) and writes to primary."""

    def db_for_read(self, model, **hints):
        if model._meta.app_label in {"auth", "admin", "contenttypes", "sessions"}:
            return "default"
        replicas = _available_replicas()
        if not replicas:
            return "default"
        return random.choice(replicas)

    def db_for_write(self, model, **hints):
        return "default"

    def allow_migrate(self, db, app_label, model_name=None, **hints):
        return db in ("default", "replica1", "replica2")
