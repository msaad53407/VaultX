import logging

import numpy as np
from scipy.sparse import csr_matrix
from sklearn.metrics.pairwise import cosine_similarity

logger = logging.getLogger("cf.similarity")


def find_similar_users(
    matrix: csr_matrix,
    target_idx: int,
    n_similar: int = 5,
) -> tuple[np.ndarray, np.ndarray]:
    n_others = matrix.shape[0] - 1
    logger.info(
        "Computing cosine similarity for user index %d against %d others",
        target_idx,
        n_others,
    )

    target_vec = matrix[target_idx]
    similarities = cosine_similarity(target_vec, matrix).flatten()
    similarities[target_idx] = -1.0

    top_n = min(n_similar + 1, matrix.shape[0])
    top_indices = np.argpartition(similarities, -top_n)[-top_n:]
    top_indices = top_indices[np.argsort(-similarities[top_indices])]

    top_indices = top_indices[top_indices != target_idx][:n_similar]
    top_scores = similarities[top_indices]

    logger.info(
        "Top %d similar users: indices=%s scores=%s",
        len(top_indices),
        top_indices.tolist(),
        [f"{s:.4f}" for s in top_scores],
    )

    return top_indices, top_scores
