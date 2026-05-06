"""
Technical analysis indicators using pandas-ta.
Computes common indicators and generates a human-readable summary for LLM input.
"""
from __future__ import annotations

from typing import Optional

import pandas as pd
import pandas_ta as ta


def compute_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Add technical indicators to a price DataFrame (must have OHLCV columns)."""
    df = df.copy()
    df.columns = [c.lower() for c in df.columns]

    # Moving Averages
    df.ta.sma(length=20, append=True)
    df.ta.sma(length=60, append=True)
    df.ta.ema(length=12, append=True)
    df.ta.ema(length=26, append=True)

    # Momentum
    df.ta.rsi(length=14, append=True)
    df.ta.macd(fast=12, slow=26, signal=9, append=True)
    df.ta.stoch(append=True)

    # Volatility
    df.ta.bbands(length=20, std=2, append=True)
    df.ta.atr(length=14, append=True)

    # Volume
    df.ta.obv(append=True)
    df.ta.vwap(append=True)

    # Normalize all columns to lowercase (pandas-ta appends uppercase names)
    df.columns = [c.lower() for c in df.columns]
    return df


def get_signal(df: pd.DataFrame) -> dict:
    """Derive buy/sell/hold signals from latest indicator values."""
    latest = df.iloc[-1]
    signals: dict[str, str] = {}

    # RSI signal
    rsi_col = next((c for c in df.columns if c.startswith("rsi_")), None)
    if rsi_col:
        rsi = latest[rsi_col]
        if rsi < 30:
            signals["RSI"] = f"超賣 ({rsi:.1f}) → 潛在買入機會"
        elif rsi > 70:
            signals["RSI"] = f"超買 ({rsi:.1f}) → 潛在賣出壓力"
        else:
            signals["RSI"] = f"中性 ({rsi:.1f})"

    # MACD signal
    # pandas-ta column names (after lower()): macd_12_26_9 / macds_12_26_9 / macdh_12_26_9
    # startswith("macd_") selects only the main line; macds_/macdh_ have different prefixes.
    macd_col = next((c for c in df.columns if c.startswith("macd_") and not "signal" in c and not "hist" in c), None)
    macds_col = next((c for c in df.columns if "macds_" in c), None)
    if macd_col and macds_col:
        macd_val = latest[macd_col]
        signal_val = latest[macds_col]
        if macd_val > signal_val:
            signals["MACD"] = f"黃金交叉（多頭）MACD={macd_val:.3f} > Signal={signal_val:.3f}"
        else:
            signals["MACD"] = f"死亡交叉（空頭）MACD={macd_val:.3f} < Signal={signal_val:.3f}"

    # SMA trend
    sma20_col = next((c for c in df.columns if "sma_20" in c), None)
    sma60_col = next((c for c in df.columns if "sma_60" in c), None)
    if sma20_col and sma60_col:
        sma20 = latest[sma20_col]
        sma60 = latest[sma60_col]
        close = latest.get("close", latest.get("Close", 0))
        price_vs_ma = "價格在均線之上（多頭）" if close > sma20 else "價格在均線之下（空頭）"
        ma_trend = "短均線 > 長均線（多頭排列）" if sma20 > sma60 else "短均線 < 長均線（空頭排列）"
        signals["SMA"] = f"{price_vs_ma} | {ma_trend} | SMA20={sma20:.2f} SMA60={sma60:.2f}"

    # Bollinger Bands
    bbu_col = next((c for c in df.columns if "bbu_" in c), None)
    bbl_col = next((c for c in df.columns if "bbl_" in c), None)
    if bbu_col and bbl_col:
        upper = latest[bbu_col]
        lower = latest[bbl_col]
        close = latest.get("close", latest.get("Close", 0))
        bandwidth = (upper - lower) / ((upper + lower) / 2) * 100
        if close > upper:
            bb_signal = f"突破上軌（超買警示）"
        elif close < lower:
            bb_signal = f"跌破下軌（超賣信號）"
        else:
            bb_signal = f"在布林通道內 (帶寬 {bandwidth:.1f}%)"
        signals["BBands"] = bb_signal

    return signals


def compute_technical_summary(df: pd.DataFrame) -> str:
    try:
        df_with_indicators = compute_indicators(df)
    except Exception as e:
        return f"技術指標計算失敗：{e}"

    signals = get_signal(df_with_indicators)
    latest = df_with_indicators.iloc[-1]
    close = latest.get("close", latest.get("Close", 0))
    prev_close = df_with_indicators.iloc[-2].get("close", df_with_indicators.iloc[-2].get("Close", 0))
    day_change = (close - prev_close) / prev_close * 100 if prev_close else 0

    period_returns = {
        "5日": (close / df_with_indicators.iloc[-6]["close"] - 1) * 100 if len(df_with_indicators) >= 6 else None,
        "20日": (close / df_with_indicators.iloc[-21]["close"] - 1) * 100 if len(df_with_indicators) >= 21 else None,
        "60日": (close / df_with_indicators.iloc[-61]["close"] - 1) * 100 if len(df_with_indicators) >= 61 else None,
    }

    lines = [f"現價: {close:.2f} (日變動: {day_change:+.2f}%)"]
    for period, ret in period_returns.items():
        if ret is not None:
            lines.append(f"{period}報酬: {ret:+.2f}%")

    for name, signal in signals.items():
        lines.append(f"{name}: {signal}")

    return "\n".join(lines)


def compute_technical_summary_compact(df: pd.DataFrame) -> str:
    """Single-line technical summary for compressed LLM input (~80 chars vs ~480 chars).

    Format: 價格X(日+Y%) 5日+Z% | RSI:N(訊號) MACD:方向 SMA:排列 BB:狀態
    """
    try:
        df_ind = compute_indicators(df)
    except Exception as e:
        return f"技術指標計算失敗：{e}"

    signals = get_signal(df_ind)
    latest = df_ind.iloc[-1]
    close = latest.get("close", latest.get("Close", 0))
    prev_close = df_ind.iloc[-2].get("close", df_ind.iloc[-2].get("Close", 0))
    day_chg = (close - prev_close) / prev_close * 100 if prev_close else 0
    ret5 = (close / df_ind.iloc[-6]["close"] - 1) * 100 if len(df_ind) >= 6 else None

    # Condense each signal to a short token
    rsi_raw = signals.get("RSI", "")
    rsi_short = rsi_raw.split("(")[0].strip() if rsi_raw else "—"  # e.g. "超賣" / "中性"
    macd_raw = signals.get("MACD", "")
    macd_short = "多頭" if "黃金" in macd_raw else ("空頭" if "死亡" in macd_raw else "—")
    sma_raw = signals.get("SMA", "")
    sma_short = "多排" if "多頭排列" in sma_raw else ("空排" if "空頭排列" in sma_raw else "—")
    bb_raw = signals.get("BBands", "")
    bb_short = "超買" if "超買" in bb_raw else ("超賣" if "超賣" in bb_raw else "通道內")

    ret5_str = f" 5日{ret5:+.1f}%" if ret5 is not None else ""
    return (
        f"價格{close:.2f}(日{day_chg:+.1f}%){ret5_str} | "
        f"RSI:{rsi_short} MACD:{macd_short} SMA:{sma_short} BB:{bb_short}"
    )


def get_support_resistance(df: pd.DataFrame, window: int = 20) -> dict:
    """Simple support/resistance using rolling min/max."""
    close = df["Close"] if "Close" in df.columns else df["close"]
    support = close.rolling(window).min().iloc[-1]
    resistance = close.rolling(window).max().iloc[-1]
    current = close.iloc[-1]
    return {
        "support": round(support, 2),
        "resistance": round(resistance, 2),
        "current": round(current, 2),
        "dist_to_resistance_pct": round((resistance - current) / current * 100, 2),
        "dist_to_support_pct": round((current - support) / current * 100, 2),
    }
