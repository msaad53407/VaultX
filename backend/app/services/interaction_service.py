from sqlalchemy import func, select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.interaction import Interaction
from app.models.movie import Movie


async def like_movie(db: AsyncSession, user_id: int, movie_id: int) -> Interaction:
    result = await db.execute(
        select(Interaction).where(
            and_(
                Interaction.user_id == user_id,
                Interaction.movie_id == movie_id,
                Interaction.interaction_type == "like",
            )
        )
    )
    existing = result.scalar_one_or_none()
    if existing:
        return existing

    interaction = Interaction(user_id=user_id, movie_id=movie_id, interaction_type="like")
    db.add(interaction)
    await db.commit()
    await db.refresh(interaction)
    return interaction


async def unlike_movie(db: AsyncSession, user_id: int, movie_id: int) -> bool:
    result = await db.execute(
        select(Interaction).where(
            and_(
                Interaction.user_id == user_id,
                Interaction.movie_id == movie_id,
                Interaction.interaction_type == "like",
            )
        )
    )
    existing = result.scalar_one_or_none()
    if existing:
        await db.delete(existing)
        await db.commit()
        return True
    return False


async def add_to_watchlist(db: AsyncSession, user_id: int, movie_id: int) -> Interaction:
    result = await db.execute(
        select(Interaction).where(
            and_(
                Interaction.user_id == user_id,
                Interaction.movie_id == movie_id,
                Interaction.interaction_type == "watchlist",
            )
        )
    )
    existing = result.scalar_one_or_none()
    if existing:
        return existing

    interaction = Interaction(user_id=user_id, movie_id=movie_id, interaction_type="watchlist")
    db.add(interaction)
    await db.commit()
    await db.refresh(interaction)
    return interaction


async def remove_from_watchlist(db: AsyncSession, user_id: int, movie_id: int) -> bool:
    result = await db.execute(
        select(Interaction).where(
            and_(
                Interaction.user_id == user_id,
                Interaction.movie_id == movie_id,
                Interaction.interaction_type == "watchlist",
            )
        )
    )
    existing = result.scalar_one_or_none()
    if existing:
        await db.delete(existing)
        await db.commit()
        return True
    return False


async def rate_movie(db: AsyncSession, user_id: int, movie_id: int, rating_value: float) -> Interaction:
    result = await db.execute(
        select(Interaction).where(
            and_(
                Interaction.user_id == user_id,
                Interaction.movie_id == movie_id,
                Interaction.interaction_type == "rating",
            )
        )
    )
    existing = result.scalar_one_or_none()
    if existing:
        existing.rating_value = rating_value
        await db.commit()
        await db.refresh(existing)
        return existing

    interaction = Interaction(
        user_id=user_id,
        movie_id=movie_id,
        interaction_type="rating",
        rating_value=rating_value,
    )
    db.add(interaction)
    await db.commit()
    await db.refresh(interaction)
    return interaction


async def get_watchlist(
    db: AsyncSession, user_id: int, skip: int = 0, limit: int = 10
) -> tuple[list[Movie], int]:
    count_result = await db.execute(
        select(func.count(Interaction.id)).where(
            and_(
                Interaction.user_id == user_id,
                Interaction.interaction_type == "watchlist",
            )
        )
    )
    total = count_result.scalar() or 0

    result = await db.execute(
        select(Movie)
        .join(Interaction, Interaction.movie_id == Movie.id)
        .where(
            and_(
                Interaction.user_id == user_id,
                Interaction.interaction_type == "watchlist",
            )
        )
        .order_by(Interaction.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    movies = list(result.scalars().all())
    return movies, total
