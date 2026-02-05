import json

from django.test import TestCase

from analytics_app.models import PlayEvent


class AnalyticsApiTests(TestCase):
    def _post_json(self, url, payload):
        return self.client.post(url, data=json.dumps(payload), content_type="application/json")

    def test_ingest_play_requires_song_id(self):
        response = self._post_json("/api/plays", {"user_id": 10})
        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.json())

    def test_ingest_play_creates_event(self):
        response = self._post_json("/api/plays", {"song_id": 55, "user_id": 9})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(PlayEvent.objects.filter(song_id=55, user_id=9).exists())

    def test_top_songs_orders_by_play_count(self):
        PlayEvent.objects.create(song_id=1)
        PlayEvent.objects.create(song_id=1)
        PlayEvent.objects.create(song_id=2)

        response = self.client.get("/api/top?limit=2&days=0")
        self.assertEqual(response.status_code, 200)
        results = response.json()["results"]
        self.assertEqual(results[0]["song_id"], 1)
        self.assertEqual(results[0]["play_count"], 2)

    def test_health_ok(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["ok"])
