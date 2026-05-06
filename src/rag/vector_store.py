"""
ChromaDB vector store management.
Handles document ingestion, deduplication, and persistence.
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional

import chromadb
from chromadb.config import Settings as ChromaSettings

from config.settings import settings
from src.data.preprocessor import Document
from src.rag.embedder import embed_texts
from src.utils.logger import logger

_client: chromadb.PersistentClient | None = None
_collection: chromadb.Collection | None = None

COLLECTION_NAME = "finsage_docs"


def get_client() -> chromadb.PersistentClient:
    global _client
    if _client is None:
        Path(settings.CHROMA_DB_PATH).mkdir(parents=True, exist_ok=True)
        _client = chromadb.PersistentClient(
            path=settings.CHROMA_DB_PATH,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
    return _client


def get_collection() -> chromadb.Collection:
    global _collection
    if _collection is None:
        client = get_client()
        _collection = client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )
        logger.info(f"ChromaDB collection '{COLLECTION_NAME}' ready. Count: {_collection.count()}")
    return _collection


def add_documents(documents: list[Document], batch_size: int = 64) -> int:
    if not documents:
        return 0
    collection = get_collection()

    # Ask ChromaDB which of these IDs already exist, then skip them.
    # doc_ids are stable (md5-based) so this correctly prevents duplicate ingestion
    # across Streamlit restarts.
    try:
        existing_ids = set(collection.get(ids=[d.doc_id for d in documents])["ids"])
    except Exception:
        existing_ids = set()  # on unexpected ChromaDB error, re-ingest all
    new_docs = [d for d in documents if d.doc_id not in existing_ids]
    if not new_docs:
        logger.info("All documents already exist in vector store.")
        return 0

    for i in range(0, len(new_docs), batch_size):
        batch = new_docs[i : i + batch_size]
        texts = [d.content for d in batch]
        embeddings = embed_texts(texts).tolist()
        collection.add(
            ids=[d.doc_id for d in batch],
            embeddings=embeddings,
            documents=texts,
            metadatas=[d.metadata for d in batch],
        )
    logger.info(f"Added {len(new_docs)} new documents to vector store.")
    return len(new_docs)


def query(
    query_text: str,
    n_results: int = None,
    ticker_filter: Optional[str] = None,
) -> list[dict]:
    from src.rag.embedder import embed_query
    n_results = n_results or settings.RAG_TOP_K
    collection = get_collection()

    query_embedding = embed_query(query_text).tolist()
    where = {"ticker": ticker_filter} if ticker_filter else None

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(n_results, collection.count() or 1),
        where=where,
        include=["documents", "metadatas", "distances"],
    )

    output = []
    for doc, meta, dist in zip(
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0],
    ):
        output.append({
            "content": doc,
            "metadata": meta,
            "score": 1 - dist,
        })
    return output


def delete_by_ticker(ticker: str) -> None:
    collection = get_collection()
    collection.delete(where={"ticker": ticker})
    logger.info(f"Deleted documents for ticker {ticker}")


def get_stats() -> dict:
    collection = get_collection()
    return {
        "total_documents": collection.count(),
        "collection_name": COLLECTION_NAME,
        "db_path": settings.CHROMA_DB_PATH,
    }
