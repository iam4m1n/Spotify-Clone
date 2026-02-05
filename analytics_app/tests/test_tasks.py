from django.test import TestCase

from analytics_app.models import PlayEvent
from analytics_app.tasks import record_play


class AnalyticsTaskTests(TestCase):
    def test_record_play_creates_event(self):
        self.assertEqual(PlayEvent.objects.count(), 0)
        result = record_play(42, 7)
        self.assertTrue(result)
        self.assertTrue(PlayEvent.objects.filter(song_id=42, user_id=7).exists())
