from typing import Optional
from pydantic import BaseModel, Field


# ── Stock ─────────────────────────────────────────────────────────────────────

class StockAnalysisRequest(BaseModel):
    ticker: str = Field(..., example="2330.TW")
    model_mode: Optional[str] = Field("base", example="base")
    max_articles: int = Field(10, ge=1, le=50)
    stream: bool = False


class StockInfoResponse(BaseModel):
    ticker: str
    name: str
    sector: str
    industry: str
    market_cap: float
    currency: str
    base_currency: str
    current_price: float
    current_price_native: float
    pe_ratio: Optional[float]
    eps: Optional[float]
    dividend_yield: Optional[float]
    fifty_two_week_high: float
    fifty_two_week_low: float


class AnalysisResponse(BaseModel):
    ticker: str
    model_mode: str
    report: str
    technical_summary: str
    sentiment_score: float
    sentiment_label: str


# ── Portfolio ─────────────────────────────────────────────────────────────────

class PortfolioOptimizeRequest(BaseModel):
    tickers: list[str] = Field(..., min_length=2, example=["2330.TW", "AAPL", "2317.TW"])
    method: str = Field("max_sharpe", example="max_sharpe")
    period: str = Field("2y", example="2y")
    base_currency: str = Field("TWD", example="TWD")
    risk_free_rate: float = Field(0.02, ge=0, le=0.2)
    portfolio_value: Optional[float] = Field(None, example=1000000)


class PortfolioOptimizeResponse(BaseModel):
    method: str
    weights: dict[str, float]
    expected_annual_return: float
    annual_volatility: float
    sharpe_ratio: float
    base_currency: str
    discrete_allocation: Optional[dict]
    llm_analysis: Optional[str] = None


# ── Backtest ──────────────────────────────────────────────────────────────────

class BacktestRequest(BaseModel):
    ticker: str = Field(..., example="2330.TW")
    strategy: str = Field("sma_crossover", example="sma_crossover")
    period: str = Field("2y", example="2y")
    base_currency: str = Field("TWD")
    initial_capital: float = Field(100000.0, gt=0)


class BacktestResponse(BaseModel):
    ticker: str
    strategy_name: str
    period: str
    total_return: float
    annualized_return: float
    max_drawdown: float
    sharpe_ratio: float
    win_rate: float
    num_trades: int


# ── Model Manager ─────────────────────────────────────────────────────────────

class ModelSwitchRequest(BaseModel):
    mode: str = Field(..., example="base_3b")


class ModelInfoResponse(BaseModel):
    loaded: bool
    mode: Optional[str]
    model_name: Optional[str] = None
    parameters_B: Optional[float] = None
    device: Optional[str] = None
    quantization: Optional[str] = None


class ModelCompareRequest(BaseModel):
    question: str = Field(..., example="分析台積電的投資價值")


class ModelCompareResponse(BaseModel):
    question: str
    base_response: str
    base_3b_response: str


# ── History & Watchlist ───────────────────────────────────────────────────────

class AnalysisHistoryRecord(BaseModel):
    id: int
    ticker: str
    model_mode: str
    report_preview: str
    sentiment_score: Optional[float] = None
    sentiment_label: Optional[str] = None
    created_at: Optional[str] = None


class PortfolioSnapshotRecord(BaseModel):
    id: int
    method: str
    tickers: list[str]
    weights: dict[str, float]
    expected_annual_return: float
    annual_volatility: float
    sharpe_ratio: float
    base_currency: str
    created_at: Optional[str] = None


class WatchlistRecord(BaseModel):
    id: int
    ticker: str
    notes: str
    added_at: Optional[str] = None
