# Mini Spotify (Django + Vanilla JS)

## Run (Docker)
1. Build and start the app:
   - `docker compose up --build`
2. In another terminal, run migrations:
   - `docker compose run --rm web python manage.py migrate`
3. Seed demo data (songs + users):
   - `docker compose run --rm web python manage.py seed_data`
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

## API (JSON)
- `POST /api/register` { email, password }
- `POST /api/login` { email, password }
- `POST /api/logout`
- `GET /api/me`
- `GET /api/songs?q=...`
- `GET /api/songs/<id>`
- `GET /api/library`
- `POST /api/library/add` { song_id }
- `POST /api/library/remove` { song_id }
- `GET /api/likes`
- `POST /api/likes/add` { song_id }
- `POST /api/likes/remove` { song_id }
- `GET /api/recommendations`
