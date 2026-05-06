"""
News sentiment scoring.
Uses a lightweight rule-based approach (keyword scoring) so it works without GPU.
For deeper sentiment, the LLM analyzer handles it via RAG.
"""
from __future__ import annotations

from dataclasses import dataclass

from src.data.news_scraper import NewsArticle

POSITIVE_KEYWORDS = {
    "zh": ["創新高", "強勁", "超越預期", "獲利", "成長", "上漲", "突破", "買入", "看漲", "利好", "增長", "盈利"],
    "en": ["beat", "exceed", "strong", "record", "growth", "upgrade", "buy", "bullish", "profit", "rally"],
}

NEGATIVE_KEYWORDS = {
    "zh": ["下跌", "虧損", "衰退", "警告", "降評", "賣出", "看空", "下修", "風險", "下滑", "損失", "砍單"],
    "en": ["miss", "weak", "decline", "loss", "downgrade", "sell", "bearish", "cut", "risk", "fall", "layoff"],
}


@dataclass
class SentimentScore:
    score: float          # -1.0 (very negative) to +1.0 (very positive)
    label: str            # "positive" / "neutral" / "negative"
    positive_hits: list[str]
    negative_hits: list[str]
    article_count: int


def score_text(text: str) -> float:
    text_lower = text.lower()
    pos = sum(1 for kw in POSITIVE_KEYWORDS["zh"] + POSITIVE_KEYWORDS["en"] if kw.lower() in text_lower)
    neg = sum(1 for kw in NEGATIVE_KEYWORDS["zh"] + NEGATIVE_KEYWORDS["en"] if kw.lower() in text_lower)
    total = pos + neg
    if total == 0:
        return 0.0
    return (pos - neg) / total


def analyze_news_sentiment(articles: list[NewsArticle]) -> SentimentScore:
    if not articles:
        return SentimentScore(0.0, "neutral", [], [], 0)

    scores = []
    all_pos_hits: list[str] = []
    all_neg_hits: list[str] = []

    for article in articles:
        text = f"{article.title} {article.summary}".lower()
        pos_hits = [kw for kw in POSITIVE_KEYWORDS["zh"] + POSITIVE_KEYWORDS["en"] if kw.lower() in text]
        neg_hits = [kw for kw in NEGATIVE_KEYWORDS["zh"] + NEGATIVE_KEYWORDS["en"] if kw.lower() in text]
        all_pos_hits.extend(pos_hits)
        all_neg_hits.extend(neg_hits)

        total = len(pos_hits) + len(neg_hits)
        score = (len(pos_hits) - len(neg_hits)) / total if total else 0.0
        scores.append(score)

    avg_score = sum(scores) / len(scores)
    if avg_score > 0.1:
        label = "positive"
    elif avg_score < -0.1:
        label = "negative"
    else:
        label = "neutral"

    return SentimentScore(
        score=round(avg_score, 3),
        label=label,
        positive_hits=list(set(all_pos_hits))[:10],
        negative_hits=list(set(all_neg_hits))[:10],
        article_count=len(articles),
    )


def sentiment_to_emoji(label: str) -> str:
    return {"positive": "📈 正面", "negative": "📉 負面", "neutral": "➡️ 中性"}.get(label, "➡️ 中性")
