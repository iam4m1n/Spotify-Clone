from typing import Iterable, List

import numpy as np
import pandas as pd


def _unique_top_k(recs, k: int) -> List[int]:
    if k <= 0:
        return []
    if recs is None:
        return []
    if isinstance(recs, pd.DataFrame):
        if "track_id" not in recs.columns:
            return []
        rec_iter: Iterable = recs["track_id"].tolist()
    else:
        rec_iter = recs

    out: List[int] = []
    seen = set()
    for rid in rec_iter:
        try:
            rid = int(rid)
        except (TypeError, ValueError):
            continue
        if rid in seen:
            continue
        seen.add(rid)
        out.append(rid)
        if len(out) >= k:
            break
    return out


def precision_recall_at_k(
    recommender_fn,  # function(user_id, k) -> list/array of track_ids
    test_interactions: pd.DataFrame,
    k=10,
    relevant_events=("play", "like"),
):
    if k <= 0 or test_interactions.empty:
        return 0.0, 0.0

    test_relevant = (
        test_interactions[test_interactions["event"].isin(relevant_events)]
        .groupby("user_id")["track_id"]
        .apply(set)
        .to_dict()
    )

    precisions, recalls = [], []

    for user_id, relevant in test_relevant.items():
        if len(relevant) == 0:
            continue

        recs = _unique_top_k(recommender_fn(int(user_id), k), k)
        if not recs:
            precisions.append(0.0)
            recalls.append(0.0)
            continue
        recommended = set(recs)

        hit = len(recommended & relevant)
        precisions.append(hit / len(recs))
        recalls.append(hit / len(relevant))

    return (float(np.mean(precisions)) if precisions else 0.0,
            float(np.mean(recalls)) if recalls else 0.0)
