import json
from datetime import timedelta

from django.db.models import Count
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from .models import PlayEvent


def _json_body(request):
    try:
        return json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return {}


@require_http_methods(["POST"])
def ingest_play(request):
    data = _json_body(request)
    song_id = data.get("song_id")
    user_id = data.get("user_id")
    if not song_id:
        return JsonResponse({"error": "song_id required"}, status=400)
    PlayEvent.objects.create(song_id=song_id, user_id=user_id)
    return JsonResponse({"ok": True})


@require_http_methods(["GET"])
def top_songs(request):
    try:
        limit = int(request.GET.get("limit", 20))
    except ValueError:
        limit = 20

    try:
        days = int(request.GET.get("days", 30))
    except ValueError:
        days = 30

    qs = PlayEvent.objects
    if days > 0:
        qs = qs.filter(played_at__gte=timezone.now() - timedelta(days=days))

    top = list(
        qs.values("song_id")
        .annotate(play_count=Count("id"))
        .order_by("-play_count")[:limit]
    )
    return JsonResponse({"results": top})


def health(request):
    return JsonResponse({"ok": True})
