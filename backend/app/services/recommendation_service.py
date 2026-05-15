import logging

from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.cf.recommender import recommend_for_user
from app.models.interaction import Interaction
from app.models.movie import Movie
from app.services.movie_service import enrich_movie

logger = logging.getLogger("services.recommendation")

MIN_INTERACTIONS_FOR_CF = 5


async def get_recommendations(db: AsyncSession, user_id: int, limit: int = 10) -> list[Movie]:
    logger.info(
        "=== get_recommendations(user_id=%s, limit=%d) ===",
        user_id,
        limit,
    )

    count_result = await db.execute(
        select(func.count(Interaction.id)).where(
            and_(
                Interaction.user_id == user_id,
                Interaction.interaction_type == "rating",
            )
        )
    )
    rating_count = count_result.scalar() or 0
    logger.info("User %s has %d ratings total", user_id, rating_count)

    if rating_count < MIN_INTERACTIONS_FOR_CF:
        logger.info(
            "User %s has %d ratings (< %d), skipping CF — falling back to popular movies",
            user_id,
            rating_count,
            MIN_INTERACTIONS_FOR_CF,
        )
        movies = await _get_popular_movies(db, limit)
        logger.info("Popular fallback returned %d movies", len(movies))
        enriched = []
        for m in movies:
            enriched_m = await enrich_movie(db, m)
            enriched.append(enriched_m)
        logger.info("Returning %d enriched popular recommendations", len(enriched))
        return enriched

    logger.info("User %s has enough ratings (%d >= %d), running CF", user_id, rating_count, MIN_INTERACTIONS_FOR_CF)
    movie_ids = await recommend_for_user(db, user_id, limit)

    if not movie_ids:
        logger.warning(
            "CF returned empty list for user %s (has %d ratings), falling back to popular movies",
            user_id,
            rating_count,
        )
        movies = await _get_popular_movies(db, limit)
        logger.info("Popular fallback returned %d movies", len(movies))
        enriched = []
        for m in movies:
            enriched_m = await enrich_movie(db, m)
            enriched.append(enriched_m)
        logger.info("Returning %d enriched popular recommendations (CF fallback)", len(enriched))
        return enriched

    logger.info("CF returned %d movie IDs for user %s", len(movie_ids), user_id)

    result = await db.execute(
        select(Movie).where(Movie.id.in_(movie_ids))
    )
    movies = result.scalars().all()
    id_order = {mid: i for i, mid in enumerate(movie_ids)}
    movies.sort(key=lambda m: id_order.get(m.id, 999))
    logger.info("Fetched %d Movie rows from DB, enriching with TMDB...", len(movies))

    enriched = []
    for m in movies:
        enriched_m = await enrich_movie(db, m)
        enriched.append(enriched_m)

    logger.info("Returning %d enriched CF recommendations", len(enriched))
    return enriched


async def _get_popular_movies(db: AsyncSession, limit: int = 10) -> list[Movie]:
    logger.info("Fetching top %d popular movies by rating count + avg rating", limit)

    subquery = (
        select(
            Interaction.movie_id,
            func.avg(Interaction.rating_value).label("avg_rating"),
            func.count(Interaction.id).label("rating_count"),
        )
        .where(Interaction.interaction_type == "rating")
        .group_by(Interaction.movie_id)
        .subquery()
    )

    result = await db.execute(
        select(Movie)
        .join(subquery, Movie.id == subquery.c.movie_id)
        .order_by(subquery.c.rating_count.desc(), subquery.c.avg_rating.desc())
        .limit(limit)
    )
    movies = list(result.scalars().all())
    logger.info("Popular movies query returned %d movies", len(movies))
    return movies
