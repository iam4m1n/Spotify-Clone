# ERD (Entity Relationship Diagram)

```mermaid
erDiagram
  User {
    int id
    string email
    string password_hash
  }

  Artist {
    int id
    string name
  }

  Album {
    int id
    string title
    int year
  }

  Genre {
    int id
    string name
  }

  Song {
    int id
    string title
    int duration_seconds
    string audio_file
  }

  LibraryEntry {
    int id
    int user_id
    int song_id
    datetime added_at
  }

  Like {
    int id
    int user_id
    int song_id
    datetime created_at
  }

  Playlist {
    int id
    int user_id
    string name
    datetime created_at
  }

  PlaylistItem {
    int id
    int playlist_id
    int song_id
    datetime added_at
  }

  PlayEvent {
    int id
    int user_id
    int song_id
    datetime played_at
  }

  User ||--o{ LibraryEntry : has
  User ||--o{ Like : likes
  User ||--o{ Playlist : owns
  Playlist ||--o{ PlaylistItem : contains
  Artist ||--o{ Album : creates
  Artist ||--o{ Song : performs
  Album ||--o{ Song : contains
  Song ||--o{ LibraryEntry : saved
  Song ||--o{ Like : liked
  Song ||--o{ PlaylistItem : added
  Song ||--o{ PlayEvent : played
  Genre ||--o{ Song : tagged
```

