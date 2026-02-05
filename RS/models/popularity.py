import pandas as pd


class PopularityRecommender:
    def __init__(self, relevant_events=("play","like")):
        self.relevant_events = set(relevant_events)
        self.ranking_ = None
        self.seen_by_user_ = {}

    def fit(self, interactions: pd.DataFrame):
        pop = interactions[interactions["event"].isin(self.relevant_events)] \
            .groupby("track_id").size().sort_values(ascending=False)
        self.ranking_ = pop.index.astype(int).tolist()
        self.seen_by_user_ = (
            interactions.groupby("user_id")["track_id"]
            .apply(lambda s: set(map(int, s.tolist())))
            .to_dict()
        )
        return self

    def recommend(self, user_id: int, interactions: pd.DataFrame = None, k=10, filter_seen=True):
        if self.ranking_ is None or k <= 0:
            return []
        seen = set()
        if filter_seen:
            if interactions is not None:
                seen = set(interactions.loc[interactions.user_id==user_id, "track_id"].astype(int).tolist())
            else:
                seen = self.seen_by_user_.get(user_id, set())
        out = []
        for tid in self.ranking_:
            if filter_seen and tid in seen:
                continue
            out.append(tid)
            if len(out) >= k:
                break
        return out
