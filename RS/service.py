import os
import time
from typing import List, Optional

import numpy as np
import pandas as pd
import psycopg
from fastapi import FastAPI, HTTPException, Query

from models.hybrid import HybridRecommender
from models.popularity import PopularityRecommender

DB_HOST = os.environ.get("POSTGRES_HOST", "db")
DB_PORT = int(os.environ.get("POSTGRES_PORT", "5432"))
DB_NAME = os.environ.get("POSTGRES_DB", "spotify")
DB_USER = os.environ.get("POSTGRES_USER", "postgres")
DB_PASSWORD = os.environ.get("POSTGRES_PASSWORD", "postgres")

MIN_INTERACTIONS = int(os.environ.get("RS_MIN_INTERACTIONS", "5"))
REFRESH_SECONDS = int(os.environ.get("RS_REFRESH_SECONDS", "60"))

DEFAULT_LIMIT = 20

app = FastAPI(title="Mini Spotify RS Service", version="1.0")


class ModelStore:
    def __init__(self):
        self.model: Optional[HybridRecommender] = None
        self.pop: Optional[PopularityRecommender] = None
        self.tracks: pd.DataFrame = pd.DataFrame()
        self.interactions: pd.DataFrame = pd.DataFrame(columns=["user_id", "track_id", "event"])
        self.last_loaded: float = 0.0


STORE = ModelStore()


def _dsn() -> str:
    return (
        f"host={DB_HOST} port={DB_PORT} dbname={DB_NAME} "
        f"user={DB_USER} password={DB_PASSWORD}"
    )


def _connect():
    return psycopg.connect(_dsn(), connect_timeout=3)


def _build_features(track_ids: List[int]) -> np.ndarray:
    rows = []
    for tid in track_ids:
        rng = np.random.default_rng(int(tid))
        danceability = float(rng.random())
        energy = float(rng.random())
        valence = float(rng.random())
        acousticness = float(rng.random())
        tempo = float(60 + rng.random() * 120)
        rows.append([danceability, energy, valence, acousticness, tempo])
    return np.array(rows, dtype=float)


def _load_tracks(conn) -> pd.DataFrame:
    query = """
        SELECT s.id AS track_id,
               s.title AS track_name,
               s.artist_id AS artist_id,
               MIN(g.name) AS genre
        FROM music_song s
        LEFT JOIN music_song_genres sg ON sg.song_id = s.id
        LEFT JOIN music_genre g ON g.id = sg.genre_id
        GROUP BY s.id, s.title, s.artist_id
        ORDER BY s.id
    """
    rows = conn.execute(query).fetchall()
    if not rows:
        return pd.DataFrame(
            columns=["track_id", "track_name", "artist_id", "genre", "danceability", "energy", "valence", "acousticness", "tempo"]
        )
    tracks = pd.DataFrame(rows, columns=["track_id", "track_name", "artist_id", "genre"])
    tracks["genre"] = tracks["genre"].fillna("unknown")

    features = _build_features(tracks["track_id"].astype(int).tolist())
    tracks["danceability"] = features[:, 0]
    tracks["energy"] = features[:, 1]
    tracks["valence"] = features[:, 2]
    tracks["acousticness"] = features[:, 3]
    tracks["tempo"] = features[:, 4]
    return tracks


def _load_interactions(conn) -> pd.DataFrame:
    query = """
        SELECT user_id, song_id AS track_id, 'play' AS event
        FROM music_playevent
        WHERE user_id IS NOT NULL
        UNION ALL
        SELECT user_id, song_id AS track_id, 'like' AS event
        FROM music_like
        WHERE user_id IS NOT NULL
    """
    rows = conn.execute(query).fetchall()
    if not rows:
        return pd.DataFrame(columns=["user_id", "track_id", "event"])
    return pd.DataFrame(rows, columns=["user_id", "track_id", "event"])


def _refresh_models(force: bool = False) -> None:
    now = time.time()
    if not force and STORE.last_loaded and (now - STORE.last_loaded) < REFRESH_SECONDS:
        return

    with _connect() as conn:
        tracks = _load_tracks(conn)
        interactions = _load_interactions(conn)

    STORE.tracks = tracks
    STORE.interactions = interactions
    STORE.pop = PopularityRecommender()
    STORE.pop.fit(interactions)

    if tracks.empty:
        STORE.model = None
        STORE.last_loaded = now
        return

    model = HybridRecommender(alpha=0.6, beta=0.25, gamma=0.15)
    model.fit(tracks, interactions)
    STORE.model = model
    STORE.last_loaded = now


def _fallback_top_tracks(limit: int) -> List[int]:
    if STORE.tracks.empty:
        return []
    return STORE.tracks["track_id"].astype(int).tolist()[:limit]


def _recommend_popularity(user_id: int, limit: int) -> List[int]:
    if STORE.pop is None:
        return _fallback_top_tracks(limit)
    recs = STORE.pop.recommend(user_id, interactions=STORE.interactions, k=limit, filter_seen=True)
    if not recs:
        return _fallback_top_tracks(limit)
    return recs


def _recommend_hybrid(user_id: int, limit: int) -> List[int]:
    if STORE.model is None:
        return _recommend_popularity(user_id, limit)
    recs = STORE.model.recommend(user_id, interactions=STORE.interactions, k=limit, filter_seen=True)
    if not recs:
        return _recommend_popularity(user_id, limit)
    return recs


@app.get("/health")
def health():
    return {"ok": True, "tracks": int(len(STORE.tracks)), "interactions": int(len(STORE.interactions))}


@app.get("/api/recommendations")
def recommendations(
    user_id: int = Query(..., ge=1),
    limit: int = Query(DEFAULT_LIMIT, ge=1, le=100),
    mode: str = Query("auto", pattern="^(auto|cold|hybrid)$"),
):
    try:
        _refresh_models()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"model_refresh_failed: {exc}")

    interactions = STORE.interactions
    if interactions.empty:
        return {"user_id": user_id, "mode": "cold", "results": _fallback_top_tracks(limit)}

    user_interactions = interactions[interactions.user_id == user_id]
    interaction_count = int(len(user_interactions))

    if mode == "cold":
        return {"user_id": user_id, "mode": "cold", "results": _recommend_popularity(user_id, limit)}
    if mode == "hybrid":
        return {"user_id": user_id, "mode": "hybrid", "results": _recommend_hybrid(user_id, limit)}

    # auto
    if interaction_count < MIN_INTERACTIONS:
        return {"user_id": user_id, "mode": "cold", "results": _recommend_popularity(user_id, limit)}
    return {"user_id": user_id, "mode": "hybrid", "results": _recommend_hybrid(user_id, limit)}
