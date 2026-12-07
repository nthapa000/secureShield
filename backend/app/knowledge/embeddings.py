"""Text to vector with a small local model (fastembed); loaded once per process."""

from functools import lru_cache

from fastembed import TextEmbedding
from fastembed.rerank.cross_encoder import TextCrossEncoder

MODEL_NAME = "BAAI/bge-small-en-v1.5"


# Load the model on first use (about 15 seconds the first time it downloads).
@lru_cache(maxsize=1)
def model() -> TextEmbedding:
    """Return the shared embedding model."""
    return TextEmbedding(MODEL_NAME)


# Embed texts; returns plain float lists ready for pgvector.
def embed(texts: list[str]) -> list[list[float]]:
    """Return one 384-number vector per text."""
    return [vector.tolist() for vector in model().embed(texts)]


RERANK_MODEL = "Xenova/ms-marco-MiniLM-L-6-v2"


# Load the cross-encoder that re-orders the vector candidates.
@lru_cache(maxsize=1)
def reranker() -> TextCrossEncoder:
    """Return the shared reranking model."""
    return TextCrossEncoder(RERANK_MODEL)


# One relevance number per passage for the question (higher is better).
def rerank_scores(question: str, texts: list[str]) -> list[float]:
    """Score each text against the question with the cross-encoder."""
    return [float(score) for score in reranker().rerank(question, texts)]
