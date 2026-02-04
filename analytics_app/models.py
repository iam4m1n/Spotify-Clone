from django.db import models


class PlayEvent(models.Model):
    song_id = models.IntegerField()
    user_id = models.IntegerField(null=True, blank=True)
    played_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-played_at"]
