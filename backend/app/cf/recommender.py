import logging

import numpy as np
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.cf.matrix import build_user_item_matrix
from app.cf.similarity import find_similar_users
from app.models.interaction import Interaction

logger = logging.getLogger("cf.recommender")


async def recommend_for_user(
    db: AsyncSession,
    user_id: int,
    n_recommendations: int = 10,
    n_similar_users: int = 5,
) -> list[int]:
    logger.info(
        "=== Starting recommendations for user %s (n_recommendations=%d, n_similar_users=%d) ===",
        user_id,
        n_recommendations,
        n_similar_users,
    )

    matrix, user_to_idx, idx_to_user, movie_to_idx, idx_to_movie = (
        await build_user_item_matrix(db, user_id)
    )

    if matrix is None or user_id not in user_to_idx:
        logger.warning(
            "No matrix or user %s not in mapping (matrix is None=%s), returning empty",
            user_id,
            matrix is None,
        )
        return []

    target_idx = user_to_idx[user_id]
    logger.info("Target user index in submatrix: %d", target_idx)

    similar_indices, similar_scores = find_similar_users(
        matrix, target_idx, n_similar=n_similar_users
    )

    if len(similar_indices) == 0:
        logger.warning("No similar users found for user %s, returning empty", user_id)
        return []

    target_ratings = matrix[target_idx].toarray().flatten()
    n_rated = np.count_nonzero(target_ratings)
    unseen = np.where(target_ratings == 0)[0]
    logger.info(
        "User has rated %d / %d movies in submatrix (%d unseen)",
        n_rated,
        len(target_ratings),
        len(unseen),
    )

    if len(unseen) == 0:
        logger.warning("User has rated every movie in submatrix, nothing to recommend")
        return []

    similar_rows = matrix[list(similar_indices)]
    mean_ratings = np.asarray(similar_rows.mean(axis=0)).flatten()
    candidate_scores = mean_ratings[unseen]

    top_candidate_indices = unseen[np.argsort(-candidate_scores)][:n_recommendations]
    recommended = [idx_to_movie[i] for i in top_candidate_indices]
    logger.info(
        "Raw recommendations (before filter): %s",
        recommended,
    )

    if not recommended:
        logger.warning("No recommended movies after scoring, returning empty")
        return []

    result = await db.execute(
        select(Interaction.movie_id).where(
            Interaction.user_id == user_id,
            Interaction.interaction_type.in_(["like", "watchlist"]),
            Interaction.movie_id.in_(recommended),
        )
    )
    already_interacted = {row[0] for row in result.all()}
    if already_interacted:
        logger.info(
            "Filtered out %d already-interacted movies (likes/watchlists): %s",
            len(already_interacted),
            already_interacted,
        )

    final = [mid for mid in recommended if mid not in already_interacted]
    logger.info(
        "Returning %d final recommendations: %s",
        len(final),
        final[:n_recommendations],
    )

    return final[:n_recommendations]
