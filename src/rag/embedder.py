"""
Embedding layer using sentence-transformers.
Uses a multilingual model to support both Chinese and English financial text.
"""
from __future__ import annotations

from typing import Union
import numpy as np
from sentence_transformers import SentenceTransformer

from config.settings import settings
from src.utils.logger import logger

_model_instance: SentenceTransformer | None = None


def get_embedder() -> SentenceTransformer:
    global _model_instance
    if _model_instance is None:
        logger.info(f"Loading embedding model: {settings.EMBEDDING_MODEL}")
        _model_instance = SentenceTransformer(settings.EMBEDDING_MODEL)
        logger.info("Embedding model loaded.")
    return _model_instance


def embed_texts(texts: list[str], batch_size: int = 32) -> np.ndarray:
    embedder = get_embedder()
    embeddings = embedder.encode(
        texts,
        batch_size=batch_size,
        show_progress_bar=len(texts) > 50,
        normalize_embeddings=True,
    )
    return embeddings


def embed_query(query: str) -> np.ndarray:
    return embed_texts([query])[0]


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """Manual cosine similarity — available for ad-hoc use.
    The RAG pipeline does not call this directly; ChromaDB handles similarity
    internally, and embed_texts() already returns L2-normalised vectors
    (normalize_embeddings=True), so np.dot(a, b) == cosine similarity there.
    """
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-8))
