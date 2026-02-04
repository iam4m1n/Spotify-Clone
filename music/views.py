import json
from difflib import SequenceMatcher

from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Count
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_http_methods

from .models import Genre, Like, LibraryEntry, Song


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


@require_http_methods(["GET"])
def songs_view(request):
    query = (request.GET.get("q") or "").strip().lower()
    songs = Song.objects.select_related("artist", "album").prefetch_related("genres")
    if query:
        scored = []
        for song in songs:
            hay = f\"{song.title} {song.artist.name} {song.album.title if song.album else ''}\".lower()
            score = SequenceMatcher(None, query, hay).ratio()
            if score >= 0.3:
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
    liked = Like.objects.filter(user=request.user).values_list("song_id", flat=True)
    if liked:
        top_genres = (
            Genre.objects.filter(song__like__user=request.user)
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
        )[:20]
    else:
        songs = (
            Song.objects.annotate(like_count=Count("like"))
            .order_by("-like_count", "title")
            .select_related("artist", "album")
            .prefetch_related("genres")[:20]
        )
    return JsonResponse({"results": [_song_to_dict(song, request.user) for song in songs]})
