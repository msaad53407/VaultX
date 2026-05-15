import logging

import numpy as np
from scipy.sparse import csr_matrix
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.interaction import Interaction

logger = logging.getLogger("cf.matrix")

DEFAULT_N_CANDIDATES = 100
MIN_OVERLAP = 3


async def build_user_item_matrix(
    db: AsyncSession,
    user_id: int,
    n_candidate_users: int = DEFAULT_N_CANDIDATES,
    min_overlap: int = MIN_OVERLAP,
) -> tuple:
    logger.info("Building submatrix for user %s", user_id)

    target_result = await db.execute(
        select(Interaction.movie_id)
        .where(
            Interaction.user_id == user_id,
            Interaction.interaction_type == "rating",
            Interaction.rating_value.isnot(None),
        )
    )
    target_movie_ids = [row[0] for row in target_result.all()]
    logger.info("Target user has rated %d movies", len(target_movie_ids))
    if not target_movie_ids:
        logger.warning("No ratings found for user %s, returning None", user_id)
        return None, {}, {}, {}, {}

    co_result = await db.execute(
        select(Interaction.user_id, func.count(Interaction.id).label("overlap"))
        .where(
            Interaction.interaction_type == "rating",
            Interaction.rating_value.isnot(None),
            Interaction.movie_id.in_(target_movie_ids),
            Interaction.user_id != user_id,
        )
        .group_by(Interaction.user_id)
        .having(func.count(Interaction.id) >= min_overlap)
        .order_by(func.count(Interaction.id).desc())
        .limit(n_candidate_users)
    )
    similar_user_rows = co_result.all()
    similar_user_ids = [row[0] for row in similar_user_rows]
    logger.info(
        "Found %d candidate co-rating users with overlap >= %d",
        len(similar_user_ids),
        min_overlap,
    )
    if not similar_user_ids:
        logger.warning(
            "No co-rating users found for user %s (need >= %d overlap), returning None",
            user_id,
            min_overlap,
        )
        return None, {}, {}, {}, {}

    for i, row in enumerate(similar_user_rows[:5]):
        logger.debug("  Top co-rater #%d: user_id=%s overlap=%d", i + 1, row[0], row[1])

    all_user_ids = [user_id] + similar_user_ids
    logger.info(
        "Loading ratings for %d users (target + %d co-raters)",
        len(all_user_ids),
        len(similar_user_ids),
    )
    ratings_result = await db.execute(
        select(Interaction.user_id, Interaction.movie_id, Interaction.rating_value)
        .where(
            Interaction.interaction_type == "rating",
            Interaction.rating_value.isnot(None),
            Interaction.user_id.in_(all_user_ids),
        )
    )
    all_rows = ratings_result.all()
    logger.info("Loaded %d rating rows total", len(all_rows))
    if not all_rows:
        logger.warning("No rating rows loaded despite having users, returning None")
        return None, {}, {}, {}, {}

    unique_users = list(dict.fromkeys(all_user_ids))
    unique_movies = sorted({r[1] for r in all_rows})

    user_to_idx = {uid: i for i, uid in enumerate(unique_users)}
    movie_to_idx = {mid: i for i, mid in enumerate(unique_movies)}
    idx_to_user = {i: uid for uid, i in user_to_idx.items()}
    idx_to_movie = {i: mid for mid, i in movie_to_idx.items()}

    rows_idx = np.empty(len(all_rows), dtype=np.int32)
    cols_idx = np.empty(len(all_rows), dtype=np.int32)
    ratings_arr = np.empty(len(all_rows), dtype=np.float32)

    for i, (uid, mid, rating) in enumerate(all_rows):
        rows_idx[i] = user_to_idx[uid]
        cols_idx[i] = movie_to_idx[mid]
        ratings_arr[i] = rating

    matrix = csr_matrix(
        (ratings_arr, (rows_idx, cols_idx)),
        shape=(len(unique_users), len(unique_movies)),
        dtype=float,
    )

    mem_kb = (matrix.data.nbytes + matrix.indices.nbytes + matrix.indptr.nbytes) / 1024
    logger.info(
        "Submatrix built: %d users x %d movies, %d non-zero entries, %.1f KB, density=%.1f%%",
        matrix.shape[0],
        matrix.shape[1],
        matrix.nnz,
        mem_kb,
        matrix.nnz / (matrix.shape[0] * matrix.shape[1]) * 100,
    )

    return matrix, user_to_idx, idx_to_user, movie_to_idx, idx_to_movie
