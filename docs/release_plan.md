# Release Plan (Mock)

## Environments
- Local: Docker Compose
- Demo: single host with Docker

## Release Steps
1. Build images
2. Start core services (db, rabbitmq, mailhog)
3. Run migrations
4. Start web + analytics + worker + rs
5. Run seed data
6. Verify health endpoints (analytics + rs)

## Rollback Strategy
- Re-run previous image tag
- Restore DB from snapshot (mocked)
