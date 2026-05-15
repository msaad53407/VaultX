from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, get_db
from app.models.user import User
from app.schemas.movie import MovieListResponse, MovieResponse
from app.services.recommendation_service import get_recommendations

router = APIRouter(prefix="/recommendations", tags=["recommendations"])


@router.get(
    "/me",
    response_model=MovieListResponse,
    summary="Get personalized movie recommendations",
    responses={
        200: {"description": "List of recommended movies returned."},
        401: {"description": "Authentication required."},
    },
)
async def recommend_me(
    limit: int = Query(10, ge=1, le=50, description="Number of recommendations to return (1–50)."),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Get movie recommendations **personalized** for the authenticated user.

    - **Requires authentication**

    ### How it works

    1. **Cold start (< 5 ratings)** — returns the most-popular movies (most-rated first)
    2. **Warm (5+ ratings)** — uses collaborative filtering:
       - Builds a user-item rating matrix from all users
       - Finds the top-5 most similar users (cosine similarity)
       - Scores unwatched movies by mean rating from similar users
       - Returns the top-N scored movies

    ### Tips

    - Rate at least 5 movies to get personalized picks
    - Movies you've already liked or watchlisted are filtered out
    - Seed movies are enriched with TMDB metadata (poster, overview) the first time they're recommended
    """
    movies = await get_recommendations(db, current_user.id, limit)
    return MovieListResponse(
        results=[MovieResponse.model_validate(m) for m in movies],
        total=len(movies),
        page=1,
    )
