"""
Backtesting engine — pure pandas vectorized implementation.
Supports commission rates and slippage to produce realistic performance estimates.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

import numpy as np
import pandas as pd

from src.data.stock_fetcher import fetch_price_history
from src.utils.logger import logger


@dataclass
class BacktestResult:
    ticker: str
    strategy_name: str
    period: str
    base_currency: str
    total_return: float
    annualized_return: float
    max_drawdown: float
    sharpe_ratio: float
    win_rate: float
    num_trades: int
    equity_curve: pd.Series
    trades: pd.DataFrame = field(default_factory=pd.DataFrame)
    commission_rate: float = 0.0
    slippage_bps: float = 0.0
    total_cost_pct: float = 0.0   # cumulative cost drag as % of initial capital


def _calc_sharpe(returns: pd.Series, risk_free: float = 0.02) -> float:
    excess = returns - risk_free / 252
    if excess.std() == 0:
        return 0.0
    return float(excess.mean() / excess.std() * np.sqrt(252))


def _calc_max_drawdown(equity: pd.Series) -> float:
    roll_max = equity.cummax()
    drawdown = (equity - roll_max) / roll_max
    return float(drawdown.min())


def _calc_annualized_return(total_return: float, n_days: int) -> float:
    if n_days <= 0:
        return 0.0
    return (1 + total_return) ** (252 / n_days) - 1


# ── Strategy signal generators ────────────────────────────────────────────────

def sma_crossover_signals(close: pd.Series, fast: int = 20, slow: int = 60) -> pd.Series:
    sma_fast = close.rolling(fast).mean()
    sma_slow = close.rolling(slow).mean()
    signal = pd.Series(0, index=close.index)
    signal[sma_fast > sma_slow] = 1
    signal[sma_fast <= sma_slow] = -1
    return signal


def rsi_signals(close: pd.Series, period: int = 14, oversold: int = 30, overbought: int = 70) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0).rolling(period).mean()
    loss = (-delta.clip(upper=0)).rolling(period).mean()
    rs = gain / (loss + 1e-10)
    rsi = 100 - 100 / (1 + rs)

    signal = pd.Series(0, index=close.index)
    signal[rsi < oversold] = 1
    signal[rsi > overbought] = -1
    return signal


def macd_signals(close: pd.Series, fast: int = 12, slow: int = 26, signal_period: int = 9) -> pd.Series:
    ema_fast = close.ewm(span=fast, adjust=False).mean()
    ema_slow = close.ewm(span=slow, adjust=False).mean()
    macd_line = ema_fast - ema_slow
    signal_line = macd_line.ewm(span=signal_period, adjust=False).mean()
    histogram = macd_line - signal_line

    signal = pd.Series(0, index=close.index)
    signal[histogram > 0] = 1
    signal[histogram <= 0] = -1
    return signal


def bollinger_signals(close: pd.Series, period: int = 20, std: float = 2.0) -> pd.Series:
    sma = close.rolling(period).mean()
    std_val = close.rolling(period).std()
    upper = sma + std * std_val
    lower = sma - std * std_val

    signal = pd.Series(0, index=close.index)
    signal[close < lower] = 1
    signal[close > upper] = -1
    return signal


STRATEGY_MAP = {
    "sma_crossover": sma_crossover_signals,
    "rsi": rsi_signals,
    "macd": macd_signals,
    "bollinger": bollinger_signals,
}

STRATEGY_NAMES = {
    "sma_crossover": "SMA 雙均線交叉",
    "rsi": "RSI 超買超賣",
    "macd": "MACD 動能策略",
    "bollinger": "布林通道策略",
}


# ── Core backtest engine ───────────────────────────────────────────────────────

def _pandas_backtest(
    close: pd.Series,
    signals: pd.Series,
    initial_capital: float = 100.0,
    commission_rate: float = 0.0,
    slippage_bps: float = 0.0,
) -> tuple[pd.Series, pd.DataFrame, float]:
    """Vectorized position simulation. Returns (equity, trades_df, total_cost_pct).

    Transaction cost model:
      - Each position change (buy OR sell) incurs:
          cost = commission_rate + slippage_bps / 10_000
      - Cost is applied as a daily drag on the equity curve.
    """
    position = signals.shift(1).fillna(0).clip(0, 1)
    daily_returns = close.pct_change().fillna(0)

    # One-way cost per trade leg (buy or sell)
    cost_per_leg = commission_rate + slippage_bps / 10_000
    position_changes = position.diff().abs().fillna(0)
    cost_drag = position_changes * cost_per_leg

    strategy_returns = position * daily_returns - cost_drag
    equity = initial_capital * (1 + strategy_returns).cumprod()
    total_cost_pct = float(cost_drag.sum())

    # Trade log (uses unadjusted prices for readability; PnL is net of cost)
    trades = []
    in_position = False
    entry_price = 0.0
    entry_date = None
    half_cost = cost_per_leg  # applied once on entry and once on exit

    for date, sig in signals.items():
        price = close.loc[date]
        if sig == 1 and not in_position:
            in_position = True
            entry_price = price * (1 + half_cost)   # effective buy price
            entry_date = date
        elif sig != 1 and in_position:
            exit_price_eff = price * (1 - half_cost)  # effective sell price
            pnl = (exit_price_eff - entry_price) / entry_price
            trades.append({
                "entry": entry_date,
                "exit": date,
                "entry_price": round(entry_price, 4),
                "exit_price": round(exit_price_eff, 4),
                "return": round(pnl, 4),
            })
            in_position = False

    trades_df = pd.DataFrame(trades) if trades else pd.DataFrame(
        columns=["entry", "exit", "entry_price", "exit_price", "return"]
    )
    return equity, trades_df, total_cost_pct


def run_backtest(
    ticker: str,
    strategy: str = "sma_crossover",
    period: str = "2y",
    base_currency: str = "TWD",
    initial_capital: float = 100_000.0,
    commission_rate: float = 0.0,
    slippage_bps: float = 0.0,
    **strategy_kwargs,
) -> BacktestResult:
    logger.info(f"Backtesting {ticker} | {strategy} | period={period} | "
                f"commission={commission_rate:.4f} | slippage={slippage_bps}bps")

    history = fetch_price_history(ticker, period=period, base_currency=base_currency)
    close = history.df["Close"].dropna()

    if strategy not in STRATEGY_MAP:
        raise ValueError(f"Unknown strategy: {strategy}. Options: {list(STRATEGY_MAP)}")

    signals = STRATEGY_MAP[strategy](close, **strategy_kwargs)
    equity, trades_df, total_cost_pct = _pandas_backtest(
        close, signals, initial_capital, commission_rate, slippage_bps
    )

    total_return = float((equity.iloc[-1] - equity.iloc[0]) / equity.iloc[0])
    n_days = len(equity)
    ann_return = _calc_annualized_return(total_return, n_days)
    daily_rets = equity.pct_change().dropna()
    sharpe = _calc_sharpe(daily_rets)
    max_dd = _calc_max_drawdown(equity)
    win_rate = float((trades_df["return"] > 0).mean()) if len(trades_df) > 0 else 0.0

    return BacktestResult(
        ticker=ticker,
        strategy_name=STRATEGY_NAMES.get(strategy, strategy),
        period=period,
        base_currency=base_currency,
        total_return=round(total_return, 4),
        annualized_return=round(ann_return, 4),
        max_drawdown=round(max_dd, 4),
        sharpe_ratio=round(sharpe, 4),
        win_rate=round(win_rate, 4),
        num_trades=len(trades_df),
        equity_curve=equity,
        trades=trades_df,
        commission_rate=commission_rate,
        slippage_bps=slippage_bps,
        total_cost_pct=round(total_cost_pct, 4),
    )


@dataclass
class PortfolioBacktestResult:
    strategy_name: str
    period: str
    base_currency: str
    tickers: list[str]
    weights: dict[str, float]
    total_return: float
    annualized_return: float
    max_drawdown: float
    sharpe_ratio: float
    equity_curve: pd.Series
    per_stock: dict = field(default_factory=dict)


def run_portfolio_backtest(
    weights: dict[str, float],
    strategy: str = "sma_crossover",
    period: str = "2y",
    base_currency: str = "TWD",
    initial_capital: float = 100_000.0,
    commission_rate: float = 0.0,
    slippage_bps: float = 0.0,
    **strategy_kwargs,
) -> PortfolioBacktestResult:
    """Backtest a strategy applied to each stock, combined by portfolio weights."""
    total_w = sum(weights.values())
    if total_w == 0:
        raise ValueError("Weights sum to zero.")
    norm_weights = {t: w / total_w for t, w in weights.items()}

    if strategy not in STRATEGY_MAP:
        raise ValueError(f"Unknown strategy: {strategy}. Options: {list(STRATEGY_MAP)}")

    all_daily_returns: dict[str, pd.Series] = {}
    per_stock: dict[str, BacktestResult] = {}

    for ticker, weight in norm_weights.items():
        try:
            history = fetch_price_history(ticker, period=period, base_currency=base_currency)
            close = history.df["Close"].dropna()
            signals = STRATEGY_MAP[strategy](close, **strategy_kwargs)
            equity, trades, cost_pct = _pandas_backtest(
                close, signals, initial_capital=100.0,
                commission_rate=commission_rate, slippage_bps=slippage_bps,
            )
            position = signals.shift(1).fillna(0).clip(0, 1)
            cost_per_leg = commission_rate + slippage_bps / 10_000
            cost_drag = position.diff().abs().fillna(0) * cost_per_leg
            all_daily_returns[ticker] = position * close.pct_change().fillna(0) - cost_drag

            total_ret = float((equity.iloc[-1] - equity.iloc[0]) / equity.iloc[0])
            n = len(equity)
            per_stock[ticker] = BacktestResult(
                ticker=ticker,
                strategy_name=STRATEGY_NAMES.get(strategy, strategy),
                period=period,
                base_currency=base_currency,
                total_return=round(total_ret, 4),
                annualized_return=round(_calc_annualized_return(total_ret, n), 4),
                max_drawdown=round(_calc_max_drawdown(equity), 4),
                sharpe_ratio=round(_calc_sharpe(equity.pct_change().dropna()), 4),
                win_rate=round(float((trades["return"] > 0).mean()) if len(trades) > 0 else 0.0, 4),
                num_trades=len(trades),
                equity_curve=equity,
                trades=trades,
                commission_rate=commission_rate,
                slippage_bps=slippage_bps,
                total_cost_pct=round(cost_pct, 4),
            )
        except Exception as e:
            logger.warning(f"Portfolio component {ticker} failed: {e}")

    if not all_daily_returns:
        raise ValueError("All component backtests failed.")

    df = pd.DataFrame(all_daily_returns).dropna()
    valid = [t for t in norm_weights if t in df.columns]
    if not valid:
        raise ValueError("No valid backtest results to combine.")

    valid_sum = sum(norm_weights[t] for t in valid)
    portfolio_daily = sum((norm_weights[t] / valid_sum) * df[t] for t in valid)
    portfolio_equity = initial_capital * (1 + portfolio_daily).cumprod()
    total_ret = float((portfolio_equity.iloc[-1] - initial_capital) / initial_capital)
    n_days = len(portfolio_equity)

    return PortfolioBacktestResult(
        strategy_name=STRATEGY_NAMES.get(strategy, strategy),
        period=period,
        base_currency=base_currency,
        tickers=valid,
        weights={t: norm_weights[t] / valid_sum for t in valid},
        total_return=round(total_ret, 4),
        annualized_return=round(_calc_annualized_return(total_ret, n_days), 4),
        max_drawdown=round(_calc_max_drawdown(portfolio_equity), 4),
        sharpe_ratio=round(_calc_sharpe(portfolio_equity.pct_change().dropna()), 4),
        equity_curve=portfolio_equity,
        per_stock=per_stock,
    )


def compare_portfolio_strategies(
    weights: dict[str, float],
    period: str = "2y",
    base_currency: str = "TWD",
    commission_rate: float = 0.0,
    slippage_bps: float = 0.0,
) -> pd.DataFrame:
    rows = []
    for strategy in STRATEGY_MAP:
        try:
            r = run_portfolio_backtest(
                weights, strategy=strategy, period=period, base_currency=base_currency,
                commission_rate=commission_rate, slippage_bps=slippage_bps,
            )
            rows.append({
                "策略": r.strategy_name,
                "總報酬": f"{r.total_return * 100:.2f}%",
                "年化報酬": f"{r.annualized_return * 100:.2f}%",
                "夏普比率": f"{r.sharpe_ratio:.3f}",
                "最大回撤": f"{r.max_drawdown * 100:.2f}%",
            })
        except Exception as e:
            logger.warning(f"Portfolio strategy {strategy} comparison failed: {e}")
    return pd.DataFrame(rows)


def compare_strategies(
    ticker: str,
    period: str = "2y",
    base_currency: str = "TWD",
    commission_rate: float = 0.0,
    slippage_bps: float = 0.0,
) -> pd.DataFrame:
    rows = []
    for strategy in STRATEGY_MAP:
        try:
            r = run_backtest(
                ticker, strategy=strategy, period=period, base_currency=base_currency,
                commission_rate=commission_rate, slippage_bps=slippage_bps,
            )
            rows.append({
                "策略": r.strategy_name,
                "總報酬": f"{r.total_return * 100:.2f}%",
                "年化報酬": f"{r.annualized_return * 100:.2f}%",
                "夏普比率": f"{r.sharpe_ratio:.3f}",
                "最大回撤": f"{r.max_drawdown * 100:.2f}%",
                "勝率": f"{r.win_rate * 100:.1f}%",
                "交易次數": r.num_trades,
                "總成本": f"{r.total_cost_pct * 100:.2f}%",
            })
        except Exception as e:
            logger.warning(f"Strategy {strategy} failed for {ticker}: {e}")
    return pd.DataFrame(rows)
