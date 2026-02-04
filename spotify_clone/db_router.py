import os
import random

from django.conf import settings

READ_REPLICA_ALIASES = ["replica1", "replica2"]


def _available_replicas():
    available = []
    for alias in READ_REPLICA_ALIASES:
        cfg = settings.DATABASES.get(alias)
        if not cfg:
            continue
        name = str(cfg.get("NAME"))
        if name and os.path.exists(name):
            available.append(alias)
    return available


class ReadReplicaRouter:
    """Route reads to replicas (if available) and writes to primary."""

    def db_for_read(self, model, **hints):
        replicas = _available_replicas()
        if not replicas:
            return "default"
        return random.choice(replicas)

    def db_for_write(self, model, **hints):
        return "default"

    def allow_migrate(self, db, app_label, model_name=None, **hints):
        return db == "default"
