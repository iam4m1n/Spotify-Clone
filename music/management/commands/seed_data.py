from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from music.analytics_client import send_play_event
from music.models import Album, Artist, Genre, Like, LibraryEntry, PlayEvent, Playlist, PlaylistItem, Song


class Command(BaseCommand):
    help = "Seed the database with demo users and songs"

    def handle(self, *args, **options):
        users = [
            ("alex@demo.com", "demo1234"),
            ("mira@demo.com", "demo1234"),
            ("jo@demo.com", "demo1234"),
        ]
        created_users = []
        for email, password in users:
            user, created = User.objects.get_or_create(username=email, defaults={"email": email})
            if created:
                user.set_password(password)
                user.save()
            created_users.append(user)

        genres = ["Synthwave", "Lo-fi", "Indie", "Hip-hop", "Ambient", "Electronic"]
        genre_objs = {}
        for name in genres:
            genre_objs[name], _ = Genre.objects.get_or_create(name=name)

        artists = ["Nova Pulse", "Glass Echo", "Midnight Arcade", "Skyline Drift", "The Quiet City"]
        artist_objs = {}
        for name in artists:
            artist_objs[name], _ = Artist.objects.get_or_create(name=name)

        albums = [
            ("Neon Horizon", "Nova Pulse", 2020),
            ("Afterglow", "Glass Echo", 2019),
            ("Midnight Run", "Midnight Arcade", 2021),
            ("City Lights", "Skyline Drift", 2018),
            ("Soft Signals", "The Quiet City", 2022),
        ]
        album_objs = {}
        for title, artist_name, year in albums:
            artist = artist_objs[artist_name]
            album, _ = Album.objects.get_or_create(title=title, artist=artist, defaults={"year": year})
            album_objs[(title, artist_name)] = album

        songs = [
            ("Silver Streets", "Nova Pulse", "Neon Horizon", ["Synthwave", "Electronic"], 214),
            ("Drive At Dawn", "Nova Pulse", "Neon Horizon", ["Synthwave"], 201),
            ("Low Tide", "Glass Echo", "Afterglow", ["Lo-fi", "Ambient"], 180),
            ("Slow Motion", "Glass Echo", "Afterglow", ["Lo-fi"], 164),
            ("Neon Runner", "Midnight Arcade", "Midnight Run", ["Electronic", "Hip-hop"], 205),
            ("Velocity", "Midnight Arcade", "Midnight Run", ["Electronic"], 192),
            ("Coastline", "Skyline Drift", "City Lights", ["Indie"], 231),
            ("Rooftop Sky", "Skyline Drift", "City Lights", ["Indie", "Ambient"], 246),
            ("Soft Signals", "The Quiet City", "Soft Signals", ["Ambient"], 260),
            ("Fading Lines", "The Quiet City", "Soft Signals", ["Ambient", "Lo-fi"], 238),
        ]

        song_objs = []
        for title, artist_name, album_title, genre_list, duration in songs:
            artist = artist_objs[artist_name]
            album = album_objs[(album_title, artist_name)]
            song, _ = Song.objects.get_or_create(
                title=title,
                artist=artist,
                album=album,
                defaults={"duration_seconds": duration},
            )
            song.genres.set([genre_objs[g] for g in genre_list])
            song_objs.append(song)

        # Seed likes and library entries
        if created_users and song_objs:
            Like.objects.get_or_create(user=created_users[0], song=song_objs[0])
            Like.objects.get_or_create(user=created_users[0], song=song_objs[1])
            Like.objects.get_or_create(user=created_users[1], song=song_objs[2])
            Like.objects.get_or_create(user=created_users[1], song=song_objs[3])
            LibraryEntry.objects.get_or_create(user=created_users[0], song=song_objs[2])
            LibraryEntry.objects.get_or_create(user=created_users[2], song=song_objs[4])
            playlist, _ = Playlist.objects.get_or_create(user=created_users[0], name="Night Drives")
            PlaylistItem.objects.get_or_create(playlist=playlist, song=song_objs[0])
            PlaylistItem.objects.get_or_create(playlist=playlist, song=song_objs[4])
            PlayEvent.objects.create(user=created_users[0], song=song_objs[0])
            PlayEvent.objects.create(user=created_users[0], song=song_objs[1])
            PlayEvent.objects.create(user=created_users[1], song=song_objs[2])
            send_play_event(song_objs[0].id, created_users[0].id)
            send_play_event(song_objs[1].id, created_users[0].id)
            send_play_event(song_objs[2].id, created_users[1].id)

        self.stdout.write(self.style.SUCCESS("Seeded demo users and songs."))
