from datetime import datetime, timezone

from sqlalchemy import JSON, Column, DateTime, Float, Integer, String, Text

from src.db.database import Base


def _now_utc() -> datetime:
    # timezone-aware UTC timestamp; avoids the deprecated datetime.utcnow()
    return datetime.now(timezone.utc)


class AnalysisHistory(Base):
    __tablename__ = "analysis_history"

    id = Column(Integer, primary_key=True, index=True)
    ticker = Column(String(20), index=True, nullable=False)
    model_mode = Column(String(20), nullable=False)
    report = Column(Text, nullable=False)
    technical_summary = Column(Text)
    sentiment_score = Column(Float)
    sentiment_label = Column(String(20))
    created_at = Column(DateTime(timezone=True), default=_now_utc, index=True)


class PortfolioSnapshot(Base):
    __tablename__ = "portfolio_snapshots"

    id = Column(Integer, primary_key=True, index=True)
    method = Column(String(30), nullable=False)
    tickers = Column(JSON, nullable=False)
    weights = Column(JSON, nullable=False)
    expected_annual_return = Column(Float)
    annual_volatility = Column(Float)
    sharpe_ratio = Column(Float)
    base_currency = Column(String(10))
    llm_analysis = Column(Text)
    created_at = Column(DateTime(timezone=True), default=_now_utc, index=True)


class Watchlist(Base):
    __tablename__ = "watchlist"

    id = Column(Integer, primary_key=True, index=True)
    ticker = Column(String(20), unique=True, index=True, nullable=False)
    notes = Column(Text, default="")
    added_at = Column(DateTime(timezone=True), default=_now_utc)
