import numpy as np
import pandas as pd
from sklearn.decomposition import TruncatedSVD
from sklearn.preprocessing import normalize
from scipy.sparse import csr_matrix


class MFImplicitRecommender:
    def __init__(self, n_factors=40, random_state=42):
        self.n_factors = n_factors
        self.random_state = random_state

        self.user_id_map_ = {}
        self.item_id_map_ = {}
        self.inv_user_id_map_ = {}
        self.inv_item_id_map_ = {}

        self.user_factors_ = None
        self.item_factors_ = None

        self.seen_by_user_ = None  # user_index -> set(item_index)

        self.event_weight = {"like": 3.0, "play": 1.0, "skip": 0.0}

    def fit(self, interactions: pd.DataFrame):
        df = interactions.copy()
        df["w"] = df["event"].map(self.event_weight).fillna(0.0)

        # نگه داشتن فقط تعاملات مثبت/مفید
        df = df[df["w"] > 0].copy()
        if df.empty:
            self.user_id_map_ = {}
            self.item_id_map_ = {}
            self.inv_user_id_map_ = {}
            self.inv_item_id_map_ = {}
            self.user_factors_ = np.zeros((0, 0))
            self.item_factors_ = np.zeros((0, 0))
            self.seen_by_user_ = []
            return self

        user_ids = df["user_id"].unique()
        item_ids = df["track_id"].unique()

        self.user_id_map_ = {uid: i for i, uid in enumerate(sorted(user_ids))}
        self.item_id_map_ = {tid: j for j, tid in enumerate(sorted(item_ids))}
        self.inv_user_id_map_ = {i: uid for uid, i in self.user_id_map_.items()}
        self.inv_item_id_map_ = {j: tid for tid, j in self.item_id_map_.items()}

        # sparse matrix
        rows = df["user_id"].map(self.user_id_map_).astype(int).values
        cols = df["track_id"].map(self.item_id_map_).astype(int).values
        vals = df["w"].astype(float).values

        n_users = len(self.user_id_map_)
        n_items = len(self.item_id_map_)
        X = csr_matrix((vals, (rows, cols)), shape=(n_users, n_items))

        # ذخیره seen ها برای فیلتر (با تمام تعاملات)
        seen_by_user = [set() for _ in range(n_users)]
        seen_df = interactions[
            interactions["user_id"].isin(self.user_id_map_.keys())
            & interactions["track_id"].isin(self.item_id_map_.keys())
        ]
        seen_rows = seen_df["user_id"].map(self.user_id_map_).astype(int).values
        seen_cols = seen_df["track_id"].map(self.item_id_map_).astype(int).values
        for r, c in zip(seen_rows, seen_cols):
            seen_by_user[r].add(c)
        self.seen_by_user_ = seen_by_user

        # Matrix factorization via SVD
        if n_users == 0 or n_items == 0:
            self.user_factors_ = np.zeros((n_users, 0))
            self.item_factors_ = np.zeros((n_items, 0))
            return self

        min_dim = min(n_users, n_items)
        if min_dim <= 1:
            item_scores = np.asarray(X.sum(axis=0)).ravel()
            if np.all(item_scores == 0):
                self.item_factors_ = np.zeros((n_items, 1))
            else:
                self.item_factors_ = normalize(item_scores.reshape(-1, 1))
            self.user_factors_ = np.ones((n_users, 1))
            return self

        n_components = min(self.n_factors, min_dim - 1)
        svd = TruncatedSVD(n_components=n_components, random_state=self.random_state)
        U = svd.fit_transform(X)              # (n_users, f)
        V = svd.components_.T                 # (n_items, f)

        # نرمال‌سازی برای اسکوردادن پایدارتر
        self.user_factors_ = normalize(U)
        self.item_factors_ = normalize(V)

        return self

    def recommend(self, user_id: int, k=10, filter_seen=True):
        if k <= 0:
            return []
        if user_id not in self.user_id_map_:
            # کاربر جدید: فعلاً fallback -> None
            return []
        if self.user_factors_ is None or self.item_factors_ is None:
            return []
        if self.user_factors_.size == 0 or self.item_factors_.size == 0:
            return []

        u = self.user_id_map_[user_id]
        scores = self.user_factors_[u] @ self.item_factors_.T  # (n_items,)

        order = np.argsort(-scores)
        recs = []
        for j in order:
            if filter_seen and j in self.seen_by_user_[u]:
                continue
            recs.append(self.inv_item_id_map_[j])
            if len(recs) >= k:
                break
        return recs
