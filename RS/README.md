# Spotify-like Recommender System (Hybrid)

This project implements a **Spotify-style recommender system** using a **Hybrid approach** that combines:

- **Content-Based Filtering** (audio features + genre similarity)
- **Collaborative Filtering** (implicit Matrix Factorization)
- **Popularity-based recommendation** (global trends)

The goal is to recommend **tracks to users** based on their listening behavior (`play`, `like`, `skip`) in a way that is realistic, explainable, and API-ready.

---

## Project Structure

```
spotify_rs/
│
├── data/
│   ├── data_generator.py      # Synthetic (realistic) Spotify-like data
│   └── split.py               # Train / test split per user
│
├── models/
│   ├── content_based.py       # Content-based recommender
│   ├── mf.py                  # Collaborative Filtering (implicit MF)
│   ├── popularity.py          # Popularity baseline
│   └── hybrid.py              # Hybrid recommender (main model)
│
├── evaluation/
│   └── metrics.py             # Precision@K, Recall@K
│
├── main.py                    # Entry point / demo
└── README.md
```

---

## Data

Since no real Spotify data is available, we generate **synthetic but realistic data**:

### Tracks
- `track_id`
- `artist_id`
- `genre`
- Audio features:
  - `danceability`
  - `energy`
  - `valence`
  - `acousticness`
  - `tempo`

### Users
- `user_id`
- Preferred genres (1–3 per user)

### Interactions (implicit feedback)
- `play`
- `like`
- `skip`

User behavior is biased toward their preferred genres to simulate real listening patterns.

---

## Models

### 1. Content-Based Recommender
- Builds a vector representation for each track using audio features + one-hot genre
- Builds a **user profile** as a weighted average of listened tracks
- Uses **cosine similarity** for recommendation

### 2. Collaborative Filtering (MF)
- Builds a User–Item interaction matrix
- Uses **implicit feedback**
- Applies **Matrix Factorization (SVD)**
- Learns latent factors for users and tracks

### 3. Popularity Recommender
- Ranks tracks globally by number of `play` + `like`
- Used as a fallback and as part of the hybrid model

---

## Hybrid Recommender (Main Model)

The final recommendation score is a weighted combination:

```
score = α · ContentScore + β · CFScore + γ · PopularityScore
```

Where:
- `α` controls personalization via content similarity
- `β` controls collaborative discovery
- `γ` controls global popularity

This approach:
- Handles **cold-start users**
- Improves **discoverability**
- Is closer to real-world systems like Spotify

---

## Evaluation

We evaluate using **implicit-feedback metrics**:

- **Precision@K**
- **Recall@K**

Procedure:
1. Split interactions per user (80% train / 20% test)
2. Train models on train set
3. Recommend top-K tracks
4. Measure overlap with relevant test interactions (`play`, `like`)

---

## How to Run

```bash
python main.py
```

This will:
1. Generate synthetic data
2. Train the Hybrid Recommender
3. Output sample recommendations
4. Print Precision@10 and Recall@10

---

## RS Microservice (API)

This repository is also wired as a standalone **RS microservice** in the main project.

### Endpoints
- `GET /health`
- `GET /api/recommendations?user_id=1&limit=20&mode=auto`

### Modes
- `mode=auto` (default): cold-start if interactions < `RS_MIN_INTERACTIONS`, else hybrid
- `mode=cold`: popularity-only (top songs)
- `mode=hybrid`: hybrid recommender

### Environment
- `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`
- `RS_MIN_INTERACTIONS` (default: 5)
- `RS_REFRESH_SECONDS` (default: 60)

Note: For the live service, track features are synthesized deterministically from track IDs (demo-friendly placeholder).

---

## Why Hybrid?

- Content-based alone → limited discovery
- Collaborative filtering alone → cold-start problem
- Popularity alone → no personalization

**Hybrid combines the strengths of all three.**

---

## Notes

- The system is designed to be **API-ready**
- All recommenders expose a simple `fit()` / `recommend()` interface
- The synthetic data generator can be replaced with real Spotify data later

---

## Authors
Project implemented as an academic / learning project inspired by Spotify recommendation systems.
