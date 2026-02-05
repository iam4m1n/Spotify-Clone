from django.contrib.auth.models import User
from django.test import TestCase

from music.models import Album, Artist, Playlist, Song


class ModelStringTests(TestCase):
    def setUp(self):
        self.artist = Artist.objects.create(name="Radiohead")
        self.album = Album.objects.create(title="Kid A", artist=self.artist, year=2000)
        self.song = Song.objects.create(
            title="Everything In Its Right Place",
            artist=self.artist,
            album=self.album,
            duration_seconds=210,
        )
        self.user = User.objects.create_user(
            username="listener@example.com",
            email="listener@example.com",
            password="demo1234",
        )

    def test_artist_str(self):
        self.assertEqual(str(self.artist), "Radiohead")

    def test_album_str(self):
        self.assertEqual(str(self.album), "Kid A - Radiohead")

    def test_song_str(self):
        self.assertEqual(str(self.song), "Everything In Its Right Place - Radiohead")

    def test_playlist_str(self):
        playlist = Playlist.objects.create(user=self.user, name="Morning Mix")
        self.assertEqual(str(playlist), "Morning Mix (listener@example.com)")
