# Project Overview

## Product Name
Mini Spotify (System Design Course Project)

## Summary
A microservice-based music streaming clone with core features: auth, search, library, likes, playlists, recommendations, and analytics. The system includes read replicas, async play-event processing via RabbitMQ, a standalone recommendation system (cold-start + hybrid), and SMTP-based password reset. The frontend is a lightweight React SPA (CDN + Babel).

## Goals
- Demonstrate system design concepts: microservices, read replicas, async messaging.
- Provide a usable product with core Spotify-like features.
- Support expandability: analytics service, future caching, and gateway.

## Non-Goals
- Full commercial-grade streaming infra.
- DRM, licensing, payments, or complex personalization.

## Stakeholders
- Student team (engineering + PM)
- Course instructor
- Demo users

## Success Criteria
- All core features work end-to-end.
- Analytics service receives play events via RabbitMQ.
- Read replicas used for non-auth reads.
- Password reset flow works with SMTP sink.
- RS service returns recommendations for new and returning users.
