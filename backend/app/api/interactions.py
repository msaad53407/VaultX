from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, get_db
from app.models.movie import Movie
from app.models.user import User
from app.schemas.interaction import InteractionResponse, RatingCreate
from app.schemas.movie import MovieListResponse, MovieResponse
from app.services.interaction_service import (
    add_to_watchlist,
    get_watchlist,
    like_movie,
    rate_movie,
    unlike_movie,
    remove_from_watchlist,
)

router = APIRouter(prefix="/interactions", tags=["interactions"])


async def _resolve_movie(db: AsyncSession, movie_id: int) -> Movie:
    result = await db.execute(select(Movie).where(Movie.id == movie_id))
    movie = result.scalar_one_or_none()
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found")
    return movie


@router.post(
    "/like/{movie_id}",
    response_model=InteractionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Like a movie",
    responses={
        201: {"description": "Movie liked successfully (or already liked)."},
        401: {"description": "Authentication required."},
        404: {"description": "Movie not found."},
    },
)
async def like(
    movie_id: int = Path(..., description="Internal movie ID (not TMDB ID)."),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Record a **like** for a movie by the authenticated user.

    - **Requires authentication** — send `Authorization: Bearer <token>`
    - Idempotent: liking the same movie twice returns the existing record (201)

    Use this to signal positive preference for the collaborative filtering engine.
    """
    await _resolve_movie(db, movie_id)
    interaction = await like_movie(db, current_user.id, movie_id)
    return InteractionResponse.model_validate(interaction)


@router.delete(
    "/like/{movie_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Unlike a movie",
)
async def unlike(
    movie_id: int = Path(..., description="Internal movie ID."),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Remove a like for a movie."""
    await _resolve_movie(db, movie_id)
    success = await unlike_movie(db, current_user.id, movie_id)
    if not success:
        raise HTTPException(status_code=404, detail="Like not found")
    return None


@router.post(
    "/watchlist/{movie_id}",
    response_model=InteractionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add a movie to your watchlist",
    responses={
        201: {"description": "Movie added to watchlist (or already present)."},
        401: {"description": "Authentication required."},
        404: {"description": "Movie not found."},
    },
)
async def watchlist_add(
    movie_id: int = Path(..., description="Internal movie ID (not TMDB ID)."),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Add a movie to the authenticated user's **watchlist**.

    - **Requires authentication**
    - Idempotent: adding the same movie twice returns the existing record (201)

    Retrieve the watchlist via `GET /interactions/watchlist`.
    """
    await _resolve_movie(db, movie_id)
    interaction = await add_to_watchlist(db, current_user.id, movie_id)
    return InteractionResponse.model_validate(interaction)


@router.delete(
    "/watchlist/{movie_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove a movie from your watchlist",
)
async def watchlist_remove(
    movie_id: int = Path(..., description="Internal movie ID."),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Remove a movie from the watchlist."""
    await _resolve_movie(db, movie_id)
    success = await remove_from_watchlist(db, current_user.id, movie_id)
    if not success:
        raise HTTPException(status_code=404, detail="Movie not in watchlist")
    return None


@router.post(
    "/rate/{movie_id}",
    response_model=InteractionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Rate a movie (1.0–5.0)",
    responses={
        201: {"description": "Movie rated successfully."},
        400: {"description": "Rating value out of range (must be 1.0–5.0)."},
        401: {"description": "Authentication required."},
        404: {"description": "Movie not found."},
    },
)
async def rate(
    movie_id: int = Path(..., description="Internal movie ID (not TMDB ID)."),
    body: RatingCreate = ...,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Rate a movie on a scale of **1.0 to 5.0**.

    - **Requires authentication**
    - Supports half-point ratings (e.g. 3.5, 4.5)
    - Re-rating the same movie **updates** the previous rating value
    - Rating at least **5 movies** unlocks collaborative-filtering recommendations

    Ratings are the primary signal used by the CF engine.
    """
    if body.rating_value < 1 or body.rating_value > 5:
        raise HTTPException(status_code=400, detail="Rating must be between 1 and 5")
    await _resolve_movie(db, movie_id)
    interaction = await rate_movie(db, current_user.id, movie_id, body.rating_value)
    return InteractionResponse.model_validate(interaction)


@router.get(
    "/watchlist",
    response_model=MovieListResponse,
    summary="Get your watchlist",
    responses={
        200: {"description": "Paginated watchlist returned."},
        401: {"description": "Authentication required."},
    },
)
async def watchlist_get(
    page: int = Query(1, ge=1, description="Page number (1-indexed)."),
    limit: int = Query(10, ge=1, le=50, description="Number of items per page (max 50)."),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Retrieve the authenticated user's **watchlist** (movies added via `POST /interactions/watchlist/{id}`).

    - **Requires authentication**
    - Results are ordered by most-recently-added first
    - Paginated via `page` and `limit` query parameters
    """
    skip = (page - 1) * limit
    movies, total = await get_watchlist(db, current_user.id, skip=skip, limit=limit)
    return MovieListResponse(
        results=[MovieResponse.model_validate(m) for m in movies],
        total=total,
        page=page,
    )
