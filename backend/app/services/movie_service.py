import json

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.movie import Movie

TMDB_BASE = "https://api.themoviedb.org/3"


async def _tmdb_get(endpoint: str, params: dict | None = None) -> dict | None:
    query_params = dict(params or {})
    query_params["api_key"] = settings.TMDB_API_KEY
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"{TMDB_BASE}{endpoint}", params=query_params)
        if resp.status_code != 200:
            return None
        return resp.json()


def _tmdb_to_movie(data: dict) -> dict:
    genres = [g["name"] for g in data.get("genres", [])]
    return {
        "tmdb_id": data["id"],
        "title": data.get("title", data.get("original_title", "Unknown")),
        "genres": json.dumps(genres),
        "overview": data.get("overview", ""),
        "poster_url": f"https://image.tmdb.org/t/p/w500{data['poster_path']}" if data.get("poster_path") else None,
        "release_date": data.get("release_date"),
        "vote_average": data.get("vote_average"),
        "is_seed": False,
    }


async def get_or_create_movie_from_tmdb(db: AsyncSession, tmdb_movie: dict) -> Movie:
    tmdb_id = tmdb_movie["id"]
    result = await db.execute(select(Movie).where(Movie.tmdb_id == tmdb_id))
    existing = result.scalar_one_or_none()
    if existing:
        return existing

    data = _tmdb_to_movie(tmdb_movie)
    movie = Movie(**data)
    db.add(movie)
    await db.commit()
    await db.refresh(movie)
    return movie


async def enrich_movie(db: AsyncSession, movie: Movie) -> Movie:
    if not movie.tmdb_id:
        return movie
    if movie.poster_url and movie.overview:
        return movie

    data = await _tmdb_get(f"/movie/{movie.tmdb_id}")
    if not data:
        return movie

    genres = [g["name"] for g in data.get("genres", [])]
    movie.title = data.get("title", data.get("original_title", movie.title))
    movie.genres = json.dumps(genres) if genres else movie.genres
    movie.overview = data.get("overview", movie.overview or "")
    movie.poster_url = f"https://image.tmdb.org/t/p/w500{data['poster_path']}" if data.get("poster_path") else movie.poster_url
    movie.release_date = data.get("release_date", movie.release_date)
    movie.vote_average = data.get("vote_average", movie.vote_average)
    await db.commit()
    await db.refresh(movie)
    return movie


async def fetch_trending_movies(db: AsyncSession, page: int = 1) -> tuple[list[Movie], int]:
    data = await _tmdb_get("/trending/movie/week", {"page": page})
    if not data:
        return [], 0

    total = data.get("total_results", 0)
    movies = []
    for item in data.get("results", []):
        movie = await get_or_create_movie_from_tmdb(db, item)
        movies.append(movie)
    return movies, total


async def fetch_movie_detail(db: AsyncSession, tmdb_id: int) -> Movie | None:
    result = await db.execute(select(Movie).where(Movie.tmdb_id == tmdb_id))
    movie = result.scalar_one_or_none()
    if movie and movie.overview:
        return movie

    data = await _tmdb_get(f"/movie/{tmdb_id}")
    if not data:
        return movie

    movie_obj = await get_or_create_movie_from_tmdb(db, data)
    return movie_obj


async def search_movies(db: AsyncSession, query: str, page: int = 1) -> tuple[list[Movie], int]:
    data = await _tmdb_get("/search/movie", {"query": query, "page": page})
    if not data:
        return [], 0

    total = data.get("total_results", 0)
    movies = []
    for item in data.get("results", []):
        movie = await get_or_create_movie_from_tmdb(db, item)
        movies.append(movie)
    return movies, total
