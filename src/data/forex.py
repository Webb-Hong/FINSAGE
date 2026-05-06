"""
Exchange rate fetching and currency conversion.
Uses the free Frankfurter API (https://api.frankfurter.app) — no key required.
Taiwan Dollar (TWD) is not supported by Frankfurter; we bridge via USD.
"""
import time
from functools import lru_cache
from typing import Optional

import requests

from src.utils.logger import logger

_CACHE: dict[str, tuple[float, float]] = {}  # symbol -> (rate_to_TWD, timestamp)
_CACHE_TTL = 3600  # 1 hour


KNOWN_CURRENCIES: dict[str, str] = {
    "USD": "US Dollar",
    "EUR": "Euro",
    "JPY": "Japanese Yen",
    "GBP": "British Pound",
    "HKD": "Hong Kong Dollar",
    "CNY": "Chinese Yuan",
    "KRW": "Korean Won",
    "TWD": "Taiwan Dollar",
    "AUD": "Australian Dollar",
    "CAD": "Canadian Dollar",
    "SGD": "Singapore Dollar",
}

STOCK_CURRENCY_MAP: dict[str, str] = {
    # Taiwan stocks (suffix .TW or .TWO)
    ".TW": "TWD",
    ".TWO": "TWD",
    # US stocks (no suffix or .US)
    "": "USD",
    # HK stocks
    ".HK": "HKD",
    # Japan stocks
    ".T": "JPY",
    # UK stocks
    ".L": "GBP",
    # Australia
    ".AX": "AUD",
}


def _detect_currency(ticker: str) -> str:
    """Infer the native currency from a ticker's suffix (.TW→TWD, .HK→HKD, else USD)."""
    for suffix, currency in STOCK_CURRENCY_MAP.items():
        if ticker.endswith(suffix) and suffix != "":
            return currency
    return "USD"


def _fetch_usd_to_twd() -> float:
    try:
        resp = requests.get("https://api.frankfurter.app/latest?from=USD&to=TWD", timeout=5)
        resp.raise_for_status()
        return resp.json()["rates"]["TWD"]
    except Exception as e:
        logger.warning(f"TWD fetch failed, using fallback rate 32.0: {e}")
        return 32.0


def get_rate_to_base(from_currency: str, base_currency: str = "TWD") -> float:
    """Return how many base_currency units equal 1 from_currency unit."""
    if from_currency == base_currency:
        return 1.0

    cache_key = f"{from_currency}_{base_currency}"
    now = time.time()
    if cache_key in _CACHE:
        rate, ts = _CACHE[cache_key]
        if now - ts < _CACHE_TTL:
            return rate

    rate = _fetch_rate(from_currency, base_currency)
    _CACHE[cache_key] = (rate, now)
    return rate


def _fetch_rate(from_currency: str, to_currency: str) -> float:
    # Frankfurter doesn't support TWD directly — bridge via USD
    if to_currency == "TWD":
        usd_to_twd = _fetch_usd_to_twd()
        if from_currency == "USD":
            return usd_to_twd
        try:
            resp = requests.get(
                f"https://api.frankfurter.app/latest?from={from_currency}&to=USD", timeout=5
            )
            resp.raise_for_status()
            usd_rate = resp.json()["rates"]["USD"]
            return usd_rate * usd_to_twd
        except Exception as e:
            logger.warning(f"Forex fetch failed for {from_currency}→TWD: {e}")
            return 1.0

    try:
        resp = requests.get(
            f"https://api.frankfurter.app/latest?from={from_currency}&to={to_currency}",
            timeout=5,
        )
        resp.raise_for_status()
        return resp.json()["rates"][to_currency]
    except Exception as e:
        logger.warning(f"Forex fetch failed {from_currency}→{to_currency}: {e}")
        return 1.0


def convert(amount: float, from_currency: str, to_currency: str = "TWD") -> float:
    """Convert an amount from one currency to another using the cached exchange rate."""
    if from_currency == to_currency:
        return amount
    return amount * get_rate_to_base(from_currency, to_currency)


def get_all_rates(base_currency: str = "TWD") -> dict[str, float]:
    """Fetch rates for all common currencies relative to base_currency."""
    rates: dict[str, float] = {}
    for currency in KNOWN_CURRENCIES:
        rates[currency] = get_rate_to_base(currency, base_currency)
    return rates


def detect_and_convert(ticker: str, price: float, to_currency: str = "TWD") -> tuple[float, str]:
    """Given a ticker and its native price, return (converted_price, original_currency)."""
    original_currency = _detect_currency(ticker)
    converted = convert(price, original_currency, to_currency)
    return converted, original_currency
