"""
Structured output extraction for LLM-generated analysis.
Parses JSON rating cards embedded in analysis text.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Optional


RATING_ORDER = ["強力買入", "買入", "中立", "賣出", "強力賣出"]

RATING_COLORS: dict[str, str] = {
    "強力買入": "#16a34a",
    "買入":     "#22c55e",
    "中立":     "#f59e0b",
    "賣出":     "#ef4444",
    "強力賣出": "#b91c1c",
}

RISK_COLORS: dict[str, str] = {
    "低":  "#22c55e",
    "中":  "#f59e0b",
    "高":  "#ef4444",
    "極高": "#b91c1c",
}


@dataclass
class StockRating:
    rating: str = "中立"
    confidence: float = 0.5
    target_price: Optional[float] = None
    stop_loss: Optional[float] = None
    risk_level: str = "中"
    key_catalysts: list[str] = field(default_factory=list)
    key_risks: list[str] = field(default_factory=list)
    time_horizon: str = "中線"
    currency: str = "TWD"

    @property
    def rating_color(self) -> str:
        return RATING_COLORS.get(self.rating, "#6b7280")

    @property
    def risk_color(self) -> str:
        return RISK_COLORS.get(self.risk_level, "#6b7280")

    @property
    def confidence_pct(self) -> int:
        return int(self.confidence * 100)


def parse_structured_output(text: str) -> Optional[StockRating]:
    """Extract the last ```json``` block containing a rating schema from LLM output.

    Returns None if no valid rating JSON is found.
    """
    matches = re.findall(r'```json\s*([\s\S]*?)\s*```', text, re.IGNORECASE)
    for raw in reversed(matches):
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if "rating" not in data:
            continue
        return StockRating(
            rating=str(data.get("rating", "中立")),
            confidence=float(data.get("confidence", 0.5)),
            target_price=_to_float(data.get("target_price")),
            stop_loss=_to_float(data.get("stop_loss")),
            risk_level=str(data.get("risk_level", "中")),
            key_catalysts=list(data.get("key_catalysts", []))[:3],
            key_risks=list(data.get("key_risks", []))[:3],
            time_horizon=str(data.get("time_horizon", "中線")),
            currency=str(data.get("target_currency", "TWD")),
        )
    return None


def strip_rating_block(text: str) -> str:
    """Remove the trailing rating JSON block and its section header from analysis text."""
    # Remove ```json...``` blocks that contain a "rating" key
    cleaned = re.sub(r'```json\s*\{[^`]*"rating"[^`]*\}\s*```', '', text, flags=re.DOTALL)
    # Remove the section header line (## 評級摘要 / ## 結構化評級 / etc.)
    cleaned = re.sub(r'\n##\s*評級摘要[^\n]*', '', cleaned)
    cleaned = re.sub(r'\n##\s*結構化評級[^\n]*', '', cleaned)
    return cleaned.strip()


def _to_float(value) -> Optional[float]:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None
