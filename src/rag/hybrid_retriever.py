"""
Hybrid retrieval: dense vector search (ChromaDB) + sparse BM25 keyword search,
merged with Reciprocal Rank Fusion (RRF), with optional CrossEncoder re-ranking.

Architecture:
  1. Dense   — top-(n * multiplier) chunks via ChromaDB cosine similarity
  2. Sparse  — BM25 re-scoring of the same candidate pool
  3. Fusion  — RRF merges the two ranked lists into one combined score
  4. Rerank  — optional CrossEncoder (BAAI/bge-reranker-base) for final ordering
  5. Dedup   — remove duplicate headlines
"""
from __future__ import annotations

import re
from typing import Optional

from src.rag import vector_store
from src.rag.retriever import RetrievedContext, _compress_chunk
from src.utils.logger import logger

_reranker = None  # lazy-loaded CrossEncoder singleton


# ── Tokenisation ─────────────────────────────────────────────────────────────

def _tokenize(text: str) -> list[str]:
    """Character-level tokens for CJK; word-level tokens for ASCII."""
    tokens: list[str] = []
    for m in re.finditer(
        r'[一-鿿぀-ゟ゠-ヿ가-힯]|[a-z0-9]+',
        text.lower(),
    ):
        tokens.append(m.group())
    return tokens or text.lower().split()


# ── RRF ──────────────────────────────────────────────────────────────────────

def _rrf(rank: int, k: int = 60) -> float:
    return 1.0 / (k + rank)


# ── CrossEncoder (lazy) ───────────────────────────────────────────────────────

def _get_reranker():
    global _reranker
    if _reranker is None:
        from sentence_transformers import CrossEncoder
        logger.info("Loading CrossEncoder reranker: BAAI/bge-reranker-base")
        _reranker = CrossEncoder("BAAI/bge-reranker-base")
        logger.info("CrossEncoder loaded.")
    return _reranker


def _cross_encoder_rerank(query: str, chunks: list[dict], top_k: int) -> list[dict]:
    reranker = _get_reranker()
    pairs = [(query, c["content"][:512]) for c in chunks]
    scores = reranker.predict(pairs)
    ranked = sorted(zip(chunks, scores), key=lambda x: x[1], reverse=True)
    return [c for c, _ in ranked[:top_k]]


# ── Main retrieval function ───────────────────────────────────────────────────

def retrieve_hybrid(
    query: str,
    ticker: Optional[str] = None,
    n_results: int = 5,
    dense_weight: float = 0.6,
    use_reranker: bool = False,
    candidate_multiplier: int = 5,
    max_chars_per_chunk: int = 180,
) -> RetrievedContext:
    """Hybrid BM25 + dense retrieval with RRF fusion.

    Args:
        query: User query string.
        ticker: Optional ticker filter for ChromaDB.
        n_results: Final number of chunks to return.
        dense_weight: Weight in [0,1] given to the dense ranking in RRF.
        use_reranker: If True, apply CrossEncoder as a final re-ranking step.
        candidate_multiplier: Fetch this many × n_results candidates for BM25/RRF.
        max_chars_per_chunk: Truncation limit per chunk in assembled context.
    """
    try:
        from rank_bm25 import BM25Okapi
    except ImportError:
        logger.warning("rank-bm25 not installed — falling back to dense-only retrieval")
        from src.rag.retriever import retrieve_compressed
        return retrieve_compressed(query, ticker=ticker, n_results=n_results,
                                   max_chars_per_chunk=max_chars_per_chunk)

    n_candidates = n_results * candidate_multiplier

    # ── Step 1: Dense retrieval ───────────────────────────────────────────────
    raw_chunks = vector_store.query(query, n_results=n_candidates, ticker_filter=ticker)
    if not raw_chunks:
        return RetrievedContext(query=query, ticker=ticker, chunks=[], context_text="")

    # ── Step 2: BM25 on candidate pool ────────────────────────────────────────
    corpus = [c["content"] for c in raw_chunks]
    tokenized_corpus = [_tokenize(t) for t in corpus]
    tokenized_query = _tokenize(query)
    bm25 = BM25Okapi(tokenized_corpus)
    bm25_scores = bm25.get_scores(tokenized_query)  # shape: (n_candidates,)

    # Dense rank = original order (ChromaDB already sorts by score desc)
    dense_rank = {i: i + 1 for i in range(len(raw_chunks))}

    # BM25 rank = sorted descending
    bm25_order = sorted(range(len(raw_chunks)), key=lambda i: bm25_scores[i], reverse=True)
    bm25_rank = {idx: rank + 1 for rank, idx in enumerate(bm25_order)}

    # ── Step 3: RRF fusion ────────────────────────────────────────────────────
    fused: list[tuple[int, float]] = []
    for i in range(len(raw_chunks)):
        score = (dense_weight * _rrf(dense_rank[i])
                 + (1 - dense_weight) * _rrf(bm25_rank[i]))
        fused.append((i, score))
    fused.sort(key=lambda x: x[1], reverse=True)
    merged = [raw_chunks[i] for i, _ in fused]

    # ── Step 4: Dedup by headline ─────────────────────────────────────────────
    seen_titles: set[str] = set()
    deduped: list[dict] = []
    for chunk in merged:
        title = chunk["metadata"].get("title", "").strip()
        if title and title in seen_titles:
            continue
        if title:
            seen_titles.add(title)
        deduped.append(chunk)
        if len(deduped) >= n_results * 2:
            break

    # ── Step 5: Optional CrossEncoder re-ranking ─────────────────────────────
    if use_reranker and len(deduped) > 1:
        try:
            deduped = _cross_encoder_rerank(query, deduped, top_k=n_results)
        except Exception as exc:
            logger.warning(f"CrossEncoder re-ranking failed, using RRF order: {exc}")

    final_chunks = deduped[:n_results]

    # ── Step 6: Assemble context text ─────────────────────────────────────────
    context_parts: list[str] = []
    for chunk in final_chunks:
        meta = chunk["metadata"]
        title = meta.get("title", "")
        date = meta.get("published_at", "")[:10] if meta.get("published_at") else ""
        compressed = _compress_chunk(chunk["content"], max_chars=max_chars_per_chunk)
        header = f"[{date}] {title}" if title else f"[{date}]"
        context_parts.append(f"{header}\n{compressed}")

    logger.debug(
        f"retrieve_hybrid: {len(raw_chunks)} raw → {len(final_chunks)} after RRF+dedup"
        + (" + rerank" if use_reranker else "")
    )
    return RetrievedContext(
        query=query,
        ticker=ticker,
        chunks=final_chunks,
        context_text="\n\n".join(context_parts),
    )
