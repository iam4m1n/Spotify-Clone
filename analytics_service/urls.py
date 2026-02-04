from django.urls import path

from analytics_app import views

urlpatterns = [
    path("api/plays", views.ingest_play, name="ingest_play"),
    path("api/top", views.top_songs, name="top_songs"),
    path("health", views.health, name="health"),
]
