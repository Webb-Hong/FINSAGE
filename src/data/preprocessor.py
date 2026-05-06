"""
Data preprocessing utilities: text cleaning, chunking, and document creation for RAG.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from typing import Optional

from src.data.news_scraper import NewsArticle
from src.data.stock_fetcher import StockInfo


@dataclass
class Document:
    content: str
    metadata: dict
    doc_id: str


def clean_text(text: str) -> str:
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"\s+", " ", text)
    # Keep CJK characters, basic Latin, punctuation, and common financial symbols
    text = re.sub(r"[^\w\s一-鿿㐀-䶿.,!?;:()%+\-/]", "", text)
    return text.strip()


def _stable_hash(s: str) -> str:
    """Return a stable 12-char hex hash of s (md5, not Python's session-dependent hash)."""
    return hashlib.md5(s.encode("utf-8", errors="replace")).hexdigest()[:12]


def chunk_text(text: str, chunk_size: int = 512, overlap: int = 64) -> list[str]:
    """Split text into overlapping chunks by character count.

    Uses character-level splitting so Chinese text (no whitespace between words)
    is chunked correctly. Tries to break at sentence boundaries (。！？.!?) near
    the end of each window to avoid cutting mid-sentence.
    """
    if not text:
        return []

    chunks: list[str] = []
    start = 0
    length = len(text)

    while start < length:
        end = min(start + chunk_size, length)

        # Try to snap the cut-point to a sentence boundary in the latter half of the chunk
        if end < length:
            for pos in range(end, max(start + chunk_size // 2, start), -1):
                if text[pos - 1] in "。！？.!?\n":
                    end = pos
                    break

        chunks.append(text[start:end])
        start += chunk_size - overlap

    return chunks


def article_to_documents(article: NewsArticle, chunk_size: int = 512, overlap: int = 64) -> list[Document]:
    body = article.full_text or article.summary
    body = clean_text(body)
    if not body:
        return []

    # Use a stable URL-based hash so doc_ids are consistent across restarts,
    # preventing duplicate insertions into ChromaDB on subsequent scrapes.
    url_hash = _stable_hash(article.url or article.title)
    chunks = chunk_text(body, chunk_size, overlap)
    docs = []
    for i, chunk in enumerate(chunks):
        docs.append(Document(
            content=chunk,
            metadata={
                "ticker": article.ticker,
                "title": article.title,
                "source": article.source,
                "url": article.url,
                "published_at": str(article.published_at),
                "chunk_index": i,
                "type": "news",
            },
            doc_id=f"{article.ticker}_{url_hash}_{i}",
        ))
    return docs


def stock_info_to_document(info: StockInfo) -> Document:
    content = (
        f"公司名稱: {info.name}\n"
        f"股票代號: {info.ticker}\n"
        f"產業: {info.sector} / {info.industry}\n"
        f"市值: {info.base_currency} {info.market_cap:,.0f}\n"
        f"現價: {info.base_currency} {info.current_price:,.2f} "
        f"(原始: {info.currency} {info.current_price_native:,.2f})\n"
        f"本益比: {info.pe_ratio}\n"
        f"每股盈餘: {info.eps}\n"
        f"殖利率: {info.dividend_yield}\n"
        f"52週高/低: {info.fifty_two_week_high:,.2f} / {info.fifty_two_week_low:,.2f}\n"
        f"公司描述: {clean_text(info.description)}"
    )
    return Document(
        content=content,
        metadata={"ticker": info.ticker, "type": "stock_info", "name": info.name},
        # Stock info doc_id is ticker-based; always overwrites stale data on re-ingest
        doc_id=f"info_{info.ticker}",
    )


def prepare_rag_documents(
    articles: list[NewsArticle],
    stock_infos: list[StockInfo],
    chunk_size: int = 512,
    overlap: int = 64,
) -> list[Document]:
    docs: list[Document] = []
    for info in stock_infos:
        docs.append(stock_info_to_document(info))
    for article in articles:
        docs.extend(article_to_documents(article, chunk_size, overlap))
    return docs
