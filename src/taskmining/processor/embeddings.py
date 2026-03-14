from __future__ import annotations

import logging

import numpy as np

from taskmining.config import settings

logger = logging.getLogger(__name__)

_model = None


def get_model():
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer

        logger.info("Loading embedding model: %s", settings.embedding_model)
        _model = SentenceTransformer(settings.embedding_model)
        logger.info("Embedding model loaded")
    return _model


def compute_embedding(texts: list[str]) -> np.ndarray:
    model = get_model()
    combined = " | ".join(texts)
    embedding = model.encode([combined], show_progress_bar=False)
    return embedding[0]


def compute_embeddings_batch(text_groups: list[list[str]]) -> list[np.ndarray]:
    model = get_model()
    combined = [" | ".join(group) for group in text_groups]
    embeddings = model.encode(combined, show_progress_bar=True, batch_size=32)
    return list(embeddings)


def embedding_to_bytes(embedding: np.ndarray) -> bytes:
    return embedding.astype(np.float32).tobytes()


def bytes_to_embedding(data: bytes) -> np.ndarray:
    return np.frombuffer(data, dtype=np.float32)
