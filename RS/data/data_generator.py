import numpy as np
import pandas as pd

def make_realistic_synthetic_spotify_data(
    n_users=50,
    n_tracks=800,
    n_artists=120,
    genres=("pop", "rock", "hiphop", "edm", "jazz", "classical"),
    seed=42,
):
    rng = np.random.default_rng(seed)

    # Tracks
    track_ids = np.arange(n_tracks)
    artists = rng.integers(0, n_artists, size=n_tracks)
    genre = rng.choice(genres, size=n_tracks, replace=True)

    features = pd.DataFrame({
        "danceability": rng.beta(2, 2, size=n_tracks),
        "energy":       rng.beta(2, 2, size=n_tracks),
        "valence":      rng.beta(2, 2, size=n_tracks),
        "acousticness": rng.beta(2, 5, size=n_tracks),
        "tempo":        rng.normal(120, 25, size=n_tracks).clip(60, 200),
    })

    tracks = pd.DataFrame({
        "track_id": track_ids,
        "artist_id": artists,
        "genre": genre,
        "track_name": [f"track_{i}" for i in track_ids],
    }).join(features)

    # Users + top genres
    user_ids = np.arange(n_users)
    user_top_genres = []
    for _ in user_ids:
        g = rng.choice(genres, size=rng.integers(1, 4), replace=False)
        user_top_genres.append(list(g))
    users = pd.DataFrame({"user_id": user_ids, "top_genres": user_top_genres})

    # Interactions: realistic probabilities
    rows = []
    for u in user_ids:
        fav = set(users.loc[users.user_id == u, "top_genres"].iloc[0])

        # هر کاربر تعامل بیشتر، تا CF هم شانس داشته باشه
        m = rng.integers(80, 160)

        for _ in range(m):
            # انتخاب آهنگ: بیشتر از ژانر محبوب
            if rng.random() < 0.75:
                cand = tracks[tracks["genre"].isin(fav)]
            else:
                cand = tracks
            t_row = cand.sample(1, random_state=int(rng.integers(1e9))).iloc[0]
            t = int(t_row["track_id"])

            in_fav = t_row["genre"] in fav

            # احتمال‌ها
            if in_fav:
                # خیلی محتمل play، نسبتاً محتمل like، کم skip
                p_like = 0.22
                p_play = 0.70
                p_skip = 0.08
            else:
                # کمتر play/like، بیشتر skip
                p_like = 0.05
                p_play = 0.55
                p_skip = 0.40

            r = rng.random()
            if r < p_like:
                event = "like"
            elif r < p_like + p_play:
                event = "play"
            else:
                event = "skip"

            rows.append((u, t, event))

    interactions = pd.DataFrame(rows, columns=["user_id", "track_id", "event"])
    return users, tracks, interactions
