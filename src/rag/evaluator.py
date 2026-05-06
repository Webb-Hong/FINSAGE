"""
RAG Quality Evaluator — lightweight local metrics (no second LLM required).

Three metrics mirroring RAGAS concepts:

1. context_relevance  (0-1)
   Average cosine similarity of retrieved chunks to the query.
   Source: ChromaDB score field = 1 - cosine_distance (already computed).

2. answer_faithfulness  (0-1)
   Semantic similarity between the answer and the concatenated context.
   Measures how "grounded" the answer is in the retrieved material.

3. answer_relevance  (0-1)
   Cosine similarity between the query embedding and the answer embedding.
   Measures how on-topic the answer is.

All embeddings use the existing MiniLM singleton so no extra model is loaded.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np

from src.rag.retriever import RetrievedContext
from src.utils.logger import logger


@dataclass
class RAGEvalResult:
    query: str
    ticker: Optional[str]
    context_relevance: float
    answer_faithfulness: float
    answer_relevance: float
    chunk_scores: list[float]
    num_chunks: int

    def overall_score(self) -> float:
        """Simple unweighted average of the three metrics."""
        return round((self.context_relevance + self.answer_faithfulness + self.answer_relevance) / 3, 4)

    def to_dict(self) -> dict:
        return {
            "query": self.query,
            "ticker": self.ticker or "—",
            "context_relevance": round(self.context_relevance, 4),
            "answer_faithfulness": round(self.answer_faithfulness, 4),
            "answer_relevance": round(self.answer_relevance, 4),
            "overall": self.overall_score(),
            "num_chunks": self.num_chunks,
        }


def _cosine(a: np.ndarray, b: np.ndarray) -> float:
    """Cosine similarity for L2-normalised vectors (dot product = cosine)."""
    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return float(np.dot(a, b) / (norm_a * norm_b))


def _sim_to_score(cosine_sim: float) -> float:
    """Map cosine similarity [-1, 1] to a [0, 1] quality score."""
    return max(0.0, min(1.0, (cosine_sim + 1) / 2))


def evaluate(
    query: str,
    answer: str,
    context: RetrievedContext,
) -> RAGEvalResult:
    """Compute all three RAG quality metrics for a single query-answer pair."""
    from src.rag.embedder import embed_query

    # ── 1. Context Relevance ─────────────────────────────────────────────────
    chunk_scores = [float(c.get("score", 0.0)) for c in context.chunks]
    context_relevance = float(np.mean(chunk_scores)) if chunk_scores else 0.0

    # ── 2. Answer Faithfulness ───────────────────────────────────────────────
    # Semantic similarity between the answer and the full context text.
    # Use first 400 chars of context to stay within embedding model token limit.
    context_sample = context.context_text[:400] if context.context_text else ""
    answer_sample = answer[:400] if answer else ""

    if context_sample and answer_sample:
        ctx_emb = embed_query(context_sample)
        ans_emb = embed_query(answer_sample)
        faithfulness = _sim_to_score(_cosine(ctx_emb, ans_emb))
    else:
        faithfulness = 0.0

    # ── 3. Answer Relevance ──────────────────────────────────────────────────
    if answer_sample:
        q_emb = embed_query(query)
        a_emb = embed_query(answer_sample)
        answer_relevance = _sim_to_score(_cosine(q_emb, a_emb))
    else:
        answer_relevance = 0.0

    result = RAGEvalResult(
        query=query,
        ticker=context.ticker,
        context_relevance=round(context_relevance, 4),
        answer_faithfulness=round(faithfulness, 4),
        answer_relevance=round(answer_relevance, 4),
        chunk_scores=chunk_scores,
        num_chunks=len(chunk_scores),
    )
    logger.debug(
        f"RAG eval [{context.ticker}]: relevance={result.context_relevance:.3f} "
        f"faithfulness={result.answer_faithfulness:.3f} "
        f"answer_relevance={result.answer_relevance:.3f}"
    )
    return result


# ── Predefined evaluation suite ───────────────────────────────────────────────

DEFAULT_EVAL_QUERIES = [
    {"ticker": "2330.TW", "query": "台積電近期的財務表現與投資展望"},
    {"ticker": "2330.TW", "query": "台積電的主要競爭風險"},
    {"ticker": "AAPL",    "query": "Apple 最新季度業績與未來展望"},
    {"ticker": "AAPL",    "query": "Apple 的 AI 佈局與競爭地位"},
    {"ticker": "0050.TW", "query": "台灣50 ETF 的配息與市場風險"},
]


def run_batch_eval(
    queries: list[dict] | None = None,
    model_mode: str = "base",
    max_articles: int = 5,
) -> list[RAGEvalResult]:
    """Run RAG+LLM for each query and return evaluation results.

    Each item in queries should have {"ticker": str, "query": str}.
    This is intentionally decoupled from the Streamlit UI so it can be
    called from tests or scripts.
    """
    from src.llm.analyzer import _ingest_if_needed
    from src.llm.model_manager import model_manager
    from src.llm.prompts import stock_analysis_prompt
    from src.rag.retriever import retrieve_compressed

    if queries is None:
        queries = DEFAULT_EVAL_QUERIES

    model_manager.load(model_mode)
    results = []

    for item in queries:
        ticker = item["ticker"]
        query = item["query"]
        try:
            _ingest_if_needed(ticker, max_articles=max_articles)
            ctx = retrieve_compressed(query, ticker=ticker, n_results=3)
            prompt = stock_analysis_prompt(
                ticker=ticker,
                stock_name=ticker,
                context=ctx.context_text,
                technical_summary="（批次評估，略去技術指標）",
            )
            answer = model_manager.generate(prompt, max_new_tokens=256)
            results.append(evaluate(query=query, answer=answer, context=ctx))
        except Exception as e:
            logger.warning(f"Batch eval failed for {ticker} / '{query}': {e}")

    return results
