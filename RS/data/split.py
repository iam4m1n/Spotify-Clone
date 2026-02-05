import numpy as np
import pandas as pd

def train_test_split_per_user(
    interactions: pd.DataFrame,
    test_ratio=0.2,
    seed=42
):
    rng = np.random.default_rng(seed)

    train_rows = []
    test_rows = []

    for _, g in interactions.groupby("user_id"):
        g = g.sample(frac=1.0, random_state=int(rng.integers(1e9)))  # shuffle
        if len(g) <= 1:
            train_rows.append(g)
            continue

        n_test = max(1, int(len(g) * test_ratio))
        n_test = min(n_test, len(g) - 1)  # keep at least 1 train when possible

        test_rows.append(g.iloc[:n_test])
        train_rows.append(g.iloc[n_test:])

    if train_rows:
        train = pd.concat(train_rows).reset_index(drop=True)
    else:
        train = interactions.iloc[0:0].copy()
    if test_rows:
        test = pd.concat(test_rows).reset_index(drop=True)
    else:
        test = interactions.iloc[0:0].copy()
    return train, test
