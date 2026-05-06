"""
Portfolio optimization using PyPortfolioOpt.
Supports multiple strategies and handles multi-currency stocks (all converted to base currency).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np
import pandas as pd
from pypfopt import EfficientFrontier, expected_returns, risk_models
from pypfopt.discrete_allocation import DiscreteAllocation, get_latest_prices

from src.data.stock_fetcher import get_returns_matrix, fetch_price_history
from src.utils.logger import logger


OPTIMIZATION_METHODS = {
    "max_sharpe": "最大夏普比率",
    "min_volatility": "最小波動率",
    "max_return": "最大報酬（有限制）",
    "risk_parity": "風險平價",
    "equal_weight": "等權重",
}


@dataclass
class OptimizationResult:
    method: str
    weights: dict[str, float]           # ticker → weight
    expected_annual_return: float
    annual_volatility: float
    sharpe_ratio: float
    base_currency: str
    portfolio_value: Optional[float] = None
    discrete_allocation: Optional[dict] = None


def _equal_weight(tickers: list[str]) -> dict[str, float]:
    w = 1.0 / len(tickers)
    return {t: round(w, 6) for t in tickers}


def _risk_parity(returns: pd.DataFrame) -> dict[str, float]:
    cov = returns.cov() * 252
    inv_vol = 1.0 / np.sqrt(np.diag(cov.values))
    weights = inv_vol / inv_vol.sum()
    return {t: round(float(w), 6) for t, w in zip(returns.columns, weights)}


def optimize_portfolio(
    tickers: list[str],
    method: str = "max_sharpe",
    period: str = "2y",
    base_currency: str = "TWD",
    risk_free_rate: float = 0.02,
    portfolio_value: Optional[float] = None,
    weight_bounds: tuple = (0.0, 1.0),
) -> OptimizationResult:
    logger.info(f"Optimizing portfolio: {tickers} | method={method}")

    returns = get_returns_matrix(tickers, period=period, base_currency=base_currency)
    # Drop any ticker that has missing returns on any day; a full matrix is required
    # for the covariance estimator to be positive semi-definite.
    returns = returns.dropna(axis=1, how="any")
    valid_tickers = list(returns.columns)

    if len(valid_tickers) < 2:
        raise ValueError(f"Need at least 2 valid tickers. Got: {valid_tickers}")

    mu = expected_returns.mean_historical_return(returns, returns_data=True, frequency=252)
    S = risk_models.sample_cov(returns, returns_data=True, frequency=252)

    if method == "equal_weight":
        weights = _equal_weight(valid_tickers)
    elif method == "risk_parity":
        weights = _risk_parity(returns)
    else:
        ef = EfficientFrontier(mu, S, weight_bounds=weight_bounds)
        if method == "max_sharpe":
            ef.max_sharpe(risk_free_rate=risk_free_rate)
        elif method == "min_volatility":
            ef.min_volatility()
        elif method == "max_return":
            ef.efficient_return(target_return=float(mu.max()) * 0.9)
        else:
            raise ValueError(f"Unknown optimization method: {method}")
        weights = ef.clean_weights()

    weights_arr = np.array([weights[t] for t in valid_tickers])
    mu_arr = mu[valid_tickers].values
    cov_arr = S.loc[valid_tickers, valid_tickers].values

    exp_return = float(np.dot(weights_arr, mu_arr))
    volatility = float(np.sqrt(weights_arr @ cov_arr @ weights_arr))
    sharpe = (exp_return - risk_free_rate) / volatility if volatility > 0 else 0.0

    discrete = None
    if portfolio_value and portfolio_value > 0:
        try:
            latest_prices_dict = {}
            for ticker in valid_tickers:
                hist = fetch_price_history(ticker, period="5d", base_currency=base_currency)
                latest_prices_dict[ticker] = float(hist.df["Close"].iloc[-1])
            latest_prices = pd.Series(latest_prices_dict)
            da = DiscreteAllocation(weights, latest_prices, total_portfolio_value=portfolio_value)
            allocation, leftover = da.greedy_portfolio()
            discrete = {"allocation": allocation, "leftover": round(leftover, 2)}
        except Exception as e:
            logger.warning(f"Discrete allocation failed: {e}")

    return OptimizationResult(
        method=method,
        weights=dict(weights),
        expected_annual_return=round(exp_return, 4),
        annual_volatility=round(volatility, 4),
        sharpe_ratio=round(sharpe, 4),
        base_currency=base_currency,
        portfolio_value=portfolio_value,
        discrete_allocation=discrete,
    )


def efficient_frontier_data(
    tickers: list[str],
    period: str = "2y",
    base_currency: str = "TWD",
    n_points: int = 100,
) -> pd.DataFrame:
    """Generate efficient frontier curve data for visualization."""
    returns = get_returns_matrix(tickers, period=period, base_currency=base_currency)
    returns = returns.dropna(axis=1)
    mu = expected_returns.mean_historical_return(returns, returns_data=True, frequency=252)
    S = risk_models.sample_cov(returns, returns_data=True, frequency=252)

    points = []
    target_returns = np.linspace(float(mu.min()), float(mu.max()), n_points)
    for target in target_returns:
        try:
            ef = EfficientFrontier(mu, S, weight_bounds=(0, 1))
            ef.efficient_return(target_return=target)
            ret, vol, sharpe = ef.portfolio_performance(risk_free_rate=0.02)
            points.append({"return": ret, "volatility": vol, "sharpe": sharpe})
        except Exception:
            continue

    return pd.DataFrame(points)


def correlation_matrix(
    tickers: list[str],
    period: str = "1y",
    base_currency: str = "TWD",
) -> pd.DataFrame:
    returns = get_returns_matrix(tickers, period=period, base_currency=base_currency)
    return returns.corr().round(3)
