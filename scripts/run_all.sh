#!/usr/bin/env bash
set -euo pipefail

# Boot everything needed for local dev + tests.
# Requires Docker and docker compose.

compose_cmd=(docker compose)

"${compose_cmd[@]}" up --build -d

"${compose_cmd[@]}" run --rm web python manage.py migrate
"${compose_cmd[@]}" run --rm analytics python analytics_service/manage.py migrate

"${compose_cmd[@]}" run --rm web python manage.py seed_data
"${compose_cmd[@]}" run --rm web python manage.py sync_replicas

"${compose_cmd[@]}" run --rm web python manage.py test music
"${compose_cmd[@]}" run --rm analytics python analytics_service/manage.py test analytics_app

cat <<'MSG'
All services are up and tests completed.
Web:        http://localhost:8000
Analytics:  http://localhost:8001
RS:         http://localhost:8002
Mailhog:    http://localhost:8025
RabbitMQ:   http://localhost:15672 (guest/guest)

To stop everything: docker compose down
MSG
