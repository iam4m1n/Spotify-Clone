import json
from unittest.mock import patch

import requests
from django.contrib.auth.models import User
from django.core import mail
from django.test import TestCase, override_settings

from music.models import Album, Artist, Genre, Like, LibraryEntry, PlayEvent, Playlist, PlaylistItem, Song


class MusicApiTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="listener@example.com",
            email="listener@example.com",
            password="demo1234",
        )
        self.artist = Artist.objects.create(name="Radiohead")
        self.album = Album.objects.create(title="Kid A", artist=self.artist, year=2000)
        self.genre = Genre.objects.create(name="Alternative")
        self.song = Song.objects.create(
            title="Everything In Its Right Place",
            artist=self.artist,
            album=self.album,
            duration_seconds=210,
        )
        self.song.genres.add(self.genre)
        self.song_two = Song.objects.create(
            title="Idioteque",
            artist=self.artist,
            album=self.album,
            duration_seconds=195,
        )

    def _post_json(self, url, payload):
        return self.client.post(url, data=json.dumps(payload), content_type="application/json")

    def test_register_login_logout_flow(self):
        payload = {"email": "new@example.com", "password": "secret123"}
        response = self._post_json("/api/register", payload)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["email"], payload["email"])

        response = self._post_json("/api/logout", {})
        self.assertEqual(response.status_code, 200)

        response = self.client.get("/api/me")
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.json()["user"])

        response = self._post_json("/api/login", payload)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["email"], payload["email"])

        response = self.client.get("/api/me")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["email"], payload["email"])

    def test_song_search_and_detail(self):
        response = self.client.get("/api/songs?q=right")
        self.assertEqual(response.status_code, 200)
        results = response.json()["results"]
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["title"], "Everything In Its Right Place")

        response = self.client.get(f"/api/songs/{self.song.id}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["id"], self.song.id)

    def test_library_and_likes_flow(self):
        self.client.force_login(self.user)

        response = self._post_json("/api/library/add", {"song_id": self.song.id})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(LibraryEntry.objects.filter(user=self.user, song=self.song).exists())

        response = self._post_json("/api/likes/add", {"song_id": self.song.id})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Like.objects.filter(user=self.user, song=self.song).exists())

        response = self.client.get("/api/library")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()["results"]), 1)

        response = self.client.get("/api/likes")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()["results"]), 1)

        response = self._post_json("/api/library/remove", {"song_id": self.song.id})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(LibraryEntry.objects.filter(user=self.user, song=self.song).exists())

        response = self._post_json("/api/likes/remove", {"song_id": self.song.id})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Like.objects.filter(user=self.user, song=self.song).exists())

    def test_playlists_flow(self):
        self.client.force_login(self.user)

        response = self._post_json("/api/playlists", {"name": "Road Trip"})
        self.assertEqual(response.status_code, 200)
        playlist_id = response.json()["id"]

        response = self._post_json(f"/api/playlists/{playlist_id}/add", {"song_id": self.song.id})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(PlaylistItem.objects.filter(playlist_id=playlist_id, song=self.song).exists())

        response = self.client.get(f"/api/playlists/{playlist_id}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()["songs"]), 1)

        response = self._post_json(f"/api/playlists/{playlist_id}/remove", {"song_id": self.song.id})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(PlaylistItem.objects.filter(playlist_id=playlist_id, song=self.song).exists())

    def test_play_records_event_and_sends_analytics(self):
        self.client.force_login(self.user)
        with patch("music.views.send_play_event", return_value=True) as send_play_event:
            response = self._post_json("/api/plays", {"song_id": self.song.id})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(PlayEvent.objects.filter(user=self.user, song=self.song).count(), 1)
            send_play_event.assert_called_once_with(self.song.id, self.user.id)

    def test_featured_falls_back_when_analytics_unavailable(self):
        PlayEvent.objects.create(user=self.user, song=self.song)
        with patch("music.views.requests.get", side_effect=requests.RequestException):
            response = self.client.get("/api/featured")
        self.assertEqual(response.status_code, 200)
        results = response.json()["results"]
        self.assertGreaterEqual(len(results), 1)
        self.assertEqual(results[0]["id"], self.song.id)

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_password_reset_request_sends_email(self):
        response = self._post_json("/api/password-reset", {"email": self.user.email})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("Reset your Mini Spotify password", mail.outbox[0].subject)
