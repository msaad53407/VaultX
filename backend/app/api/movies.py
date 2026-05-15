from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from sqlalchemy import select
from app.core.dependencies import get_db, get_current_user_optional
from app.schemas.movie import MovieListResponse, MovieResponse
from app.services.movie_service import fetch_movie_detail, fetch_trending_movies, search_movies
from app.models.interaction import Interaction
from app.models.user import User

router = APIRouter(prefix="/movies", tags=["movies"])


@router.get(
    "",
    response_model=MovieListResponse,
    summary="Get trending movies (from TMDB)",
    response_description="Paginated list of this week's trending movies from TMDB.",
)
async def get_trending(
    page: int = Query(1, ge=1, description="Page number (1-indexed). TMDB returns 20 movies per page."),
    db: AsyncSession = Depends(get_db),
):
    """
    Fetch movies trending **this week** from TMDB.

    - **Public** — no authentication required
    - Movies are cached in the local database on first fetch
    - `total` comes from TMDB's `total_results` (may be an approximation)
    - If TMDB is unreachable, returns an empty list
    """
    movies, total = await fetch_trending_movies(db, page)
    return MovieListResponse(
        results=[MovieResponse.model_validate(m) for m in movies],
        total=total,
        page=page,
    )


@router.get(
    "/search",
    response_model=MovieListResponse,
    summary="Search movies by title (from TMDB)",
    response_description="Paginated list of movies matching the search query.",
)
async def search(
    q: str = Query(..., min_length=1, description="Search query (movie title, partial matches supported)."),
    page: int = Query(1, ge=1, description="Page number (1-indexed). TMDB returns 20 results per page."),
    db: AsyncSession = Depends(get_db),
):
    """
    Search for movies by title using TMDB's search endpoint.

    - **Public** — no authentication required
    - Results are cached in the local database on first fetch
    - `total` comes from TMDB's `total_results`
    - If TMDB is unreachable, returns an empty list
    """
    movies, total = await search_movies(db, q, page)
    return MovieListResponse(
        results=[MovieResponse.model_validate(m) for m in movies],
        total=total,
        page=page,
    )


@router.get(
    "/{tmdb_id}",
    response_model=MovieResponse,
    summary="Get movie details by TMDB ID",
    responses={
        200: {"description": "Movie found and returned."},
        404: {"description": "Movie not found in TMDB."},
    },
)
async def get_movie(
    tmdb_id: int = Path(..., description="TMDB movie ID (numeric, from `/movies` or `/movies/search`)."),
    db: AsyncSession = Depends(get_db),
    user: User | None = Depends(get_current_user_optional),
):
    """
    Fetch full details for a single movie by its **TMDB ID**.

    - **Public** — no authentication required
    - Fetches from TMDB if not already in the local cache
    - Returns **404** if the TMDB ID doesn't exist
    """
    movie = await fetch_movie_detail(db, tmdb_id)
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found")
        
    response_data = MovieResponse.model_validate(movie).model_dump()
    
    if user:
        interactions_query = await db.execute(
            select(Interaction).where(
                Interaction.user_id == user.id,
                Interaction.movie_id == movie.id
            )
        )
        interactions = interactions_query.scalars().all()
        for interaction in interactions:
            if interaction.interaction_type == "watchlist":
                response_data["is_watchlist"] = True
            elif interaction.interaction_type == "like":
                response_data["is_liked"] = True
            elif interaction.interaction_type == "rating":
                response_data["user_rating"] = interaction.rating_value
                
    return MovieResponse(**response_data)
