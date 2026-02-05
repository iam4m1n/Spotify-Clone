import numpy as np
import pandas as pd

from sklearn.preprocessing import StandardScaler
from sklearn.metrics.pairwise import cosine_similarity


class ContentBasedRecommender:
    """
    Idea:
    - Each track has a feature vector (sound features + genre of a song)
    - User profile = rating of songs liked/listened to (weighted)
    - Suggestion = cosine similarity between user profile and songs
    """

    def __init__(self, feature_cols=None):
        self.feature_cols = feature_cols  # numeric features
        self.scaler = StandardScaler()
        self.tracks_ = None
        self.track_features_ = None  # (n_tracks, d)
        self.user_profiles_ = {}     # user_id -> vector
        self.track_id_to_idx_ = {}

        # implicit feedback weight
        self.event_weight = {"like": 3.0, "play": 1.0, "skip": -2.0}

    def _build_track_matrix(self, tracks: pd.DataFrame):
        df = tracks.copy()

        if self.feature_cols is None:
            self.feature_cols = ["danceability", "energy", "valence", "acousticness", "tempo"]

        # one-hot genre
        genre_oh = pd.get_dummies(df["genre"], prefix="genre")
        X_num = df[self.feature_cols].astype(float)

        # scale numeric
        X_num_scaled = self.scaler.fit_transform(X_num)

        # concat numeric + genre
        X = np.hstack([X_num_scaled, genre_oh.values])

        self.tracks_ = df.reset_index(drop=True)
        self.track_features_ = X
        self.track_id_to_idx_ = {tid: i for i, tid in enumerate(self.tracks_["track_id"].values)}

    def fit(self, tracks: pd.DataFrame, interactions: pd.DataFrame):
        self._build_track_matrix(tracks)

        # make profile for any user
        grouped = interactions.groupby("user_id")
        for user_id, g in grouped:
            idxs = []
            weights = []
            for _, row in g.iterrows():
                tid = int(row["track_id"])
                if tid not in self.track_id_to_idx_:
                    continue
                idxs.append(self.track_id_to_idx_[tid])
                weights.append(self.event_weight.get(row["event"], 0.0))

            if len(idxs) == 0:
                continue

            V = self.track_features_[idxs]  # (m, d)
            w = np.array(weights).reshape(-1, 1)

            # if weights are going to zero/bad, fallback to simple average
            if np.allclose(w, 0) or np.sum(np.abs(w)) == 0:
                profile = V.mean(axis=0)
            else:
                profile = (V * w).sum(axis=0) / (np.abs(w).sum() + 1e-9)

            # normalization for cosine
            norm = np.linalg.norm(profile) + 1e-9
            self.user_profiles_[int(user_id)] = profile / norm

        return self

    # ✅ فقط همین تغییر: خروجی لیست track_id
    def recommend(self, user_id: int, interactions: pd.DataFrame, k=10, filter_seen=True):
        if user_id not in self.user_profiles_:
            raise ValueError(f"user_id={user_id} profile not found. (No interactions?)")

        user_vec = self.user_profiles_[user_id].reshape(1, -1)
        sims = cosine_similarity(user_vec, self.track_features_).ravel()

        seen = set()
        if filter_seen:
            seen = set(
                interactions.loc[interactions.user_id == user_id, "track_id"]
                .astype(int)
                .tolist()
            )

        order = np.argsort(-sims)
        recs = []
        for idx in order:
            tid = int(self.tracks_.iloc[idx]["track_id"])
            if filter_seen and tid in seen:
                continue
            recs.append(tid)
            if len(recs) >= k:
                break

        return recs

    def similar_tracks(self, track_id: int, k=10):
        if track_id not in self.track_id_to_idx_:
            raise ValueError("Unknown track_id")

        idx = self.track_id_to_idx_[track_id]
        vec = self.track_features_[idx].reshape(1, -1)
        sims = cosine_similarity(vec, self.track_features_).ravel()

        order = np.argsort(-sims)
        recs = []
        for j in order:
            if j == idx:
                continue
            tid = int(self.tracks_.iloc[j]["track_id"])
            recs.append((tid, float(sims[j])))
            if len(recs) >= k:
                break

        out = pd.DataFrame(recs, columns=["track_id", "score"]).merge(
            self.tracks_[["track_id", "track_name", "artist_id", "genre"]],
            on="track_id",
            how="left"
        )
        return out
