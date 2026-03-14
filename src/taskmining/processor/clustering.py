from __future__ import annotations

import logging

import numpy as np

from taskmining.processor.embeddings import bytes_to_embedding

logger = logging.getLogger(__name__)

MIN_EPISODES_FOR_CLUSTERING = 20


def cluster_episodes(
    embeddings: list[tuple[int, bytes]],
) -> dict[int, str]:
    if len(embeddings) < MIN_EPISODES_FOR_CLUSTERING:
        logger.info(
            "Too few episodes for clustering (%d < %d), using application-based grouping",
            len(embeddings),
            MIN_EPISODES_FOR_CLUSTERING,
        )
        return {}

    episode_ids = [eid for eid, _ in embeddings]
    vectors = np.array([bytes_to_embedding(data) for _, data in embeddings])

    try:
        import hdbscan

        clusterer = hdbscan.HDBSCAN(
            min_cluster_size=3,
            min_samples=2,
            metric="euclidean",
        )
        labels = clusterer.fit_predict(vectors)
    except ImportError:
        logger.warning("hdbscan not available, falling back to DBSCAN")
        from sklearn.cluster import DBSCAN

        clusterer = DBSCAN(eps=0.5, min_samples=3, metric="cosine")
        labels = clusterer.fit_predict(vectors)

    result: dict[int, str] = {}
    for episode_id, label in zip(episode_ids, labels):
        if label == -1:
            result[episode_id] = "unclustered"
        else:
            result[episode_id] = f"cluster_{label}"

    n_clusters = len(set(labels) - {-1})
    n_noise = list(labels).count(-1)
    logger.info("Clustering: %d clusters, %d noise points", n_clusters, n_noise)

    return result
