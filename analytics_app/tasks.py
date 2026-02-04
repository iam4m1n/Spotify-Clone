from celery import shared_task

from .models import PlayEvent


@shared_task(name="analytics_app.tasks.record_play")
def record_play(song_id, user_id=None):
    PlayEvent.objects.create(song_id=song_id, user_id=user_id)
    return True
