from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.schemas.models import (
    BacktestRequest,
    BacktestResponse,
    PortfolioOptimizeRequest,
    PortfolioOptimizeResponse,
)
from src.db import crud
from src.db.database import get_db
from src.llm.analyzer import analyze_portfolio
from src.portfolio.backtester import compare_strategies, run_backtest
from src.portfolio.optimizer import (
    OPTIMIZATION_METHODS,
    correlation_matrix,
    efficient_frontier_data,
    optimize_portfolio,
)
from src.utils.logger import logger

router = APIRouter(prefix="/portfolio", tags=["Portfolio"])


@router.get("/methods")
async def get_optimization_methods():
    return OPTIMIZATION_METHODS


@router.post("/optimize", response_model=PortfolioOptimizeResponse)
async def optimize(request: PortfolioOptimizeRequest, db: Session = Depends(get_db)):
    try:
        result = optimize_portfolio(
            tickers=request.tickers,
            method=request.method,
            period=request.period,
            base_currency=request.base_currency,
            risk_free_rate=request.risk_free_rate,
            portfolio_value=request.portfolio_value,
        )
        metrics = {
            "expected_return": result.expected_annual_return,
            "volatility": result.annual_volatility,
            "sharpe_ratio": result.sharpe_ratio,
        }
        llm_analysis = None
        try:
            llm_analysis = analyze_portfolio(
                tickers=request.tickers,
                weights=result.weights,
                metrics=metrics,
            )
        except Exception as llm_err:
            logger.warning(f"Portfolio LLM analysis failed: {llm_err}")
        try:
            crud.save_portfolio(
                db,
                method=result.method,
                tickers=request.tickers,
                weights=result.weights,
                expected_annual_return=result.expected_annual_return,
                annual_volatility=result.annual_volatility,
                sharpe_ratio=result.sharpe_ratio,
                base_currency=result.base_currency,
                llm_analysis=llm_analysis,
            )
        except Exception as db_err:
            logger.warning(f"DB save failed: {db_err}")
        return PortfolioOptimizeResponse(
            method=result.method,
            weights=result.weights,
            expected_annual_return=result.expected_annual_return,
            annual_volatility=result.annual_volatility,
            sharpe_ratio=result.sharpe_ratio,
            base_currency=result.base_currency,
            discrete_allocation=result.discrete_allocation,
            llm_analysis=llm_analysis,
        )
    except Exception as e:
        logger.error(f"Portfolio optimization failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/backtest", response_model=BacktestResponse)
async def backtest(request: BacktestRequest):
    try:
        result = run_backtest(
            ticker=request.ticker,
            strategy=request.strategy,
            period=request.period,
            base_currency=request.base_currency,
            initial_capital=request.initial_capital,
        )
        return BacktestResponse(
            ticker=result.ticker,
            strategy_name=result.strategy_name,
            period=result.period,
            total_return=result.total_return,
            annualized_return=result.annualized_return,
            max_drawdown=result.max_drawdown,
            sharpe_ratio=result.sharpe_ratio,
            win_rate=result.win_rate,
            num_trades=result.num_trades,
        )
    except Exception as e:
        logger.error(f"Backtest failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{ticker}/strategies")
async def compare_all_strategies(
    ticker: str,
    period: str = "2y",
    base_currency: str = "TWD",
):
    try:
        df = compare_strategies(ticker, period=period, base_currency=base_currency)
        return df.to_dict(orient="records")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/correlation")
async def get_correlation(
    tickers: list[str],
    period: str = "1y",
    base_currency: str = "TWD",
):
    try:
        corr = correlation_matrix(tickers, period=period, base_currency=base_currency)
        return corr.to_dict()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/frontier")
async def get_efficient_frontier(
    tickers: list[str],
    period: str = "2y",
    base_currency: str = "TWD",
):
    try:
        df = efficient_frontier_data(tickers, period=period, base_currency=base_currency)
        return df.to_dict(orient="records")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
