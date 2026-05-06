from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from src.db.database import get_db
from src.db import crud

router = APIRouter(prefix="/history", tags=["History"])


@router.get("/analysis")
def get_analysis_history(
    ticker: str = Query(None, description="Filter by ticker symbol"),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    records = crud.get_analysis_history(db, ticker=ticker, limit=limit)
    return [
        {
            "id": r.id,
            "ticker": r.ticker,
            "model_mode": r.model_mode,
            "report_preview": r.report[:300] + "..." if r.report and len(r.report) > 300 else r.report,
            "sentiment_score": r.sentiment_score,
            "sentiment_label": r.sentiment_label,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in records
    ]


@router.get("/analysis/{record_id}")
def get_analysis_detail(record_id: int, db: Session = Depends(get_db)):
    from src.db.models import AnalysisHistory
    record = db.query(AnalysisHistory).filter(AnalysisHistory.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Record not found")
    return {
        "id": record.id,
        "ticker": record.ticker,
        "model_mode": record.model_mode,
        "report": record.report,
        "technical_summary": record.technical_summary,
        "sentiment_score": record.sentiment_score,
        "sentiment_label": record.sentiment_label,
        "created_at": record.created_at.isoformat() if record.created_at else None,
    }


@router.get("/portfolio")
def get_portfolio_history(
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
):
    records = crud.get_portfolio_history(db, limit=limit)
    return [
        {
            "id": r.id,
            "method": r.method,
            "tickers": r.tickers,
            "weights": r.weights,
            "expected_annual_return": r.expected_annual_return,
            "annual_volatility": r.annual_volatility,
            "sharpe_ratio": r.sharpe_ratio,
            "base_currency": r.base_currency,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in records
    ]


@router.get("/watchlist")
def get_watchlist(db: Session = Depends(get_db)):
    records = crud.get_watchlist(db)
    return [
        {
            "id": r.id,
            "ticker": r.ticker,
            "notes": r.notes,
            "added_at": r.added_at.isoformat() if r.added_at else None,
        }
        for r in records
    ]


@router.post("/watchlist")
def add_to_watchlist(
    ticker: str = Query(..., description="Stock ticker symbol"),
    notes: str = Query("", description="Optional notes"),
    db: Session = Depends(get_db),
):
    ticker = ticker.strip().upper()
    record = crud.add_to_watchlist(db, ticker=ticker, notes=notes)
    return {
        "status": "ok",
        "ticker": record.ticker,
        "added_at": record.added_at.isoformat() if record.added_at else None,
    }


@router.delete("/watchlist/{ticker}")
def remove_from_watchlist(ticker: str, db: Session = Depends(get_db)):
    success = crud.remove_from_watchlist(db, ticker=ticker.strip().upper())
    if not success:
        raise HTTPException(status_code=404, detail=f"{ticker} not found in watchlist")
    return {"status": "removed", "ticker": ticker}
