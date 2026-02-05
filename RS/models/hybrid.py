from models.content_based import ContentBasedRecommender
from models.mf import MFImplicitRecommender
from models.popularity import PopularityRecommender

from sklearn.metrics.pairwise import cosine_similarity

import numpy as np
import pandas as pd


class HybridRecommender:
    def __init__(self, alpha=0.6, beta=0.25, gamma=0.15):
        self.alpha = alpha  # content
        self.beta  = beta   # cf
        self.gamma = gamma  # popularity

        self.cb = ContentBasedRecommender()
        self.mf = MFImplicitRecommender(n_factors=50)
        self.pop = PopularityRecommender()

        self.tracks_ = None
        self.all_track_ids_ = None
        self.pop_score_ = None  # dict track_id -> normalized score

    def fit(self, tracks: pd.DataFrame, interactions: pd.DataFrame):
        self.tracks_ = tracks.copy()
        self.all_track_ids_ = self.tracks_["track_id"].astype(int).tolist()

        # fit sub-models
        self.cb.fit(tracks, interactions)
        self.mf.fit(interactions)
        self.pop.fit(interactions)

        # precompute popularity normalized score
        pop_counts = interactions[interactions["event"].isin(["play","like"])] \
            .groupby("track_id").size()
        # normalize to 0..1
        if len(pop_counts) > 0:
            mx = pop_counts.max()
            self.pop_score_ = {int(t): float(c/mx) for t, c in pop_counts.items()}
        else:
            self.pop_score_ = {int(t): 0.0 for t in self.all_track_ids_}

        return self

    def recommend(self, user_id: int, interactions: pd.DataFrame = None, k=10, filter_seen=True):
        if k <= 0:
            return []
        if not self.all_track_ids_:
            return []
        seen = set()
        if filter_seen:
            if interactions is not None:
                seen = set(interactions.loc[interactions.user_id==user_id, "track_id"].astype(int).tolist())
            else:
                seen = self.cb.seen_by_user_.get(user_id, set())

        # Content scores for all tracks
        if self.cb.track_features_ is None or self.cb.tracks_ is None:
            return self.pop.recommend(user_id, interactions, k=k, filter_seen=filter_seen)
        user_vec = self.cb.user_profiles_.get(user_id, None)
        if user_vec is None:
            # cold-start: popularity fallback
            return self.pop.recommend(user_id, interactions, k=k, filter_seen=filter_seen)

        cb_scores = cosine_similarity(user_vec.reshape(1,-1), self.cb.track_features_).ravel()
        cb_dict = {int(tid): float(cb_scores[i]) for i, tid in enumerate(self.cb.tracks_["track_id"].values)}

        # CF scores (if user exists in mf)
        cf_dict = {}
        if user_id in self.mf.user_id_map_:
            u = self.mf.user_id_map_[user_id]
            cf_scores = (self.mf.user_factors_[u] @ self.mf.item_factors_.T).ravel()
            for j, s in enumerate(cf_scores):
                tid = int(self.mf.inv_item_id_map_[j])
                cf_dict[tid] = float(s)
        # normalize cf to 0..1 (optional but helps mixing)
        if cf_dict:
            vals = np.array(list(cf_dict.values()))
            mn, mx = float(vals.min()), float(vals.max())
            if mx > mn:
                for t in cf_dict:
                    cf_dict[t] = (cf_dict[t] - mn) / (mx - mn)
            else:
                for t in cf_dict:
                    cf_dict[t] = 0.0

        # final score for each track
        candidates = []
        for tid in self.all_track_ids_:
            tid = int(tid)
            if filter_seen and tid in seen:
                continue
            s_cb = cb_dict.get(tid, 0.0)
            s_cf = cf_dict.get(tid, 0.0)
            s_pop = self.pop_score_.get(tid, 0.0)

            score = self.alpha*s_cb + self.beta*s_cf + self.gamma*s_pop
            candidates.append((tid, score))

        candidates.sort(key=lambda x: x[1], reverse=True)
        return [t for t, _ in candidates[:k]]
