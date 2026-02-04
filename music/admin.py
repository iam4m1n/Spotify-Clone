from django.contrib import admin

from .models import Album, Artist, Genre, Like, LibraryEntry, Playlist, PlaylistItem, PlayEvent, Song


admin.site.register(Artist)
admin.site.register(Album)
admin.site.register(Genre)
admin.site.register(Song)
admin.site.register(LibraryEntry)
admin.site.register(Like)
admin.site.register(Playlist)
admin.site.register(PlaylistItem)
admin.site.register(PlayEvent)
