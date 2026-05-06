"""
RAG retrieval pipeline: orchestrates scraping → embedding → query → context assembly.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

from config.settings import settings
from src.data.news_scraper import fetch_news_for_ticker
from src.data.preprocessor import prepare_rag_documents
from src.data.stock_fetcher import fetch_stock_info
from src.rag import vector_store
from src.utils.logger import logger


def _compress_chunk(content: str, max_chars: int = 180) -> str:
    """Extract leading sentences from a chunk up to max_chars.

    Splitting on sentence-ending punctuation keeps semantic units intact,
    whereas a hard truncation mid-sentence confuses the LLM.
    """
    sentences = re.split(r"(?<=[。！？.!?])\s*", content.strip())
    result = ""
    for sent in sentences:
        if not sent:
            continue
        if len(result) + len(sent) <= max_chars:
            result += sent
        else:
            break
    return result if result else content[:max_chars]


@dataclass
class RetrievedContext:
    query: str
    ticker: Optional[str]
    chunks: list[dict]       # [{content, metadata, score}]
    context_text: str        # assembled prompt-ready context


def ingest_ticker(
    ticker: str,
    max_articles: int = None,
    fetch_full_text: bool = True,
) -> int:
    """Fetch news + stock info, embed, and store in ChromaDB. Returns number of docs added."""
    max_articles = max_articles or settings.NEWS_MAX_ARTICLES
    logger.info(f"Ingesting data for {ticker}")

    articles = fetch_news_for_ticker(ticker, max_articles=max_articles, fetch_full_text=fetch_full_text)
    try:
        stock_info = fetch_stock_info(ticker)
        stock_infos = [stock_info]
    except Exception as e:
        logger.warning(f"Could not fetch stock info for {ticker}: {e}")
        stock_infos = []

    documents = prepare_rag_documents(
        articles=articles,
        stock_infos=stock_infos,
        chunk_size=settings.CHUNK_SIZE,
        overlap=settings.CHUNK_OVERLAP,
    )
    return vector_store.add_documents(documents)


def retrieve(
    query: str,
    ticker: Optional[str] = None,
    n_results: int = None,
) -> RetrievedContext:
    n_results = n_results or settings.RAG_TOP_K
    chunks = vector_store.query(query, n_results=n_results, ticker_filter=ticker)

    context_parts = []
    for i, chunk in enumerate(chunks, 1):
        meta = chunk["metadata"]
        source = meta.get("source", "")
        title = meta.get("title", "")
        date = meta.get("published_at", "")[:10] if meta.get("published_at") else ""
        context_parts.append(
            f"[文件{i}] 來源: {source} | 標題: {title} | 日期: {date}\n{chunk['content']}"
        )

    context_text = "\n\n".join(context_parts)
    return RetrievedContext(
        query=query,
        ticker=ticker,
        chunks=chunks,
        context_text=context_text,
    )


def retrieve_compressed(
    query: str,
    ticker: Optional[str] = None,
    n_results: int = 3,
    max_chars_per_chunk: int = 180,
) -> RetrievedContext:
    """Compressed retrieval for faster LLM inference.

    Differences from retrieve():
    - Fetches top-3 instead of top-5 chunks by default
    - Truncates each chunk to leading sentences within max_chars_per_chunk
    - Deduplicates chunks that share the same headline
    - Uses a compact one-line header instead of the verbose [文件N] format
    """
    # Fetch extra candidates so dedup still yields n_results unique articles.
    # Same article can occupy multiple consecutive slots (different chunk_index but same title),
    # so fetching 3x gives enough headroom without a second round-trip.
    raw_chunks = vector_store.query(query, n_results=n_results * 3, ticker_filter=ticker)

    context_parts = []
    filtered_chunks = []
    seen_titles: set[str] = set()

    for chunk in raw_chunks:
        if len(filtered_chunks) >= n_results:
            break
        meta = chunk["metadata"]
        title = meta.get("title", "").strip()
        date = meta.get("published_at", "")[:10] if meta.get("published_at") else ""

        if title and title in seen_titles:
            continue
        if title:
            seen_titles.add(title)

        filtered_chunks.append(chunk)
        compressed = _compress_chunk(chunk["content"], max_chars=max_chars_per_chunk)
        header = f"[{date}] {title}" if title else f"[{date}]"
        context_parts.append(f"{header}\n{compressed}")

    context_text = "\n\n".join(context_parts)
    logger.debug(
        f"retrieve_compressed: {len(raw_chunks)} raw → {len(filtered_chunks)} after dedup, "
        f"{len(context_text)} chars total"
    )
    return RetrievedContext(
        query=query,
        ticker=ticker,
        chunks=filtered_chunks,
        context_text=context_text,
    )


def ingest_and_retrieve(
    tickers: list[str],
    query: str,
    max_articles: int = None,
    n_results: int = None,
) -> RetrievedContext:
    """Convenience: ingest all tickers then retrieve relevant context."""
    for ticker in tickers:
        ingest_ticker(ticker, max_articles=max_articles)
    ticker_filter = tickers[0] if len(tickers) == 1 else None
    return retrieve(query, ticker=ticker_filter, n_results=n_results)
