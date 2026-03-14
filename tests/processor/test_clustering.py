from __future__ import annotations

import numpy as np
import pytest

from taskmining.processor.clustering import MIN_EPISODES_FOR_CLUSTERING, cluster_episodes
from taskmining.processor.embeddings import embedding_to_bytes


def _make_embedding(dim: int = 384, seed: int = 0) -> bytes:
    rng = np.random.default_rng(seed)
    vec = rng.standard_normal(dim).astype(np.float32)
    return embedding_to_bytes(vec)


def _make_embeddings(n: int, dim: int = 384, base_seed: int = 0) -> list[tuple[int, bytes]]:
    return [(i + 1, _make_embedding(dim, seed=base_seed + i)) for i in range(n)]


class TestClusterEpisodesTooFew:
    def test_below_threshold_returns_empty(self):
        embeddings = _make_embeddings(MIN_EPISODES_FOR_CLUSTERING - 1)
        result = cluster_episodes(embeddings)
        assert result == {}

    def test_empty_list_returns_empty(self):
        assert cluster_episodes([]) == {}


class TestClusterEpisodesWithEnoughData:
    def test_returns_dict_with_episode_ids(self):
        n = 30
        embeddings = _make_embeddings(n)
        result = cluster_episodes(embeddings)
        assert isinstance(result, dict)
        assert len(result) == n
        for eid in range(1, n + 1):
            assert eid in result

    def test_labels_are_strings(self):
        embeddings = _make_embeddings(25)
        result = cluster_episodes(embeddings)
        for label in result.values():
            assert isinstance(label, str)
            assert label.startswith("cluster_") or label == "unclustered"

    def test_distinct_groups_get_different_labels(self):
        """Two well-separated clusters should produce at least 2 distinct labels."""
        dim = 384
        embeddings = []
        rng = np.random.default_rng(42)

        # Group A: centred around +5
        for i in range(15):
            vec = rng.standard_normal(dim).astype(np.float32) * 0.1 + 5.0
            embeddings.append((i + 1, embedding_to_bytes(vec)))

        # Group B: centred around -5
        for i in range(15):
            vec = rng.standard_normal(dim).astype(np.float32) * 0.1 - 5.0
            embeddings.append((i + 16, embedding_to_bytes(vec)))

        result = cluster_episodes(embeddings)
        labels = set(result.values()) - {"unclustered"}
        assert len(labels) >= 2, f"Expected >= 2 clusters, got {labels}"

    def test_at_threshold_boundary(self):
        embeddings = _make_embeddings(MIN_EPISODES_FOR_CLUSTERING)
        result = cluster_episodes(embeddings)
        assert isinstance(result, dict)
        assert len(result) == MIN_EPISODES_FOR_CLUSTERING
