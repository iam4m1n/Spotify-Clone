from data.data_generator import make_realistic_synthetic_spotify_data
from data.split import train_test_split_per_user
from models.hybrid import HybridRecommender
from evaluation.metrics import precision_recall_at_k

# 1) data
users, tracks, interactions = make_realistic_synthetic_spotify_data()

train_int, test_int = train_test_split_per_user(interactions)

# 2) model
model = HybridRecommender(alpha=0.6, beta=0.25, gamma=0.15)
model.fit(tracks, train_int)

# 3) demo recommendation
uid = 3
print(model.recommend(uid, interactions=train_int, k=10))

# 4) evaluation
def rec_fn(user_id, k):
    return model.recommend(user_id, interactions=train_int, k=k)

p, r = precision_recall_at_k(rec_fn, test_int, k=10)
print("Precision@10:", p, "Recall@10:", r)
