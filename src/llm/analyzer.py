"""
High-level analysis interface: ties together RAG + LLM to produce analysis reports.
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Iterator, Optional

from src.analysis.technical import compute_technical_summary, compute_technical_summary_compact
from src.data.stock_fetcher import fetch_price_history, fetch_stock_info
from src.llm.model_manager import model_manager
from src.llm.prompts import (
    model_comparison_prompt,
    portfolio_analysis_prompt,
    stock_analysis_prompt,
    trading_strategy_prompt,
)
from src.rag.retriever import ingest_ticker, retrieve, retrieve_compressed
from src.utils.logger import logger

_ingest_cache: dict[str, float] = {}
_INGEST_TTL = 3600  # 同一 ticker 1 小時內不重複爬取


def _ingest_if_needed(ticker: str, max_articles: int) -> None:
    now = time.time()
    if now - _ingest_cache.get(ticker, 0) < _INGEST_TTL:
        logger.info(f"Skipping ingest for {ticker} (TTL cache hit)")
        return
    ingest_ticker(ticker, max_articles=max_articles)
    _ingest_cache[ticker] = now


@dataclass
class AnalysisResult:
    ticker: str
    model_mode: str
    report: str
    context_chunks: list[dict]
    technical_summary: str


def analyze_stock(
    ticker: str,
    model_mode: str = None,
    max_articles: int = 10,
    stream: bool = False,
) -> AnalysisResult | tuple[Iterator[str], list[dict], str]:
    """Full analysis pipeline: RAG ingest → technical summary → LLM report.

    If stream=True, returns (token_iterator, chunks, tech_summary) for live display.
    """
    logger.info(f"Starting analysis for {ticker} | mode={model_mode or 'default'}")

    model_manager.load(model_mode)

    _ingest_if_needed(ticker, max_articles=max_articles)

    try:
        stock_info = fetch_stock_info(ticker)
        stock_name = stock_info.name
        base_currency = stock_info.base_currency
    except Exception:
        stock_name = ticker
        base_currency = "TWD"

    try:
        history = fetch_price_history(ticker)
        tech_summary = compute_technical_summary_compact(history.df)
    except Exception as e:
        logger.warning(f"Technical analysis failed for {ticker}: {e}")
        tech_summary = "技術指標計算失敗"

    context = retrieve_compressed(f"{ticker} {stock_name} 投資分析", ticker=ticker)

    prompt = stock_analysis_prompt(
        ticker=ticker,
        stock_name=stock_name,
        context=context.context_text,
        technical_summary=tech_summary,
        base_currency=base_currency,
    )

    if stream:
        return model_manager.generate_stream(prompt), context.chunks, tech_summary

    report = model_manager.generate(prompt)
    return AnalysisResult(
        ticker=ticker,
        model_mode=model_manager.active_mode,
        report=report,
        context_chunks=context.chunks,
        technical_summary=tech_summary,
    )


def analyze_portfolio(
    tickers: list[str],
    weights: dict[str, float],
    metrics: dict,
    model_mode: str = None,
    stream: bool = False,
) -> str | Iterator[str]:
    """Ingest all tickers, combine RAG context, then generate portfolio analysis."""
    model_manager.load(model_mode)

    all_context = []
    for ticker in tickers:
        _ingest_if_needed(ticker, max_articles=5)
        ctx = retrieve_compressed(f"{ticker} 投資分析", ticker=ticker, n_results=3)
        all_context.append(ctx.context_text)

    combined_context = "\n\n---\n\n".join(all_context)

    prompt = portfolio_analysis_prompt(
        tickers=tickers,
        weights=weights,
        metrics=metrics,
        context=combined_context,
    )
    if stream:
        return model_manager.generate_stream(prompt)
    return model_manager.generate(prompt)


def analyze_strategy(
    ticker: str,
    strategy_name: str,
    backtest_results: dict,
    model_mode: str = None,
    stream: bool = False,
) -> str | Iterator[str]:
    """Retrieve RAG context and generate an LLM evaluation for a backtest result."""
    model_manager.load(model_mode)
    context = retrieve_compressed(f"{ticker} 交易策略分析", ticker=ticker, n_results=3)
    prompt = trading_strategy_prompt(
        ticker=ticker,
        strategy_name=strategy_name,
        backtest_results=backtest_results,
        context=context.context_text,
    )
    if stream:
        return model_manager.generate_stream(prompt)
    return model_manager.generate(prompt)


def compare_models(question: str, modes: list[str] = None) -> dict[str, str]:
    """Run the same question through the specified models and return all responses."""
    if modes is None:
        modes = ["base", "base_3b"]
    results: dict[str, str] = {}
    for mode in modes:
        try:
            model_manager.load(mode)
            prompt = model_comparison_prompt(question)
            results[mode] = model_manager.generate(prompt)
        except FileNotFoundError as e:
            results[mode] = f"[模型未就緒] {e}"
        except Exception as e:
            logger.error(f"Model comparison failed for {mode}: {e}")
            results[mode] = f"[錯誤] {e}"
    return results
