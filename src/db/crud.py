from sqlalchemy.orm import Session

from src.db.models import AnalysisHistory, PortfolioSnapshot, Watchlist


def save_analysis(
    db: Session,
    ticker: str,
    model_mode: str,
    report: str,
    technical_summary: str = None,
    sentiment_score: float = None,
    sentiment_label: str = None,
) -> AnalysisHistory:
    record = AnalysisHistory(
        ticker=ticker,
        model_mode=model_mode,
        report=report,
        technical_summary=technical_summary,
        sentiment_score=sentiment_score,
        sentiment_label=sentiment_label,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def get_analysis_history(
    db: Session, ticker: str = None, limit: int = 20
) -> list[AnalysisHistory]:
    q = db.query(AnalysisHistory).order_by(AnalysisHistory.created_at.desc())
    if ticker:
        q = q.filter(AnalysisHistory.ticker == ticker)
    return q.limit(limit).all()


def save_portfolio(
    db: Session,
    method: str,
    tickers: list,
    weights: dict,
    expected_annual_return: float,
    annual_volatility: float,
    sharpe_ratio: float,
    base_currency: str,
    llm_analysis: str = None,
) -> PortfolioSnapshot:
    record = PortfolioSnapshot(
        method=method,
        tickers=tickers,
        weights=weights,
        expected_annual_return=expected_annual_return,
        annual_volatility=annual_volatility,
        sharpe_ratio=sharpe_ratio,
        base_currency=base_currency,
        llm_analysis=llm_analysis,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def get_portfolio_history(db: Session, limit: int = 10) -> list[PortfolioSnapshot]:
    return (
        db.query(PortfolioSnapshot)
        .order_by(PortfolioSnapshot.created_at.desc())
        .limit(limit)
        .all()
    )


def add_to_watchlist(db: Session, ticker: str, notes: str = "") -> Watchlist:
    existing = db.query(Watchlist).filter(Watchlist.ticker == ticker).first()
    if existing:
        existing.notes = notes
        db.commit()
        db.refresh(existing)
        return existing
    record = Watchlist(ticker=ticker, notes=notes)
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def remove_from_watchlist(db: Session, ticker: str) -> bool:
    record = db.query(Watchlist).filter(Watchlist.ticker == ticker).first()
    if record:
        db.delete(record)
        db.commit()
        return True
    return False


def get_watchlist(db: Session) -> list[Watchlist]:
    return db.query(Watchlist).order_by(Watchlist.added_at.desc()).all()
