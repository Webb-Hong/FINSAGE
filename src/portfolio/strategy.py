"""
Trading strategy recommendations integrating technical signals,
sentiment scores, and LLM analysis output.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import pandas as pd

from src.analysis.sentiment import SentimentScore
from src.analysis.technical import get_signal, compute_indicators, get_support_resistance


@dataclass
class StrategyRecommendation:
    ticker: str
    action: str              # "強力買入" / "買入" / "中立" / "賣出" / "強力賣出"
    confidence: float        # 0.0 ~ 1.0
    score: float             # composite score -1.0 ~ +1.0
    reasoning: list[str]
    entry_zone: Optional[tuple[float, float]] = None
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None


ACTION_LABELS = {
    (0.6, 1.0): "強力買入",
    (0.2, 0.6): "買入",
    (-0.2, 0.2): "中立",
    (-0.6, -0.2): "賣出",
    (-1.0, -0.6): "強力賣出",
}


def _score_to_action(score: float) -> str:
    for (low, high), label in ACTION_LABELS.items():
        if low <= score <= high:
            return label
    return "中立"


def generate_recommendation(
    ticker: str,
    price_df: pd.DataFrame,
    sentiment: SentimentScore,
    llm_rating: Optional[str] = None,
) -> StrategyRecommendation:
    reasoning: list[str] = []
    scores: list[float] = []

    # Technical signals
    try:
        df_ind = compute_indicators(price_df)
        tech_signals = get_signal(df_ind)
        sr = get_support_resistance(price_df)

        for name, signal_text in tech_signals.items():
            text_lower = signal_text.lower()
            if any(w in text_lower for w in ["超賣", "黃金交叉", "多頭", "買入"]):
                scores.append(0.5)
                reasoning.append(f"[技術] {name}: {signal_text}")
            elif any(w in text_lower for w in ["超買", "死亡交叉", "空頭", "賣出"]):
                scores.append(-0.5)
                reasoning.append(f"[技術] {name}: {signal_text}")
            else:
                scores.append(0.0)

        current = sr["current"]
        if sr["dist_to_support_pct"] < 3:
            scores.append(0.3)
            reasoning.append(f"[技術] 接近支撐位 {sr['support']:.2f}，下行空間有限")
        if sr["dist_to_resistance_pct"] < 3:
            scores.append(-0.3)
            reasoning.append(f"[技術] 接近壓力位 {sr['resistance']:.2f}，上行受阻")

        entry_zone = (sr["support"] * 1.01, current * 1.005)
        stop_loss = sr["support"] * 0.97
        take_profit = sr["resistance"] * 0.98

    except Exception as e:
        entry_zone = stop_loss = take_profit = None
        reasoning.append(f"[技術] 指標計算失敗: {e}")

    # Sentiment
    scores.append(sentiment.score * 0.5)
    sentiment_label = "正面" if sentiment.score > 0.1 else ("負面" if sentiment.score < -0.1 else "中性")
    reasoning.append(
        f"[情緒] 新聞情緒{sentiment_label} (分數 {sentiment.score:+.2f}, "
        f"分析 {sentiment.article_count} 篇新聞)"
    )

    # LLM rating
    if llm_rating:
        llm_map = {"強力買入": 1.0, "買入": 0.5, "中立": 0.0, "賣出": -0.5, "強力賣出": -1.0}
        for key, val in llm_map.items():
            if key in llm_rating:
                scores.append(val * 0.3)
                reasoning.append(f"[LLM] 模型評級: {key}")
                break

    composite = sum(scores) / len(scores) if scores else 0.0
    composite = max(-1.0, min(1.0, composite))
    confidence = min(1.0, abs(composite) * 1.5)
    action = _score_to_action(composite)

    return StrategyRecommendation(
        ticker=ticker,
        action=action,
        confidence=round(confidence, 3),
        score=round(composite, 3),
        reasoning=reasoning,
        entry_zone=entry_zone,
        stop_loss=round(stop_loss, 2) if stop_loss else None,
        take_profit=round(take_profit, 2) if take_profit else None,
    )


def portfolio_rebalance_signals(
    current_weights: dict[str, float],
    target_weights: dict[str, float],
    threshold: float = 0.05,
) -> list[dict]:
    """Flag positions that have drifted more than `threshold` from target."""
    signals = []
    all_tickers = set(current_weights) | set(target_weights)
    for ticker in all_tickers:
        current = current_weights.get(ticker, 0.0)
        target = target_weights.get(ticker, 0.0)
        drift = current - target
        if abs(drift) >= threshold:
            signals.append({
                "ticker": ticker,
                "current_weight": round(current, 4),
                "target_weight": round(target, 4),
                "drift": round(drift, 4),
                "action": "減持" if drift > 0 else "增持",
            })
    return sorted(signals, key=lambda x: abs(x["drift"]), reverse=True)
