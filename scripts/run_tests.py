"""
Comprehensive project test runner for FinSage.
Tests all modules (except LLM loading).

Usage:
    python scripts/run_tests.py
    python scripts/run_tests.py --skip-network  # skip tests requiring internet
"""
import sys
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.utils.logger import logger

PASS = "✅"
FAIL = "❌"
SKIP = "⚠️"


def run_test(name: str, fn, results: list) -> bool:
    try:
        fn()
        results.append((PASS, name, ""))
        print(f"  {PASS} {name}")
        return True
    except SkipTest as e:
        results.append((SKIP, name, str(e)))
        print(f"  {SKIP} {name}: {e}")
        return True
    except Exception as e:
        results.append((FAIL, name, str(e)))
        print(f"  {FAIL} {name}: {e}")
        return False


# ── 1. Config & Settings ──────────────────────────────────────────────────────
def test_settings():
    from config.settings import settings
    assert settings.APP_PORT == 8000
    assert settings.BASE_CURRENCY == "TWD"
    assert settings.ACTIVE_MODEL in ("base", "base_3b")

def test_settings_ensure_dirs():
    from config.settings import settings
    settings.ensure_dirs()
    assert Path(settings.DATA_PATH).exists()
    assert Path(settings.CHROMA_DB_PATH).exists()

# ── 2. Logger ─────────────────────────────────────────────────────────────────
def test_logger():
    from src.utils.logger import logger
    logger.info("Test log entry")

# ── 3. Forex ──────────────────────────────────────────────────────────────────
def test_forex_import():
    from src.data.forex import get_rate_to_base, detect_and_convert, _detect_currency
    assert callable(get_rate_to_base)

def test_forex_same_currency():
    from src.data.forex import get_rate_to_base
    rate = get_rate_to_base("TWD", "TWD")
    assert rate == 1.0

def test_forex_usd_to_twd(skip_network: bool):
    if skip_network:
        raise SkipTest("network skipped")
    from src.data.forex import get_rate_to_base
    rate = get_rate_to_base("USD", "TWD")
    assert 20 < rate < 50, f"USD→TWD rate looks wrong: {rate}"

def test_forex_currency_detect():
    from src.data.forex import _detect_currency
    assert _detect_currency("2330.TW") == "TWD"
    assert _detect_currency("AAPL") == "USD"
    assert _detect_currency("0700.HK") == "HKD"

# ── 5. Stock Fetcher ───────────────────────────────────────────────────────────
def test_stock_fetcher_import():
    from src.data.stock_fetcher import fetch_stock_info, fetch_price_history, fetch_multiple_stocks
    assert callable(fetch_stock_info)

def test_fetch_price_history(skip_network: bool):
    if skip_network:
        raise SkipTest("network skipped")
    from src.data.stock_fetcher import fetch_price_history
    hist = fetch_price_history("AAPL", period="1mo")
    assert not hist.df.empty
    assert "Close" in hist.df.columns

def test_fetch_tw_stock(skip_network: bool):
    if skip_network:
        raise SkipTest("network skipped")
    from src.data.stock_fetcher import fetch_price_history
    hist = fetch_price_history("2330.TW", period="1mo", base_currency="TWD")
    assert not hist.df.empty

def test_fetch_stock_info(skip_network: bool):
    if skip_network:
        raise SkipTest("network skipped")
    from src.data.stock_fetcher import fetch_stock_info
    info = fetch_stock_info("AAPL")
    assert info.name != ""
    assert info.current_price > 0

# ── 6. News Scraper ───────────────────────────────────────────────────────────
def test_news_scraper_import():
    from src.data.news_scraper import fetch_news_for_ticker
    assert callable(fetch_news_for_ticker)

def test_news_us_stock(skip_network: bool):
    if skip_network:
        raise SkipTest("network skipped")
    from src.data.news_scraper import fetch_news_for_ticker
    articles = fetch_news_for_ticker("AAPL", max_articles=3)
    assert isinstance(articles, list)

def test_news_tw_stock(skip_network: bool):
    if skip_network:
        raise SkipTest("network skipped")
    from src.data.news_scraper import fetch_news_for_ticker
    articles = fetch_news_for_ticker("2330.TW", max_articles=3)
    assert isinstance(articles, list)

# ── 7. Technical Analysis ─────────────────────────────────────────────────────
def test_technical_import():
    from src.analysis.technical import compute_indicators, get_signal, compute_technical_summary
    assert callable(compute_indicators)

def test_technical_indicators(skip_network: bool):
    if skip_network:
        raise SkipTest("network skipped")
    from src.data.stock_fetcher import fetch_price_history
    from src.analysis.technical import compute_indicators, get_signal, compute_technical_summary
    hist = fetch_price_history("AAPL", period="3mo")
    df_ind = compute_indicators(hist.df)
    assert not df_ind.empty
    signals = get_signal(df_ind)
    assert isinstance(signals, dict)
    summary = compute_technical_summary(hist.df)
    assert isinstance(summary, str) and len(summary) > 10

# ── 8. Sentiment Analysis ─────────────────────────────────────────────────────
def test_sentiment_import():
    from src.analysis.sentiment import analyze_news_sentiment, sentiment_to_emoji
    assert callable(analyze_news_sentiment)

def test_sentiment_basic():
    from src.analysis.sentiment import analyze_news_sentiment, sentiment_to_emoji
    from src.data.news_scraper import NewsArticle
    from datetime import datetime
    articles = [
        NewsArticle(title="公司業績大幅成長，創新高", url="", source="test", published_at=datetime.now(), summary=""),
        NewsArticle(title="市場下跌，投資人擔憂", url="", source="test", published_at=datetime.now(), summary=""),
    ]
    result = analyze_news_sentiment(articles)
    assert hasattr(result, "label")
    emoji = sentiment_to_emoji(result.label)
    assert isinstance(emoji, str)

# ── 9. Preprocessor ───────────────────────────────────────────────────────────
def test_preprocessor_import():
    from src.data.preprocessor import prepare_rag_documents, chunk_text
    assert callable(chunk_text)

def test_chunk_text():
    from src.data.preprocessor import chunk_text
    # Use ASCII words so split() works correctly
    text = " ".join(["word"] * 300)
    chunks = chunk_text(text, chunk_size=100, overlap=20)
    assert len(chunks) > 1

# ── 10. RAG / Vector Store ────────────────────────────────────────────────────
def test_vector_store_import():
    from src.rag.vector_store import add_documents, query, get_stats
    assert callable(add_documents)

def test_vector_store_stats():
    from src.rag import vector_store
    stats = vector_store.get_stats()
    assert isinstance(stats, dict)

def test_rag_retriever_import():
    from src.rag.retriever import ingest_ticker, retrieve
    assert callable(ingest_ticker)

# ── 11. Portfolio Optimizer ───────────────────────────────────────────────────
def test_portfolio_import():
    from src.portfolio.optimizer import optimize_portfolio
    from src.portfolio.strategy import generate_recommendation
    assert callable(optimize_portfolio)

def test_portfolio_optimizer(skip_network: bool):
    if skip_network:
        raise SkipTest("network skipped")
    from src.portfolio.optimizer import optimize_portfolio
    result = optimize_portfolio(tickers=["AAPL", "MSFT"], method="equal_weight", period="6mo", base_currency="USD")
    assert hasattr(result, "weights")
    assert abs(sum(result.weights.values()) - 1.0) < 0.01

# ── 12. Model Manager (import only, no GPU load) ──────────────────────────────
def test_model_manager_import():
    from src.llm.model_manager import ModelManager, model_manager
    assert callable(ModelManager)
    assert not model_manager.is_loaded

def test_model_manager_paths():
    from config.settings import settings
    assert settings.BASE_MODEL_3B_NAME == "Qwen/Qwen2.5-3B-Instruct"
    assert settings.BASE_MODEL_3B_PATH == "./models/base_3b"
    assert settings.BASE_MODEL_NAME == "Qwen/Qwen2.5-7B-Instruct"
    assert settings.BASE_MODEL_PATH == "./models/base"

# ── 13. LLM Prompts ───────────────────────────────────────────────────────────
def test_prompts_import():
    from src.llm.prompts import stock_analysis_prompt, build_chat_prompt, SYSTEM_FINANCIAL_ANALYST
    assert callable(stock_analysis_prompt)

def test_prompts_build():
    from src.llm.prompts import stock_analysis_prompt, build_chat_prompt, SYSTEM_FINANCIAL_ANALYST
    user_msg = stock_analysis_prompt(
        ticker="2330.TW",
        stock_name="台積電",
        context="近期台積電獲利創新高",
        technical_summary="RSI=45，均線多頭排列",
        base_currency="TWD",
    )
    prompt = build_chat_prompt(SYSTEM_FINANCIAL_ANALYST, user_msg)
    assert "2330.TW" in prompt
    assert len(prompt) > 50

# ── 14. Analyzer ─────────────────────────────────────────────────────────────
def test_analyzer_import():
    from src.llm.analyzer import analyze_stock
    assert callable(analyze_stock)

# ── 14b. Structured output ───────────────────────────────────────────────────
def test_structured_output_import():
    from src.llm.structured_output import parse_structured_output, strip_rating_block, StockRating
    assert callable(parse_structured_output)

def test_structured_output_parse():
    from src.llm.structured_output import parse_structured_output, strip_rating_block
    sample = (
        "分析內容...\n\n## 評級摘要\n"
        "```json\n"
        '{"rating":"買入","confidence":0.78,"target_price":950.0,'
        '"stop_loss":850.0,"risk_level":"中","key_catalysts":["AI需求"],'
        '"key_risks":["地緣政治"],"time_horizon":"中線","target_currency":"TWD"}\n'
        "```\n"
    )
    r = parse_structured_output(sample)
    assert r is not None
    assert r.rating == "買入"
    assert abs(r.confidence - 0.78) < 1e-6
    assert r.target_price == 950.0
    assert r.stop_loss == 850.0
    assert r.risk_level == "中"
    assert len(r.key_catalysts) == 1
    assert r.confidence_pct == 78
    stripped = strip_rating_block(sample)
    assert "```json" not in stripped
    assert "分析內容" in stripped

def test_structured_output_no_json():
    from src.llm.structured_output import parse_structured_output
    result = parse_structured_output("純文字回答，沒有 JSON 區塊。")
    assert result is None

# ── 14c. New prompt functions ─────────────────────────────────────────────────
def test_prompts_structured():
    from src.llm.prompts import stock_analysis_structured_prompt
    p = stock_analysis_structured_prompt("2330.TW", "台積電", "ctx", "tech", "TWD")
    assert "評級摘要" in p
    assert "confidence" in p
    assert "target_currency" in p

def test_prompts_compare():
    from src.llm.prompts import stock_compare_prompt
    p = stock_compare_prompt(
        ["AAPL", "MSFT"],
        {"AAPL": "Apple", "MSFT": "Microsoft"},
        {}, {}, "context", "USD"
    )
    assert "比較" in p
    assert "AAPL" in p
    assert "MSFT" in p

# ── 14d. Hybrid retriever ─────────────────────────────────────────────────────
def test_hybrid_retriever_import():
    from src.rag.hybrid_retriever import retrieve_hybrid, _tokenize, _rrf
    assert callable(retrieve_hybrid)
    tokens = _tokenize("台積電 TSMC 2330")
    assert len(tokens) > 0
    score = _rrf(1)
    assert 0 < score < 1

# ── 14e. Conversation Prompt ──────────────────────────────────────────────────
def test_conversation_prompt():
    from src.llm.prompts import build_conversation_prompt
    history = [
        {"role": "user", "content": "台積電近期表現如何？"},
        {"role": "assistant", "content": "台積電本季營收創新高..."},
        {"role": "user", "content": "有什麼風險需要注意？"},
    ]
    prompt = build_conversation_prompt(history, rag_context="台積電近期新聞：AI 需求強勁")
    assert "<|im_start|>user" in prompt
    assert "<|im_start|>assistant" in prompt
    assert "AI 需求強勁" in prompt
    assert prompt.endswith("<|im_start|>assistant\n")

# ── 14c. RAG Evaluator ────────────────────────────────────────────────────────
def test_rag_evaluator_import():
    from src.rag.evaluator import evaluate, RAGEvalResult, DEFAULT_EVAL_QUERIES
    assert callable(evaluate)
    assert len(DEFAULT_EVAL_QUERIES) >= 3

def test_rag_evaluator_result_structure():
    from src.rag.evaluator import RAGEvalResult
    result = RAGEvalResult(
        query="台積電近期財務表現",
        ticker="2330.TW",
        context_relevance=0.8,
        answer_faithfulness=0.75,
        answer_relevance=0.85,
        chunk_scores=[0.8, 0.75, 0.85],
        num_chunks=3,
    )
    overall = result.overall_score()
    assert 0.0 <= overall <= 1.0
    d = result.to_dict()
    assert "context_relevance" in d
    assert "answer_faithfulness" in d
    assert "answer_relevance" in d
    assert "overall" in d

def test_rag_evaluator_cosine():
    from src.rag.evaluator import _cosine, _sim_to_score
    import numpy as np
    a = np.array([1.0, 0.0, 0.0])
    b = np.array([1.0, 0.0, 0.0])
    assert abs(_cosine(a, b) - 1.0) < 1e-6
    c = np.array([0.0, 1.0, 0.0])
    assert abs(_cosine(a, c)) < 1e-6
    score = _sim_to_score(1.0)
    assert abs(score - 1.0) < 1e-6
    score_neg = _sim_to_score(-1.0)
    assert abs(score_neg - 0.0) < 1e-6

# ── 15. Database (SQLAlchemy + SQLite) ───────────────────────────────────────
def test_db_import():
    from src.db.database import init_db, SessionLocal, get_db
    from src.db import crud
    assert callable(init_db)

def test_db_init():
    from src.db.database import init_db
    init_db()

def test_db_save_retrieve_analysis():
    from src.db.database import init_db, SessionLocal
    from src.db import crud
    init_db()
    with SessionLocal() as db:
        record = crud.save_analysis(
            db, ticker="_TEST_", model_mode="base",
            report="Test report", technical_summary="Test summary",
            sentiment_score=0.5, sentiment_label="positive",
        )
        assert record.id is not None
        history = crud.get_analysis_history(db, ticker="_TEST_", limit=1)
        assert len(history) >= 1 and history[0].ticker == "_TEST_"

def test_db_save_retrieve_portfolio():
    from src.db.database import init_db, SessionLocal
    from src.db import crud
    init_db()
    with SessionLocal() as db:
        snap = crud.save_portfolio(
            db, method="equal_weight",
            tickers=["AAPL", "MSFT"], weights={"AAPL": 0.5, "MSFT": 0.5},
            expected_annual_return=0.12, annual_volatility=0.18,
            sharpe_ratio=0.8, base_currency="USD",
        )
        assert snap.id is not None
        history = crud.get_portfolio_history(db, limit=1)
        assert len(history) >= 1

def test_db_watchlist():
    from src.db.database import init_db, SessionLocal
    from src.db import crud
    init_db()
    with SessionLocal() as db:
        item = crud.add_to_watchlist(db, ticker="_TESTWATCH_", notes="test")
        assert item.ticker == "_TESTWATCH_"
        watchlist = crud.get_watchlist(db)
        assert any(w.ticker == "_TESTWATCH_" for w in watchlist)
        success = crud.remove_from_watchlist(db, ticker="_TESTWATCH_")
        assert success
        watchlist2 = crud.get_watchlist(db)
        assert not any(w.ticker == "_TESTWATCH_" for w in watchlist2)

# ── 16. FastAPI App ───────────────────────────────────────────────────────────
def test_fastapi_import():
    from app.main import app
    assert app is not None

def test_fastapi_schemas():
    from app.schemas.models import StockAnalysisRequest, PortfolioOptimizeRequest
    req = StockAnalysisRequest(ticker="2330.TW")
    assert req.ticker == "2330.TW"

# ── 17. File Structure Checks ─────────────────────────────────────────────────
def test_model_base_exists():
    from config.settings import settings
    path = Path(settings.BASE_MODEL_PATH)
    assert path.exists() and any(path.iterdir()), f"Base model not found at {path}"

def test_model_3b_exists():
    from config.settings import settings
    path = Path(settings.BASE_MODEL_3B_PATH)
    assert path.exists() and any(path.iterdir()), f"3B model not found at {path}"

def test_vectordb_exists():
    from config.settings import settings
    assert Path(settings.CHROMA_DB_PATH).exists()

# ── 18. Frontend Pages Import ──────────────────────────────────────────────────
def test_frontend_pages_exist():
    pages = [
        Path("./frontend/Home.py"),
        Path("./frontend/pages/1_Stock_Analysis.py"),
        Path("./frontend/pages/2_Portfolio_Optimizer.py"),
        Path("./frontend/pages/3_Model_Manager.py"),
        Path("./frontend/pages/4_Backtesting.py"),
        Path("./frontend/pages/5_History_Watchlist.py"),
        Path("./frontend/pages/6_RAG_Evaluation.py"),
        Path("./frontend/pages/7_AI_Advisor.py"),
        Path("./frontend/pages/8_Stock_Compare.py"),
    ]
    for p in pages:
        assert p.exists(), f"Missing frontend page: {p}"

# ── 19. Backtester cost model ─────────────────────────────────────────────────
def test_backtester_cost_params():
    from src.portfolio.backtester import run_backtest, BacktestResult
    import inspect
    sig = inspect.signature(run_backtest)
    assert "commission_rate" in sig.parameters
    assert "slippage_bps" in sig.parameters

def test_backtester_result_has_cost_fields():
    from src.portfolio.backtester import BacktestResult
    import pandas as pd
    result = BacktestResult(
        ticker="TEST", strategy_name="SMA", period="2y", base_currency="TWD",
        total_return=0.1, annualized_return=0.05, max_drawdown=-0.1,
        sharpe_ratio=1.2, win_rate=0.6, num_trades=5,
        equity_curve=pd.Series([100.0, 110.0]),
        commission_rate=0.001425, slippage_bps=5.0, total_cost_pct=0.02,
    )
    assert result.commission_rate == 0.001425
    assert result.slippage_bps == 5.0
    assert result.total_cost_pct == 0.02


class SkipTest(Exception):
    pass


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-network", action="store_true", help="Skip tests requiring internet")
    args = parser.parse_args()
    skip_network = args.skip_network

    print("\n" + "=" * 60)
    print("FinSage 完整測試")
    print("=" * 60)

    results: list[tuple[str, str, str]] = []

    # Group: Config
    print("\n[Config & Settings]")
    run_test("Settings 載入", test_settings, results)
    run_test("Settings ensure_dirs()", test_settings_ensure_dirs, results)

    # Group: Utils
    print("\n[Utils]")
    run_test("Logger", test_logger, results)

    # Group: Forex
    print("\n[Forex]")
    run_test("Forex import", test_forex_import, results)
    run_test("Forex 同幣別 rate=1", test_forex_same_currency, results)
    run_test("Forex 幣別偵測", test_forex_currency_detect, results)
    try:
        run_test("Forex USD→TWD 匯率", lambda: test_forex_usd_to_twd(skip_network), results)
    except SkipTest:
        results.append((SKIP, "Forex USD→TWD 匯率", "skipped"))

    # Group: Data
    print("\n[Data Fetching]")
    run_test("Stock fetcher import", test_stock_fetcher_import, results)
    try:
        run_test("Fetch AAPL price history", lambda: test_fetch_price_history(skip_network), results)
        run_test("Fetch 2330.TW price", lambda: test_fetch_tw_stock(skip_network), results)
        run_test("Fetch AAPL info", lambda: test_fetch_stock_info(skip_network), results)
    except SkipTest:
        pass
    run_test("News scraper import", test_news_scraper_import, results)
    try:
        run_test("News US stock", lambda: test_news_us_stock(skip_network), results)
        run_test("News TW stock", lambda: test_news_tw_stock(skip_network), results)
    except SkipTest:
        pass

    # Group: Analysis
    print("\n[Analysis]")
    run_test("Technical analysis import", test_technical_import, results)
    try:
        run_test("Technical indicators", lambda: test_technical_indicators(skip_network), results)
    except SkipTest:
        pass
    run_test("Sentiment import", test_sentiment_import, results)
    run_test("Sentiment basic", test_sentiment_basic, results)
    run_test("Preprocessor import", test_preprocessor_import, results)
    run_test("Chunk text", test_chunk_text, results)

    # Group: RAG
    print("\n[RAG / Vector Store]")
    run_test("Vector store import", test_vector_store_import, results)
    run_test("Vector store stats", test_vector_store_stats, results)
    run_test("RAG retriever import", test_rag_retriever_import, results)
    run_test("RAG evaluator import", test_rag_evaluator_import, results)
    run_test("RAG evaluator result structure", test_rag_evaluator_result_structure, results)
    run_test("RAG evaluator cosine / sim_to_score", test_rag_evaluator_cosine, results)
    run_test("Hybrid retriever import", test_hybrid_retriever_import, results)

    # Group: Portfolio
    print("\n[Portfolio]")
    run_test("Portfolio import", test_portfolio_import, results)
    try:
        run_test("Portfolio optimizer (equal_weight)", lambda: test_portfolio_optimizer(skip_network), results)
    except SkipTest:
        pass

    # Group: LLM
    print("\n[LLM (import only)]")
    run_test("Model manager import", test_model_manager_import, results)
    run_test("Model paths configured", test_model_manager_paths, results)
    run_test("Prompts import", test_prompts_import, results)
    run_test("Prompts build", test_prompts_build, results)
    run_test("Structured output import", test_structured_output_import, results)
    run_test("Structured output parse", test_structured_output_parse, results)
    run_test("Structured output (no JSON)", test_structured_output_no_json, results)
    run_test("Prompts structured", test_prompts_structured, results)
    run_test("Prompts compare", test_prompts_compare, results)
    run_test("Conversation prompt (multi-turn)", test_conversation_prompt, results)
    run_test("Analyzer import", test_analyzer_import, results)

    # Group: Database
    print("\n[Database]")
    run_test("DB import", test_db_import, results)
    run_test("DB init (create tables)", test_db_init, results)
    run_test("DB save/retrieve analysis", test_db_save_retrieve_analysis, results)
    run_test("DB save/retrieve portfolio", test_db_save_retrieve_portfolio, results)
    run_test("DB watchlist CRUD", test_db_watchlist, results)

    # Group: API
    print("\n[FastAPI]")
    run_test("FastAPI import", test_fastapi_import, results)
    run_test("FastAPI schemas", test_fastapi_schemas, results)

    # Group: Backtester cost model
    print("\n[Backtester Cost Model]")
    run_test("Backtester cost params", test_backtester_cost_params, results)
    run_test("BacktestResult cost fields", test_backtester_result_has_cost_fields, results)

    # Group: Files
    print("\n[File Structure]")
    run_test("Base model (7B) 存在", test_model_base_exists, results)
    run_test("3B model 存在", test_model_3b_exists, results)
    run_test("ChromaDB 存在", test_vectordb_exists, results)
    run_test("Frontend pages 存在 (8 頁)", test_frontend_pages_exist, results)

    # ── Summary ────────────────────────────────────────────────────────────────
    passed = [r for r in results if r[0] == PASS]
    failed = [r for r in results if r[0] == FAIL]
    skipped = [r for r in results if r[0] == SKIP]

    print("\n" + "=" * 60)
    print(f"測試結果：{len(passed)} 通過 / {len(failed)} 失敗 / {len(skipped)} 略過")
    print("=" * 60)

    if failed:
        print("\n失敗項目：")
        for _, name, err in failed:
            print(f"  {FAIL} {name}: {err}")

    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
