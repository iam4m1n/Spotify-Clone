# Mini Spotify (Django + Vanilla JS)

## Run (Docker)
1. Build and start the app:
   - `docker compose up --build`
2. In another terminal, run migrations:
   - `docker compose run --rm web python manage.py migrate`
   - `docker compose run --rm analytics python analytics_service/manage.py migrate`
3. Seed demo data (songs + users):
   - `docker compose run --rm web python manage.py seed_data`
4. Sync read replicas (system design demo):
   - `docker compose run --rm web python manage.py sync_replicas`
5. (Optional) Create admin user:
   - `docker compose run --rm web python manage.py createsuperuser`
6. Open `http://localhost:8000`
7. Mailhog UI (SMTP inbox): `http://localhost:8025`
8. RabbitMQ management UI: `http://localhost:15672` (guest/guest)

## One-Command Setup (Docker + Tests)
- `./scripts/run_all.sh`

## Troubleshooting
- If `analytics` fails with `cannot import name 'Celery'`, rebuild after pulling latest changes (this was a module name collision).

## Add Songs
Use Django admin (`/admin`) to create Artists, Albums, Genres, and Songs.
Upload audio files on Song records (stored in `media/`).

## Demo Users
- `alex@demo.com` / `demo1234`
- `mira@demo.com` / `demo1234`
- `jo@demo.com` / `demo1234`

## Notes
- Seeded songs do not include audio files. Add MP3 files via `/admin` if you want playback.
- The UI is multi-page (client-side routing). Direct refresh of routes is supported by Django catch-all routing.
- If you already have a local `db.sqlite3` from a previous schema, delete it. This project now uses Postgres.
- Reads are load-balanced across two Postgres read replicas (`spotify_read_1`, `spotify_read_2`). Writes always go to `spotify`.
- If `sync_replicas` fails due to duplicate content types, reset replica databases by running `docker compose down -v` and re-run migrations.
- Auth/session/admin reads always go to the primary DB to avoid stale or missing auth tables on replicas.

## New Features (Spotify-like)
- Multi-page navigation (Home, Search, Library, Likes, Recommendations, Playlists, Recent, Artists, Albums)
- Top charts (`/api/featured`) based on plays or likes
- Recently played (`/api/recent`) and play tracking (`/api/plays`)
- Playlists (create/list/add/remove)
- Artists and albums index pages

## System Design Extras
- Read replicas: `replica1` and `replica2` are configured in `spotify_clone/settings.py` and used by `spotify_clone/db_router.py` for read queries.
- For local dev, replicas run on the same Postgres instance (separate databases). In real deployment, they'd be actual read replicas.
- `sync_replicas` uses `dumpdata/loaddata` to copy data into replicas for demo purposes.
- Microservices:
  - `web` (core API + SPA)
  - `analytics` (play events + top charts)
  - `analytics_worker` (RabbitMQ consumer via Celery)
  - `rs` (recommendation system service: cold-start + hybrid)
  - `rabbitmq` (message broker)
  - `mailhog` (SMTP inbox for password reset emails)
  - Analytics API: `GET http://localhost:8001/api/top`, `POST http://localhost:8001/api/plays`
  - RS API: `GET http://localhost:8002/api/recommendations?user_id=1&limit=20`

## Password Reset
1. Go to `/forgot` and request a reset email.
2. Open the reset link from Mailhog (`http://localhost:8025`).
3. Set your new password on `/reset`.

## API (JSON)
- `POST /api/register` { email, password }
- `POST /api/login` { email, password }
- `POST /api/logout`
- `GET /api/me`
- `POST /api/password-reset` { email }
- `POST /api/password-reset/confirm` { uid, token, new_password }
- `GET /api/songs?q=...`
- `GET /api/songs/<id>`
- `GET /api/artists`
- `GET /api/albums`
- `GET /api/featured`
- `GET /api/recent`
- `POST /api/plays` { song_id }
- `GET /api/library`
- `POST /api/library/add` { song_id }
- `POST /api/library/remove` { song_id }
- `GET /api/likes`
- `POST /api/likes/add` { song_id }
- `POST /api/likes/remove` { song_id }
- `GET /api/recommendations`
- `GET /api/playlists`
- `POST /api/playlists` { name }
- `GET /api/playlists/<id>`
- `POST /api/playlists/<id>/add` { song_id }
- `POST /api/playlists/<id>/remove` { song_id }
