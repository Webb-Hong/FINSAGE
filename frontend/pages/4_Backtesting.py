import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd

st.set_page_config(page_title="回測引擎 | FinSage", page_icon="📉", layout="wide")
st.title("📉 策略回測引擎")

STRATEGY_NAMES = {
    "sma_crossover": "SMA 雙均線交叉",
    "rsi": "RSI 超買超賣",
    "macd": "MACD 動能策略",
    "bollinger": "布林通道策略",
}

# ── Sidebar controls ──────────────────────────────────────────────────────────
with st.sidebar:
    st.header("回測設定")

    mode = st.radio("回測模式", ["個股", "投資組合"], horizontal=True)

    if mode == "個股":
        ticker_input = st.text_input("股票代號", value="2330.TW")
        portfolio_weights: dict[str, float] = {}
    else:
        ticker_input = ""
        portfolio_source = st.radio("組合來源", ["使用最佳化結果", "手動設定"])

        if portfolio_source == "使用最佳化結果":
            _opt = st.session_state.get("optimized_portfolio")
            if _opt:
                st.success(f"已載入：{_opt['method']}")
                st.caption("，".join(_opt["tickers"]))
                portfolio_weights = _opt["weights"]
            else:
                st.warning("尚無最佳化結果，請先至「投資組合最佳化」頁面執行，或改用手動設定。")
                portfolio_weights = {}
        else:
            _tw_input = st.text_area(
                "輸入代號與權重（每行：代號 權重）",
                value="2330.TW 40\n0050.TW 30\nAAPL 30",
                height=110,
                help="權重為相對比例，系統自動正規化；省略權重則視為等權重",
            )
            portfolio_weights = {}
            for _line in _tw_input.strip().splitlines():
                _parts = _line.strip().split()
                if len(_parts) >= 2:
                    try:
                        portfolio_weights[_parts[0].upper()] = float(_parts[1])
                    except ValueError:
                        pass
                elif len(_parts) == 1 and _parts[0]:
                    portfolio_weights[_parts[0].upper()] = 1.0

    strategy = st.selectbox("交易策略", list(STRATEGY_NAMES.keys()),
                             format_func=lambda x: STRATEGY_NAMES[x])
    period = st.selectbox("回測期間", ["1y", "2y", "3y", "5y"], index=1)
    base_currency = st.selectbox("計價幣別", ["TWD", "USD"], index=0)
    initial_capital = st.number_input("初始資金", value=100_000, min_value=10_000, step=10_000)
    model_mode = st.radio(
        "使用模型",
        ["base", "base_3b"],
        index=0,
        format_func=lambda x: {"base": "Qwen2.5-7B-Instruct", "base_3b": "Qwen2.5-3B-Instruct"}[x],
    )
    with st.expander("交易成本設定"):
        commission_pct = st.number_input(
            "手續費率（單邊 %）",
            value=0.1425, min_value=0.0, max_value=2.0, step=0.01, format="%.4f",
            help="台股建議 0.1425%（買賣各一次）；設為 0 則不計成本",
        )
        slippage_bps = st.number_input(
            "滑點（bps，1bps=0.01%）",
            value=5, min_value=0, max_value=100, step=1,
            help="每次成交的滑點估計，5bps = 0.05%",
        )
    commission_rate = commission_pct / 100

    run_btn = st.button("執行回測", type="primary", use_container_width=True)
    compare_btn = st.button("比較所有策略", use_container_width=True)

# ── Helper: render LLM streaming with status ─────────────────────────────────
def _stream_llm_strategy(
    ticker_label: str,
    strategy_name: str,
    bt_results: dict,
    model_mode: str,
    ticker: str = None,  # actual ticker symbol for RAG filtering; None for portfolio mode
):
    import time as _time
    from src.llm.model_manager import trim_to_complete_sentence
    from src.rag.retriever import retrieve_compressed
    from src.llm.prompts import trading_strategy_prompt
    from frontend.model_cache import get_model_manager
    from frontend.render_utils import render_llm_output, llm_stats
    model_manager = get_model_manager()

    try:
        with st.status("🔄 LLM 評估準備中...", expanded=True) as _status:
            if model_manager.is_loaded and model_manager.active_mode == model_mode:
                st.write("✅ 語言模型已就緒")
            else:
                st.write("⏳ 載入語言模型...")
                model_manager.load(model_mode)
            st.write("🔍 RAG 語義搜尋...")
            _ctx = retrieve_compressed(f"{ticker_label} 交易策略分析", ticker=ticker, n_results=3)
            _prompt = trading_strategy_prompt(
                ticker=ticker_label,
                strategy_name=strategy_name,
                backtest_results=bt_results,
                context=_ctx.context_text,
            )
            _status.update(label="✅ 前置完成，LLM 生成中...", state="running")

        placeholder = st.empty()
        _stream = model_manager.generate_stream(_prompt)
        _text = ""
        _t0 = _time.time()
        for _tok in _stream:
            _text += _tok
            placeholder.markdown(_text + "▌")
        _elapsed = _time.time() - _t0
        _text = trim_to_complete_sentence(_text)
        render_llm_output(_text, placeholder)
        llm_stats(len(_text), _elapsed)
        _status.update(label="✅ 評估完成", state="complete")
    except Exception as e:
        st.warning(f"LLM 評估失敗：{e}")


# ── Strategy comparison ───────────────────────────────────────────────────────
if compare_btn:
    if mode == "個股" and ticker_input.strip():
        ticker_clean = ticker_input.strip().upper()
        with st.spinner(f"比較 {ticker_clean} 所有策略..."):
            try:
                from src.portfolio.backtester import compare_strategies
                df_cmp = compare_strategies(ticker_clean, period=period, base_currency=base_currency,
                                            commission_rate=commission_rate, slippage_bps=slippage_bps)
                st.subheader("個股策略比較排行")
                st.dataframe(df_cmp, use_container_width=True, hide_index=True)
            except Exception as e:
                st.error(f"比較失敗：{e}")

    elif mode == "投資組合" and portfolio_weights:
        with st.spinner("比較投資組合所有策略..."):
            try:
                from src.portfolio.backtester import compare_portfolio_strategies
                df_cmp = compare_portfolio_strategies(portfolio_weights, period=period, base_currency=base_currency,
                                                      commission_rate=commission_rate, slippage_bps=slippage_bps)
                st.subheader("投資組合策略比較排行")
                st.dataframe(df_cmp, use_container_width=True, hide_index=True)
            except Exception as e:
                st.error(f"比較失敗：{e}")
    else:
        st.warning("請先設定有效的股票代號或投資組合。")

# ── Individual stock backtest ─────────────────────────────────────────────────
if run_btn and mode == "個股":
    if not ticker_input.strip():
        st.warning("請輸入股票代號")
    else:
        ticker_clean = ticker_input.strip().upper()
        st.markdown("---")
        result = None
        with st.spinner(f"回測 {ticker_clean} — {STRATEGY_NAMES[strategy]}..."):
            try:
                from src.portfolio.backtester import run_backtest

                result = run_backtest(
                    ticker=ticker_clean,
                    strategy=strategy,
                    period=period,
                    base_currency=base_currency,
                    initial_capital=initial_capital,
                    commission_rate=commission_rate,
                    slippage_bps=slippage_bps,
                )

                st.subheader(f"{result.strategy_name} — {ticker_clean} 回測結果")
                c1, c2, c3, c4, c5 = st.columns(5)
                c1.metric("總報酬率", f"{result.total_return * 100:.2f}%")
                c2.metric("年化報酬率", f"{result.annualized_return * 100:.2f}%")
                c3.metric("夏普比率", f"{result.sharpe_ratio:.3f}")
                c4.metric("最大回撤", f"{result.max_drawdown * 100:.2f}%")
                c5.metric("勝率", f"{result.win_rate * 100:.1f}%")
                cost_note = (
                    f"手續費 {commission_rate*100:.4f}% + 滑點 {slippage_bps}bps，"
                    f"累計成本拖累 {result.total_cost_pct * 100:.2f}%"
                    if (commission_rate > 0 or slippage_bps > 0) else "不含交易成本"
                )
                st.caption(f"交易次數：{result.num_trades} 次 ｜ {cost_note}")

                eq = result.equity_curve.reset_index()
                eq.columns = ["Date", "Equity"]
                fig_eq = go.Figure(go.Scatter(
                    x=eq["Date"], y=eq["Equity"],
                    fill="tozeroy", mode="lines",
                    name="資產曲線", line=dict(color="royalblue"),
                ))
                fig_eq.update_layout(
                    title=f"資產曲線（初始 {base_currency} {initial_capital:,}）",
                    xaxis_title="日期", yaxis_title=f"資產價值 ({base_currency})",
                    height=400,
                )
                st.plotly_chart(fig_eq, use_container_width=True)

                roll_max = result.equity_curve.cummax()
                drawdown = (result.equity_curve - roll_max) / roll_max * 100
                dd_df = drawdown.reset_index()
                dd_df.columns = ["Date", "Drawdown"]
                fig_dd = go.Figure(go.Scatter(
                    x=dd_df["Date"], y=dd_df["Drawdown"],
                    fill="tozeroy", mode="lines",
                    line=dict(color="tomato"), name="回撤",
                ))
                fig_dd.update_layout(title="回撤曲線 (%)", height=250, xaxis_title="日期")
                st.plotly_chart(fig_dd, use_container_width=True)

                if not result.trades.empty:
                    with st.expander(f"交易紀錄（共 {len(result.trades)} 筆）"):
                        trades_display = result.trades.copy()
                        trades_display["return"] = trades_display["return"].apply(lambda x: f"{x*100:.2f}%")
                        st.dataframe(trades_display, use_container_width=True, hide_index=True)

            except Exception as e:
                st.error(f"回測失敗：{e}")

        if result is not None:
            st.subheader("LLM 策略評估")
            bt_results = {
                "total_return": result.total_return,
                "annualized_return": result.annualized_return,
                "sharpe": result.sharpe_ratio,
                "max_drawdown": result.max_drawdown,
                "win_rate": result.win_rate,
                "num_trades": result.num_trades,
            }
            _stream_llm_strategy(ticker_clean, result.strategy_name, bt_results, model_mode, ticker=ticker_clean)

# ── Portfolio backtest ────────────────────────────────────────────────────────
if run_btn and mode == "投資組合":
    if not portfolio_weights:
        st.warning("請設定投資組合（至少一檔股票）。")
    else:
        st.markdown("---")
        _weights_display = " | ".join(
            f"{t} {w / sum(portfolio_weights.values()) * 100:.1f}%"
            for t, w in portfolio_weights.items()
        )
        port_result = None
        with st.spinner(f"回測投資組合 — {STRATEGY_NAMES[strategy]}..."):
            try:
                from src.portfolio.backtester import run_portfolio_backtest

                port_result = run_portfolio_backtest(
                    weights=portfolio_weights,
                    strategy=strategy,
                    period=period,
                    base_currency=base_currency,
                    initial_capital=initial_capital,
                    commission_rate=commission_rate,
                    slippage_bps=slippage_bps,
                )

                st.subheader(f"{port_result.strategy_name} — 投資組合回測結果")
                st.caption(_weights_display)

                c1, c2, c3, c4 = st.columns(4)
                c1.metric("總報酬率", f"{port_result.total_return * 100:.2f}%")
                c2.metric("年化報酬率", f"{port_result.annualized_return * 100:.2f}%")
                c3.metric("夏普比率", f"{port_result.sharpe_ratio:.3f}")
                c4.metric("最大回撤", f"{port_result.max_drawdown * 100:.2f}%")

                # Combined equity curve
                eq = port_result.equity_curve.reset_index()
                eq.columns = ["Date", "Equity"]
                fig_eq = go.Figure(go.Scatter(
                    x=eq["Date"], y=eq["Equity"],
                    fill="tozeroy", mode="lines",
                    name="組合資產曲線", line=dict(color="royalblue"),
                ))
                fig_eq.update_layout(
                    title=f"投資組合資產曲線（初始 {base_currency} {initial_capital:,}）",
                    xaxis_title="日期", yaxis_title=f"資產價值 ({base_currency})",
                    height=400,
                )
                st.plotly_chart(fig_eq, use_container_width=True)

                # Drawdown
                roll_max = port_result.equity_curve.cummax()
                drawdown = (port_result.equity_curve - roll_max) / roll_max * 100
                dd_df = drawdown.reset_index()
                dd_df.columns = ["Date", "Drawdown"]
                fig_dd = go.Figure(go.Scatter(
                    x=dd_df["Date"], y=dd_df["Drawdown"],
                    fill="tozeroy", mode="lines",
                    line=dict(color="tomato"), name="回撤",
                ))
                fig_dd.update_layout(title="回撤曲線 (%)", height=250, xaxis_title="日期")
                st.plotly_chart(fig_dd, use_container_width=True)

                # Per-stock breakdown
                if port_result.per_stock:
                    with st.expander("各成分股回測明細"):
                        rows = []
                        for t, r in port_result.per_stock.items():
                            rows.append({
                                "股票": t,
                                "權重": f"{port_result.weights.get(t, 0) * 100:.1f}%",
                                "總報酬": f"{r.total_return * 100:.2f}%",
                                "年化報酬": f"{r.annualized_return * 100:.2f}%",
                                "夏普比率": f"{r.sharpe_ratio:.3f}",
                                "最大回撤": f"{r.max_drawdown * 100:.2f}%",
                                "勝率": f"{r.win_rate * 100:.1f}%",
                                "交易次數": r.num_trades,
                            })
                        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

                        # Overlay equity curves for each stock
                        fig_overlay = go.Figure()
                        for t, r in port_result.per_stock.items():
                            _eq = r.equity_curve.reset_index()
                            _eq.columns = ["Date", "Equity"]
                            fig_overlay.add_trace(go.Scatter(
                                x=_eq["Date"], y=_eq["Equity"],
                                mode="lines", name=t,
                            ))
                        fig_overlay.update_layout(
                            title="各成分股資產曲線對比（初始 100）",
                            xaxis_title="日期", yaxis_title="資產價值",
                            height=350,
                        )
                        st.plotly_chart(fig_overlay, use_container_width=True)

            except Exception as e:
                st.error(f"回測失敗：{e}")

        if port_result is not None:
            st.subheader("LLM 策略評估")
            _ticker_label = f"投資組合（{'、'.join(port_result.tickers)}）"
            bt_results = {
                "total_return": port_result.total_return,
                "annualized_return": port_result.annualized_return,
                "sharpe": port_result.sharpe_ratio,
                "max_drawdown": port_result.max_drawdown,
                "win_rate": 0,
                "num_trades": 0,
            }
            _stream_llm_strategy(_ticker_label, port_result.strategy_name, bt_results, model_mode)
