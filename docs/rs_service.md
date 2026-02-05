# Recommendation Service (RS)

## Purpose
Standalone microservice that powers `/api/recommendations` in the web app.
It supports two modes:
- **Cold-start**: popularity-based (top plays/likes).
- **Hybrid**: content + collaborative + popularity (using the RS model).

## Cold Start vs Hybrid
- If a user has fewer than `RS_MIN_INTERACTIONS`, the service returns popularity-based recommendations.
- Otherwise, it returns hybrid recommendations.
- You can override behavior with `mode=cold` or `mode=hybrid`.

## Endpoints
- `GET /health`
- `GET /api/recommendations?user_id=1&limit=20&mode=auto`

## Data Sources
- Tracks from `music_song` (with genre and artist)
- Interactions from:
  - `music_playevent` (event = play)
  - `music_like` (event = like)

## Feature Notes
The hybrid model expects audio features. For this project, deterministic
placeholder features are generated from `track_id` to keep the demo self-contained.

## Configuration
Environment variables:
- `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`
- `RS_MIN_INTERACTIONS` (default: 5)
- `RS_REFRESH_SECONDS` (default: 60)

## Local Usage (Docker)
- RS service runs on `http://localhost:8002` when `docker compose up` is used.
