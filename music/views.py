import json
from difflib import SequenceMatcher

import requests
from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.db.models import Case, Count, Q, When
from django.http import JsonResponse
from django.shortcuts import render
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_http_methods

from .analytics_client import send_play_event
from .models import Genre, Like, LibraryEntry, PlayEvent, Playlist, PlaylistItem, Song


@ensure_csrf_cookie
def index(request):
    return render(request, "index.html")


def _json_body(request):
    try:
        return json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return {}


def _song_to_dict(song, user=None):
    liked = False
    in_library = False
    if user and user.is_authenticated:
        liked = Like.objects.filter(user=user, song=song).exists()
        in_library = LibraryEntry.objects.filter(user=user, song=song).exists()
    return {
        "id": song.id,
        "title": song.title,
        "artist": song.artist.name,
        "album": song.album.title if song.album else None,
        "genres": [g.name for g in song.genres.all()],
        "duration_seconds": song.duration_seconds,
        "audio_url": song.audio_file.url if song.audio_file else None,
        "liked": liked,
        "in_library": in_library,
    }


def _artist_to_dict(artist):
    return {
        "id": artist.id,
        "name": artist.name,
        "song_count": getattr(artist, "song_count", 0),
    }


def _album_to_dict(album):
    return {
        "id": album.id,
        "title": album.title,
        "artist": album.artist.name,
        "year": album.year,
        "song_count": getattr(album, "song_count", 0),
    }


def _rs_recommendations(user_id, limit=20):
    base_url = getattr(settings, "RS_BASE_URL", "")
    if not base_url:
        return None
    try:
        resp = requests.get(
            f"{base_url}/api/recommendations",
            params={"user_id": user_id, "limit": limit},
            timeout=1.5,
        )
        if not resp.ok:
            return None
        ids = resp.json().get("results", [])
        return [int(item) for item in ids if item]
    except requests.RequestException:
        return None


def _fallback_recommendations(user, limit=20):
    liked = Like.objects.filter(user=user).values_list("song_id", flat=True)
    if liked:
        top_genres = (
            Genre.objects.filter(song__like__user=user)
            .annotate(cnt=Count("id"))
            .order_by("-cnt")
            .values_list("id", flat=True)[:3]
        )
        songs = (
            Song.objects.filter(genres__id__in=list(top_genres))
            .exclude(id__in=liked)
            .distinct()
            .select_related("artist", "album")
            .prefetch_related("genres")
        )[:limit]
    else:
        songs = (
            Song.objects.annotate(like_count=Count("like"))
            .order_by("-like_count", "title")
            .select_related("artist", "album")
            .prefetch_related("genres")[:limit]
        )
    return songs


@require_http_methods(["POST"])
def register_view(request):
    data = _json_body(request)
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    if not email or not password:
        return JsonResponse({"error": "email and password are required"}, status=400)
    if User.objects.filter(username=email).exists():
        return JsonResponse({"error": "user already exists"}, status=400)
    user = User.objects.create_user(username=email, email=email, password=password)
    login(request, user)
    return JsonResponse({"id": user.id, "email": user.email})


@require_http_methods(["POST"])
def login_view(request):
    data = _json_body(request)
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    user = authenticate(request, username=email, password=password)
    if user is None:
        return JsonResponse({"error": "invalid credentials"}, status=400)
    login(request, user)
    return JsonResponse({"id": user.id, "email": user.email})


@require_http_methods(["POST"])
def logout_view(request):
    logout(request)
    return JsonResponse({"ok": True})


@require_http_methods(["GET"])
def me_view(request):
    if not request.user.is_authenticated:
        return JsonResponse({"user": None})
    return JsonResponse({"id": request.user.id, "email": request.user.email})


@require_http_methods(["POST"])
def password_reset_request_view(request):
    data = _json_body(request)
    email = (data.get("email") or "").strip().lower()
    if not email:
        return JsonResponse({"error": "email required"}, status=400)

    user = User.objects.filter(email=email).first()
    if user:
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)
        reset_url = f"{settings.FRONTEND_BASE_URL}/reset?uid={uid}&token={token}"
        send_mail(
            subject="Reset your Mini Spotify password",
            message=f"Reset your password using this link: {reset_url}",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email],
            fail_silently=True,
        )
    return JsonResponse({"ok": True})


@require_http_methods(["POST"])
def password_reset_confirm_view(request):
    data = _json_body(request)
    uid = data.get("uid")
    token = data.get("token")
    new_password = data.get("new_password")
    if not uid or not token or not new_password:
        return JsonResponse({"error": "uid, token, and new_password required"}, status=400)

    try:
        user_id = force_str(urlsafe_base64_decode(uid))
        user = User.objects.get(pk=user_id)
    except (User.DoesNotExist, ValueError, TypeError):
        return JsonResponse({"error": "invalid user"}, status=400)

    if not default_token_generator.check_token(user, token):
        return JsonResponse({"error": "invalid token"}, status=400)

    user.set_password(new_password)
    user.save()
    return JsonResponse({"ok": True})


@require_http_methods(["GET"])
def songs_view(request):
    query = (request.GET.get("q") or "").strip().lower()
    songs = Song.objects.select_related("artist", "album").prefetch_related("genres")
    if query:
        candidates = songs.filter(
            Q(title__icontains=query)
            | Q(artist__name__icontains=query)
            | Q(album__title__icontains=query)
        ).distinct()

        scored = []
        for song in candidates:
            title = song.title.lower()
            artist = song.artist.name.lower()
            album = song.album.title.lower() if song.album else ""
            hay = f"{title} {artist} {album}"
            score = SequenceMatcher(None, query, hay).ratio()
            if query in title:
                score += 0.4
            if title.startswith(query):
                score += 0.3
            if query in artist:
                score += 0.2
            if score >= 0.2:
                scored.append((score, song))
        scored.sort(key=lambda item: item[0], reverse=True)
        songs = [song for _, song in scored]
    else:
        songs = list(songs.order_by("title")[:200])

    return JsonResponse({"results": [_song_to_dict(song, request.user) for song in songs]})


@require_http_methods(["GET"])
def song_detail_view(request, song_id):
    try:
        song = Song.objects.select_related("artist", "album").prefetch_related("genres").get(id=song_id)
    except Song.DoesNotExist:
        return JsonResponse({"error": "not found"}, status=404)
    return JsonResponse(_song_to_dict(song, request.user))


@require_http_methods(["GET"])
def artists_view(request):
    artists = Song.objects.values("artist__id", "artist__name").annotate(song_count=Count("id")).order_by("-song_count")
    results = [
        {"id": item["artist__id"], "name": item["artist__name"], "song_count": item["song_count"]}
        for item in artists
    ]
    return JsonResponse({"results": results})


@require_http_methods(["GET"])
def albums_view(request):
    albums = (
        Song.objects.values("album__id", "album__title", "album__artist__name", "album__year")
        .annotate(song_count=Count("id"))
        .order_by("-song_count")
    )
    results = [
        {
            "id": item["album__id"],
            "title": item["album__title"],
            "artist": item["album__artist__name"],
            "year": item["album__year"],
            "song_count": item["song_count"],
        }
        for item in albums
        if item["album__id"] is not None
    ]
    return JsonResponse({"results": results})


@login_required
@require_http_methods(["GET"])
def library_view(request):
    entries = (
        LibraryEntry.objects.filter(user=request.user)
        .select_related("song", "song__artist", "song__album")
        .prefetch_related("song__genres")
    )
    songs = [entry.song for entry in entries]
    return JsonResponse({"results": [_song_to_dict(song, request.user) for song in songs]})


@login_required
@require_http_methods(["POST"])
def library_add_view(request):
    data = _json_body(request)
    song_id = data.get("song_id")
    if not song_id:
        return JsonResponse({"error": "song_id required"}, status=400)
    try:
        song = Song.objects.get(id=song_id)
    except Song.DoesNotExist:
        return JsonResponse({"error": "not found"}, status=404)
    LibraryEntry.objects.get_or_create(user=request.user, song=song)
    return JsonResponse({"ok": True})


@login_required
@require_http_methods(["POST"])
def library_remove_view(request):
    data = _json_body(request)
    song_id = data.get("song_id")
    if not song_id:
        return JsonResponse({"error": "song_id required"}, status=400)
    LibraryEntry.objects.filter(user=request.user, song_id=song_id).delete()
    return JsonResponse({"ok": True})


@login_required
@require_http_methods(["GET"])
def likes_view(request):
    likes = (
        Like.objects.filter(user=request.user)
        .select_related("song", "song__artist", "song__album")
        .prefetch_related("song__genres")
    )
    songs = [like.song for like in likes]
    return JsonResponse({"results": [_song_to_dict(song, request.user) for song in songs]})


@login_required
@require_http_methods(["POST"])
def like_add_view(request):
    data = _json_body(request)
    song_id = data.get("song_id")
    if not song_id:
        return JsonResponse({"error": "song_id required"}, status=400)
    try:
        song = Song.objects.get(id=song_id)
    except Song.DoesNotExist:
        return JsonResponse({"error": "not found"}, status=404)
    Like.objects.get_or_create(user=request.user, song=song)
    return JsonResponse({"ok": True})


@login_required
@require_http_methods(["POST"])
def like_remove_view(request):
    data = _json_body(request)
    song_id = data.get("song_id")
    if not song_id:
        return JsonResponse({"error": "song_id required"}, status=400)
    Like.objects.filter(user=request.user, song_id=song_id).delete()
    return JsonResponse({"ok": True})


@login_required
@require_http_methods(["GET"])
def recommendations_view(request):
    try:
        limit = int(request.GET.get("limit", 20))
    except (TypeError, ValueError):
        limit = 20
    limit = max(1, min(limit, 100))
    rs_ids = _rs_recommendations(request.user.id, limit=limit)
    if rs_ids:
        order = Case(*[When(id=pk, then=pos) for pos, pk in enumerate(rs_ids)])
        songs = list(
            Song.objects.filter(id__in=rs_ids)
            .select_related("artist", "album")
            .prefetch_related("genres")
            .order_by(order)
        )
        return JsonResponse({"results": [_song_to_dict(song, request.user) for song in songs]})

    songs = _fallback_recommendations(request.user, limit=limit)
    return JsonResponse({"results": [_song_to_dict(song, request.user) for song in songs]})


@login_required
@require_http_methods(["GET"])
def recent_view(request):
    events = (
        PlayEvent.objects.filter(user=request.user)
        .select_related("song", "song__artist", "song__album")
        .prefetch_related("song__genres")[:30]
    )
    songs = [event.song for event in events]
    return JsonResponse({"results": [_song_to_dict(song, request.user) for song in songs]})


@require_http_methods(["GET"])
def featured_view(request):
    songs = []
    try:
        resp = requests.get(f"{settings.ANALYTICS_BASE_URL}/api/top?limit=20", timeout=1.5)
        if resp.ok:
            results = resp.json().get("results", [])
            ids = [item.get("song_id") for item in results if item.get("song_id")]
            if ids:
                order = Case(*[When(id=pk, then=pos) for pos, pk in enumerate(ids)])
                songs = list(
                    Song.objects.filter(id__in=ids)
                    .select_related("artist", "album")
                    .prefetch_related("genres")
                    .order_by(order)
                )
    except requests.RequestException:
        songs = []

    if not songs:
        by_plays = (
            Song.objects.annotate(play_count=Count("playevent"))
            .order_by("-play_count", "title")
            .select_related("artist", "album")
            .prefetch_related("genres")[:20]
        )
        if by_plays and by_plays[0].play_count > 0:
            songs = by_plays
        else:
            songs = (
                Song.objects.annotate(like_count=Count("like"))
                .order_by("-like_count", "title")
                .select_related("artist", "album")
                .prefetch_related("genres")[:20]
            )
    return JsonResponse({"results": [_song_to_dict(song, request.user) for song in songs]})


@login_required
@require_http_methods(["POST"])
def play_view(request):
    data = _json_body(request)
    song_id = data.get("song_id")
    if not song_id:
        return JsonResponse({"error": "song_id required"}, status=400)
    try:
        song = Song.objects.get(id=song_id)
    except Song.DoesNotExist:
        return JsonResponse({"error": "not found"}, status=404)
    PlayEvent.objects.create(user=request.user, song=song)
    send_play_event(song.id, request.user.id if request.user.is_authenticated else None)
    return JsonResponse({"ok": True})


@login_required
@require_http_methods(["GET", "POST"])
def playlists_view(request):
    if request.method == "POST":
        data = _json_body(request)
        name = (data.get("name") or "").strip()
        if not name:
            return JsonResponse({"error": "name required"}, status=400)
        playlist, _ = Playlist.objects.get_or_create(user=request.user, name=name)
        return JsonResponse({"id": playlist.id, "name": playlist.name})

    playlists = Playlist.objects.filter(user=request.user).order_by("name")
    results = [{"id": p.id, "name": p.name} for p in playlists]
    return JsonResponse({"results": results})


@login_required
@require_http_methods(["GET"])
def playlist_detail_view(request, playlist_id):
    try:
        playlist = Playlist.objects.get(id=playlist_id, user=request.user)
    except Playlist.DoesNotExist:
        return JsonResponse({"error": "not found"}, status=404)
    items = (
        PlaylistItem.objects.filter(playlist=playlist)
        .select_related("song", "song__artist", "song__album")
        .prefetch_related("song__genres")
    )
    songs = [item.song for item in items]
    return JsonResponse({"id": playlist.id, "name": playlist.name, "songs": [_song_to_dict(song, request.user) for song in songs]})


@login_required
@require_http_methods(["POST"])
def playlist_add_view(request, playlist_id):
    data = _json_body(request)
    song_id = data.get("song_id")
    if not song_id:
        return JsonResponse({"error": "song_id required"}, status=400)
    try:
        playlist = Playlist.objects.get(id=playlist_id, user=request.user)
    except Playlist.DoesNotExist:
        return JsonResponse({"error": "playlist not found"}, status=404)
    try:
        song = Song.objects.get(id=song_id)
    except Song.DoesNotExist:
        return JsonResponse({"error": "song not found"}, status=404)
    PlaylistItem.objects.get_or_create(playlist=playlist, song=song)
    return JsonResponse({"ok": True})


@login_required
@require_http_methods(["POST"])
def playlist_remove_view(request, playlist_id):
    data = _json_body(request)
    song_id = data.get("song_id")
    if not song_id:
        return JsonResponse({"error": "song_id required"}, status=400)
    PlaylistItem.objects.filter(playlist_id=playlist_id, playlist__user=request.user, song_id=song_id).delete()
    return JsonResponse({"ok": True})
