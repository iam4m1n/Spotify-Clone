# Requirements

## Functional Requirements
- User registration and login (email/password).
- Live search by song title, artist, or album (partial matches).
- Play songs (audio URL from uploaded files).
- Like songs and manage personal library.
- Create and manage playlists.
- Recommendations based on likes and top charts.
- Track plays and show recently played.
- Password reset via email.

## System Design Requirements
- Microservices: core API + analytics service.
- RabbitMQ for async play event ingestion.
- Separate analytics database.
- Read replicas for query scaling.

## Non-Functional Requirements
- Reasonable response time for search (< 500ms for small dataset).
- Resilient to analytics downtime (core app continues).
- Clear documentation of architecture and tradeoffs.
- Easy local setup with Docker Compose.

