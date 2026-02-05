# Test Plan (Mock)

## Scope
- API endpoints for auth, search, library, likes, playlists
- Analytics pipeline (RabbitMQ -> worker -> analytics DB)
- RS service (cold-start + hybrid recommendations)
- Password reset flow (Mailhog)

## Test Types
- Unit tests: models, utility functions
- Integration tests: API endpoints + DB
- System tests: full Docker Compose run

## Key Scenarios
- Register/login/logout
- Live search partial query
- Add/remove likes and library
- Create playlist and add songs
- Play events reflected in top charts
- Password reset email and confirmation

## Manual QA Checklist
- Confirm top charts update after plays
- Verify analytics worker consumes tasks
- Confirm auth reads from primary only
