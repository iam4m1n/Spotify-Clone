import os

from celery import Celery

BROKER_URL = os.environ.get("CELERY_BROKER_URL", "amqp://rabbitmq:5672//")
TASK_NAME = os.environ.get("ANALYTICS_TASK_NAME", "analytics_app.tasks.record_play")

celery_app = Celery("mini_spotify", broker=BROKER_URL)


def send_play_event(song_id, user_id=None):
    try:
        celery_app.send_task(TASK_NAME, args=[song_id, user_id])
    except Exception:
        # Best-effort; analytics should not break playback.
        return False
    return True
