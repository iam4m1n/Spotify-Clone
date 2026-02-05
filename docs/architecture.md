# Architecture

## Services
- web: Core Django API + React SPA
- analytics: Django service for play events + top charts
- analytics_worker: Celery worker consuming RabbitMQ
- rs: Recommendation service (cold-start + hybrid)
- rabbitmq: message broker
- db: Postgres with primary + read replicas
- mailhog: SMTP inbox for password reset

## Data Stores
- spotify (primary): main app data
- spotify_read_1 / spotify_read_2: read replicas (logical in dev)
- analytics: analytics play events

## Key Flows
- Search and browse: web -> primary/replica DB
- Play event: web -> RabbitMQ -> analytics_worker -> analytics DB
- Top charts: web -> analytics service (HTTP) -> analytics DB
- Recommendations: web -> rs service (HTTP) -> Postgres (songs + interactions)
- Password reset: web -> SMTP (Mailhog)

## Scaling Strategy (Mock)
- Web: scale horizontally behind a load balancer
- Analytics workers: scale by increasing consumer replicas
- RS service: scale horizontally with periodic model refresh
- DB: primary + read replicas for read-heavy queries

## Tradeoffs
- Eventual consistency between web and analytics.
- Read replicas may lag behind primary in real deployments.
