# AGENTS.md

## Project

FastAPI movie recommender using collaborative filtering (pandas/numpy/scikit-learn) backed by async PostgreSQL (SQLAlchemy 2.0 + asyncpg).

## Package Manager

Uses **uv**. Install deps: `uv sync`.

## Key Commands

| Task | Command |
|------|---------|
| Dev server | `uv run start` (runs `uvicorn app.main:app --reload`) |
| DB migration (generate) | `uv run alembic revision --autogenerate -m "msg"` |
| DB migration (apply) | `uv run alembic upgrade head` |
| Seed data (MovieLens 25M) | `uv run python -m app.seed.seed` |
| Reset seed data | `uv run python -c "import asyncio; from app.seed.seed import reset_seed; asyncio.run(reset_seed())"` |

## Env Setup

Copy `.env.example` to `.env`. Required vars:
- `DATABASE_URL` — must use `postgresql+asyncpg://` prefix (plain `postgresql://` is auto-converted by `app.config.Settings.async_database_url`)
- `SECRET_KEY` — JWT signing key
- `TMDB_API_KEY` — for fetching movie metadata

## Architecture

```
app/
  api/          — FastAPI route modules (auth, movies, interactions, recommendations)
  services/     — Business logic layer, called by routes
  models/       — SQLAlchemy models (User, Movie, Interaction)
  schemas/      — Pydantic request/response schemas
  db/           — DB engine, async session, Base
  cf/           — Collaborative filtering (matrix, similarity, recommender)
  core/         — Security (JWT, password hashing), FastAPI dependencies
  config.py     — pydantic-settings, loads .env
  main.py       — FastAPI app entrypoint
  seed/         — MovieLens 25M dataset loader (expects movies.csv, links.csv, ratings.csv)
alembic/        — DB migrations (async-aware env.py)
```

Flow: `api/` → `services/` → `db/` + `models/`. CF logic in `app/cf/` is called by `recommendation_service.py`.

## Important Conventions

- **Async everywhere**: DB uses async sessions. Do not use synchronous SQLAlchemy patterns.
- **Alembic env.py** imports `app.models` directly — new models must be exported from `app/models/__init__.py` to be picked up by autogenerate.
- **Seed data** is idempotent — re-running skips already-inserted rows (tracked by `is_seed=True` flag on User/Movie).
- **CSV seed files** (`app/seed/*.csv`) are gitignored. Must be placed manually (MovieLens 25M dataset).
- No test suite, linter, or formatter configured yet.
