"""
Stock data fetching layer.
Handles Taiwan stocks (TWSE/OTC), US stocks, and any yfinance-supported market.
Applies forex conversion so all prices are reported in a unified base currency.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Optional

import pandas as pd
import yfinance as yf

from config.settings import settings
from src.data.forex import detect_and_convert, get_rate_to_base, _detect_currency
from src.utils.logger import logger


@dataclass
class StockInfo:
    ticker: str
    name: str
    sector: str
    industry: str
    market_cap: float          # in base currency
    currency: str              # original currency
    base_currency: str
    current_price: float       # in base currency
    current_price_native: float
    pe_ratio: Optional[float]
    eps: Optional[float]
    dividend_yield: Optional[float]
    fifty_two_week_high: float
    fifty_two_week_low: float
    description: str


@dataclass
class PriceHistory:
    ticker: str
    base_currency: str
    df: pd.DataFrame           # columns: Open, High, Low, Close, Volume (all in base currency)
    df_native: pd.DataFrame    # same but in original currency
    original_currency: str


def fetch_stock_info(ticker: str, base_currency: str = None) -> StockInfo:
    base_currency = base_currency or settings.BASE_CURRENCY
    logger.info(f"Fetching info for {ticker}")
    yf_ticker = yf.Ticker(ticker)
    info = yf_ticker.info

    original_currency = info.get("currency", _detect_currency(ticker))
    rate = get_rate_to_base(original_currency, base_currency)

    current_price_native = info.get("currentPrice") or info.get("regularMarketPrice") or 0.0
    current_price = current_price_native * rate

    market_cap_native = info.get("marketCap") or 0.0
    market_cap = market_cap_native * rate

    fifty_two_high_native = info.get("fiftyTwoWeekHigh") or 0.0
    fifty_two_low_native = info.get("fiftyTwoWeekLow") or 0.0

    return StockInfo(
        ticker=ticker,
        name=info.get("longName") or info.get("shortName") or ticker,
        sector=info.get("sector", "N/A"),
        industry=info.get("industry", "N/A"),
        market_cap=market_cap,
        currency=original_currency,
        base_currency=base_currency,
        current_price=current_price,
        current_price_native=current_price_native,
        pe_ratio=info.get("trailingPE"),
        eps=info.get("trailingEps"),
        dividend_yield=info.get("dividendYield"),
        fifty_two_week_high=fifty_two_high_native * rate,
        fifty_two_week_low=fifty_two_low_native * rate,
        description=info.get("longBusinessSummary", ""),
    )


def fetch_price_history(
    ticker: str,
    period: str = "1y",
    interval: str = "1d",
    base_currency: str = None,
) -> PriceHistory:
    base_currency = base_currency or settings.BASE_CURRENCY
    logger.info(f"Fetching price history for {ticker} | period={period}")

    df_native = yf.download(ticker, period=period, interval=interval, progress=False, auto_adjust=True)
    if df_native.empty:
        raise ValueError(f"No price data returned for {ticker}")

    if isinstance(df_native.columns, pd.MultiIndex):
        df_native.columns = df_native.columns.get_level_values(0)

    original_currency = _detect_currency(ticker)
    rate = get_rate_to_base(original_currency, base_currency)

    df_converted = df_native.copy()
    for col in ["Open", "High", "Low", "Close"]:
        if col in df_converted.columns:
            df_converted[col] = df_converted[col] * rate

    return PriceHistory(
        ticker=ticker,
        base_currency=base_currency,
        df=df_converted,
        df_native=df_native,
        original_currency=original_currency,
    )


def fetch_multiple_stocks(
    tickers: list[str],
    period: str = "1y",
    base_currency: str = None,
) -> dict[str, PriceHistory]:
    base_currency = base_currency or settings.BASE_CURRENCY
    results: dict[str, PriceHistory] = {}
    for ticker in tickers:
        try:
            results[ticker] = fetch_price_history(ticker, period=period, base_currency=base_currency)
        except Exception as e:
            logger.error(f"Failed to fetch {ticker}: {e}")
    return results


def get_returns_matrix(
    tickers: list[str],
    period: str = "1y",
    base_currency: str = None,
) -> pd.DataFrame:
    """Return a DataFrame of daily close-price returns for portfolio analysis."""
    base_currency = base_currency or settings.BASE_CURRENCY
    histories = fetch_multiple_stocks(tickers, period=period, base_currency=base_currency)
    closes = pd.DataFrame({
        ticker: hist.df["Close"]
        for ticker, hist in histories.items()
        if "Close" in hist.df.columns
    })
    return closes.pct_change().dropna()


def fetch_financials(ticker: str) -> dict:
    """Fetch quarterly/annual financials for fundamental analysis."""
    yf_ticker = yf.Ticker(ticker)
    result = {}
    try:
        result["income_statement"] = yf_ticker.financials.to_dict()
    except Exception:
        result["income_statement"] = {}
    try:
        result["balance_sheet"] = yf_ticker.balance_sheet.to_dict()
    except Exception:
        result["balance_sheet"] = {}
    try:
        result["cashflow"] = yf_ticker.cashflow.to_dict()
    except Exception:
        result["cashflow"] = {}
    return result
