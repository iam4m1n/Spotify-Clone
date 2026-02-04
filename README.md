# Mini Spotify (Django + Vanilla JS)

## Run (Docker)
1. Build and start the app:
   - `docker compose up --build`
2. In another terminal, run migrations:
   - `docker compose run --rm web python manage.py migrate`
3. Seed demo data (songs + users):
   - `docker compose run --rm web python manage.py seed_data`
4. Sync read replicas (system design demo):
   - `docker compose run --rm web python manage.py sync_replicas`
3. (Optional) Create admin user:
   - `docker compose run --rm web python manage.py createsuperuser`
4. Open `http://localhost:8000`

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

## API (JSON)
- `POST /api/register` { email, password }
- `POST /api/login` { email, password }
- `POST /api/logout`
- `GET /api/me`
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
