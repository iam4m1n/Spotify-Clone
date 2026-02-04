# Workflows

## User Registration
1. User submits email + password.
2. Web service creates user.
3. Session cookie returned.

## Login
1. User submits credentials.
2. Web validates and sets session cookie.

## Live Search
1. User types query.
2. UI debounces input (300ms).
3. Web service returns ranked results.

## Play Song (Async Analytics)
1. User presses play.
2. Web logs play event locally.
3. Web publishes play event to RabbitMQ.
4. Analytics worker consumes and persists to analytics DB.

## Password Reset
1. User requests reset at `/forgot`.
2. Web generates token and emails reset link (Mailhog).
3. User clicks link and submits new password.
4. Web updates credentials.

## Create Playlist
1. User creates playlist.
2. User adds songs to playlist.

