from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.schemas.models import StockAnalysisRequest, StockInfoResponse, AnalysisResponse
from src.analysis.sentiment import analyze_news_sentiment
from src.data.news_scraper import fetch_news_for_ticker
from src.data.stock_fetcher import fetch_price_history, fetch_stock_info
from src.db import crud
from src.db.database import get_db
from src.llm.analyzer import analyze_stock
from src.utils.logger import logger

router = APIRouter(prefix="/stocks", tags=["Stocks"])


@router.get("/{ticker}/info", response_model=StockInfoResponse)
async def get_stock_info(ticker: str):
    try:
        info = fetch_stock_info(ticker)
        return StockInfoResponse(
            ticker=info.ticker,
            name=info.name,
            sector=info.sector,
            industry=info.industry,
            market_cap=info.market_cap,
            currency=info.currency,
            base_currency=info.base_currency,
            current_price=info.current_price,
            current_price_native=info.current_price_native,
            pe_ratio=info.pe_ratio,
            eps=info.eps,
            dividend_yield=info.dividend_yield,
            fifty_two_week_high=info.fifty_two_week_high,
            fifty_two_week_low=info.fifty_two_week_low,
        )
    except Exception as e:
        logger.error(f"Stock info failed for {ticker}: {e}")
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/{ticker}/price")
async def get_price_history(
    ticker: str,
    period: str = Query("1y", example="1y"),
    base_currency: str = Query("TWD"),
):
    try:
        history = fetch_price_history(ticker, period=period, base_currency=base_currency)
        df = history.df.reset_index()
        df.columns = [str(c) for c in df.columns]
        return {
            "ticker": ticker,
            "base_currency": base_currency,
            "original_currency": history.original_currency,
            "data": df.to_dict(orient="records"),
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/analyze", response_model=AnalysisResponse)
async def analyze_stock_endpoint(request: StockAnalysisRequest, db: Session = Depends(get_db)):
    if request.stream:
        raise HTTPException(status_code=400, detail="Use /analyze/stream for streaming.")
    try:
        articles = fetch_news_for_ticker(request.ticker, max_articles=request.max_articles)
        sentiment = analyze_news_sentiment(articles)
        result = analyze_stock(
            ticker=request.ticker,
            model_mode=request.model_mode,
            max_articles=request.max_articles,
            stream=False,
        )
        try:
            crud.save_analysis(
                db,
                ticker=result.ticker,
                model_mode=result.model_mode,
                report=result.report,
                technical_summary=result.technical_summary,
                sentiment_score=sentiment.score,
                sentiment_label=sentiment.label,
            )
        except Exception as db_err:
            logger.warning(f"DB save failed: {db_err}")
        return AnalysisResponse(
            ticker=result.ticker,
            model_mode=result.model_mode,
            report=result.report,
            technical_summary=result.technical_summary,
            sentiment_score=sentiment.score,
            sentiment_label=sentiment.label,
        )
    except Exception as e:
        logger.error(f"Analysis failed for {request.ticker}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/analyze/stream")
async def analyze_stock_stream(request: StockAnalysisRequest):
    def _generate():
        try:
            # analyze_stock(stream=True) returns (token_iterator, chunks, tech_summary)
            stream_gen, _chunks, _tech = analyze_stock(
                ticker=request.ticker,
                model_mode=request.model_mode,
                max_articles=request.max_articles,
                stream=True,
            )
            for token in stream_gen:
                yield token
        except Exception as e:
            yield f"\n[ERROR] {e}"

    return StreamingResponse(_generate(), media_type="text/plain")


@router.get("/{ticker}/news")
async def get_news(ticker: str, max_articles: int = Query(10, ge=1, le=50)):
    articles = fetch_news_for_ticker(ticker, max_articles=max_articles)
    return [
        {
            "title": a.title,
            "url": a.url,
            "source": a.source,
            "published_at": str(a.published_at),
            "summary": a.summary,
        }
        for a in articles
    ]
