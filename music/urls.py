from django.urls import path

from . import views

urlpatterns = [
    path("api/register", views.register_view, name="register"),
    path("api/login", views.login_view, name="login"),
    path("api/logout", views.logout_view, name="logout"),
    path("api/me", views.me_view, name="me"),
    path("api/password-reset", views.password_reset_request_view, name="password_reset"),
    path("api/password-reset/confirm", views.password_reset_confirm_view, name="password_reset_confirm"),
    path("api/songs", views.songs_view, name="songs"),
    path("api/songs/<int:song_id>", views.song_detail_view, name="song_detail"),
    path("api/artists", views.artists_view, name="artists"),
    path("api/albums", views.albums_view, name="albums"),
    path("api/featured", views.featured_view, name="featured"),
    path("api/recent", views.recent_view, name="recent"),
    path("api/plays", views.play_view, name="plays"),
    path("api/library", views.library_view, name="library"),
    path("api/library/add", views.library_add_view, name="library_add"),
    path("api/library/remove", views.library_remove_view, name="library_remove"),
    path("api/likes", views.likes_view, name="likes"),
    path("api/likes/add", views.like_add_view, name="like_add"),
    path("api/likes/remove", views.like_remove_view, name="like_remove"),
    path("api/recommendations", views.recommendations_view, name="recommendations"),
    path("api/playlists", views.playlists_view, name="playlists"),
    path("api/playlists/<int:playlist_id>", views.playlist_detail_view, name="playlist_detail"),
    path("api/playlists/<int:playlist_id>/add", views.playlist_add_view, name="playlist_add"),
    path("api/playlists/<int:playlist_id>/remove", views.playlist_remove_view, name="playlist_remove"),
]
