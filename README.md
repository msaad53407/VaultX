# 🎬 VaultX

**VaultX** is a premium, full-stack movie recommendation engine built with **FastAPI** and **React**. It uses **Collaborative Filtering** to suggest movies based on user ratings, enriched with metadata from **TMDB** and seed data from **MovieLens**.

![Movie Recommender Hero](./frontend/public/images/hero.png)

> [!TIP]
> To get the best recommendations, rate at least 5 movies! The system uses your ratings to find users with similar tastes and suggest hidden gems you'll love.

## ✨ Features

- **🧠 Smart Recommendations**: Custom Collaborative Filtering engine (User-based) that learns from your likes and ratings.
- **🔍 Seamless Search**: Find any movie using high-performance search powered by TMDB metadata.
- **🔥 Trending & Popular**: Stay updated with what's hot right now.
- **📋 Personalized Watchlist**: Save movies to watch later and manage your collection.
- **🔐 Secure Auth**: Robust JWT-based authentication system.
- **✨ Premium UI**: Modern, glassmorphic design with smooth Framer Motion animations.

## 🛠️ Tech Stack

### Backend

- **FastAPI**: High-performance Python web framework.
- **SQLAlchemy + PostgreSQL**: Async database management.
- **Pandas/Scikit-Learn**: Powering the recommendation logic.
- **TMDB API**: Rich movie metadata and images.
- **Alembic**: Database migrations.

### Frontend

- **React 19**: Modern frontend library.
- **Vite**: Ultra-fast build tool.
- **Framer Motion**: Fluid, interactive animations.
- **Lucide React**: Beautiful iconography.
- **Axios**: Efficient API communication.

---

## 🚀 Getting Started

### Prerequisites

- Python 3.11+
- Node.js 18+
- PostgreSQL
- TMDB API Key ([Get one here](https://www.themoviedb.org/documentation/api))

### Backend Setup

1. Navigate to `backend` directory.
2. Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Configure `.env`:
   ```env
   DATABASE_URL=postgresql+asyncpg://user:pass@localhost/movies
   TMDB_API_KEY=your_key_here
   SECRET_KEY=your_jwt_secret
   ```
5. Run migrations and seed data:
   ```bash
   alembic upgrade head
   python -m app.seed.seed_movies
   ```
6. Start the server:
   ```bash
   uvicorn app.main:app --reload
   ```

### Frontend Setup

1. Navigate to `frontend` directory.
2. Install dependencies:
   ```bash
   npm install  # or pnpm install
   ```
3. Start the development server:
   ```bash
   npm run dev
   ```

---

## 📐 Architecture

```mermaid
graph TD
    User((User)) --> Frontend[React SPA]
    Frontend --> API[FastAPI Gateway]
    API --> Auth[JWT Service]
    API --> RecEngine[CF Recommender]
    API --> DB[(PostgreSQL)]
    RecEngine --> Matrix[User-Item Matrix]
    API --> TMDB[TMDB External API]
```

## 🧠 Recommendation Engine

The core of this project is a **User-Based Collaborative Filtering** system.

1. **Data Collection**: As users rate movies (1-5), the system builds a sparse user-item matrix.
2. **Similarity Computation**: Uses **Cosine Similarity** to find users with the most similar rating patterns.
3. **Prediction**: Predicts ratings for movies the user hasn't seen based on weighted averages from similar users.
4. **Enrichment**: The resulting IDs are enriched with TMDB metadata for a visual browsing experience.

---

Built with ❤️ by the **VaultX Team**.
