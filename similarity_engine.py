import numpy as np
from evaluation_dataset import EVALUATION_DATASET


def compute_novelty(new_embedding, dataset_embeddings):
    """Compute novelty using cosine similarity against dataset_embeddings.

    Returns: dict with novelty_score (0-1), most_similar_project, similarity_score, is_derivative
    """
    if dataset_embeddings is None or len(dataset_embeddings) == 0:
        return {
            "novelty_score": 1.0,
            "most_similar_project": None,
            "similarity_score": 0.0,
            "is_derivative": False
        }

    sims = np.dot(dataset_embeddings, new_embedding)
    max_idx = int(np.argmax(sims))
    max_sim = float(np.max(sims))

    project_name = None
    try:
        project_name = EVALUATION_DATASET[max_idx]["project_name"]
    except Exception:
        project_name = None

    novelty = max(0.0, 1.0 - max_sim)
    is_derivative = max_sim >= 0.85

    return {
        "novelty_score": round(novelty, 3),
        "most_similar_project": project_name,
        "similarity_score": round(max_sim, 3),
        "is_derivative": is_derivative
    }
