import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

st.set_page_config(page_title="投資組合最佳化 | FinSage", page_icon="🗂️", layout="wide")
st.title("🗂️ 投資組合最佳化")

# ── Sidebar controls ──────────────────────────────────────────────────────────
with st.sidebar:
    st.header("組合設定")
    tickers_input = st.text_area(
        "輸入股票代號（每行一個）",
        value="2330.TW\n2317.TW\n0050.TW\nAAPL\nMSFT",
        height=150,
    )
    method = st.selectbox(
        "最佳化方法",
        ["max_sharpe", "min_volatility", "risk_parity", "equal_weight"],
        format_func=lambda x: {
            "max_sharpe": "最大夏普比率",
            "min_volatility": "最小波動率",
            "risk_parity": "風險平價",
            "equal_weight": "等權重",
        }[x],
    )
    period = st.selectbox("回測期間", ["1y", "2y", "3y"], index=1)
    base_currency = st.selectbox("基準幣別", ["TWD", "USD"], index=0)
    risk_free = st.number_input("無風險利率", value=0.02, min_value=0.0, max_value=0.2, step=0.005, format="%.3f")
    portfolio_value = st.number_input("組合總金額（0=不計算）", value=1_000_000, min_value=0, step=100_000)
    model_mode = st.radio(
        "使用模型",
        ["base", "base_3b"],
        index=0,
        format_func=lambda x: {"base": "Qwen2.5-7B-Instruct", "base_3b": "Qwen2.5-3B-Instruct"}[x],
    )
    optimize_btn = st.button("開始最佳化", type="primary", use_container_width=True)

tickers = [t.strip().upper() for t in tickers_input.strip().splitlines() if t.strip()]

# ── Correlation heatmap ───────────────────────────────────────────────────────
if len(tickers) >= 2:
    _corr_key = f"corr_{'_'.join(sorted(tickers))}_{period}"
    if st.button("計算相關性熱圖"):
        with st.spinner("計算相關性..."):
            try:
                from src.portfolio.optimizer import correlation_matrix
                _corr = correlation_matrix(tickers, period=period, base_currency=base_currency)
                st.session_state["corr_data"] = {"key": _corr_key, "matrix": _corr}
            except Exception as e:
                st.warning(f"相關性計算失敗：{e}")

    if st.session_state.get("corr_data", {}).get("key") == _corr_key:
        _corr_to_show = st.session_state["corr_data"]["matrix"]
        fig_corr = px.imshow(
            _corr_to_show, text_auto=".2f", color_continuous_scale="RdBu_r",
            zmin=-1, zmax=1, title="股票報酬相關性矩陣",
        )
        fig_corr.update_layout(height=400)
        st.plotly_chart(fig_corr, use_container_width=True)

# ── Optimization results ──────────────────────────────────────────────────────
if optimize_btn and len(tickers) >= 2:
    st.markdown("---")
    with st.spinner(f"執行{method}最佳化..."):
        try:
            from src.portfolio.optimizer import optimize_portfolio, efficient_frontier_data

            result = optimize_portfolio(
                tickers=tickers,
                method=method,
                period=period,
                base_currency=base_currency,
                risk_free_rate=risk_free,
                portfolio_value=portfolio_value if portfolio_value > 0 else None,
            )

            # Key metrics
            m1, m2, m3 = st.columns(3)
            m1.metric("預期年化報酬", f"{result.expected_annual_return * 100:.2f}%")
            m2.metric("年化波動率", f"{result.annual_volatility * 100:.2f}%")
            m3.metric("夏普比率", f"{result.sharpe_ratio:.3f}")

            col_pie, col_bar = st.columns(2)

            # Pie chart
            weights_df = pd.DataFrame({
                "ticker": list(result.weights.keys()),
                "weight": [v * 100 for v in result.weights.values()],
            })
            weights_df = weights_df[weights_df["weight"] > 0.01]
            with col_pie:
                fig_pie = px.pie(weights_df, values="weight", names="ticker",
                                 title="最佳化配置比例", hole=0.35)
                st.plotly_chart(fig_pie, use_container_width=True)

            # Bar chart
            with col_bar:
                fig_bar = px.bar(weights_df, x="ticker", y="weight",
                                 title="各股票權重 (%)", labels={"weight": "比重 (%)"},
                                 color="weight", color_continuous_scale="Blues")
                st.plotly_chart(fig_bar, use_container_width=True)

            # Discrete allocation
            if result.discrete_allocation:
                st.subheader(f"建議持股股數 (總金額 {base_currency} {portfolio_value:,})")
                alloc = result.discrete_allocation["allocation"]
                leftover = result.discrete_allocation["leftover"]
                alloc_df = pd.DataFrame([
                    {"股票": t, "股數": n} for t, n in alloc.items()
                ])
                st.dataframe(alloc_df, use_container_width=True, hide_index=True)
                st.caption(f"剩餘現金：{base_currency} {leftover:,.2f}")

            # Efficient frontier
            st.subheader("有效前緣")
            with st.spinner("計算有效前緣..."):
                try:
                    ef_df = efficient_frontier_data(tickers, period=period, base_currency=base_currency)
                    fig_ef = go.Figure()
                    fig_ef.add_trace(go.Scatter(
                        x=ef_df["volatility"] * 100, y=ef_df["return"] * 100,
                        mode="lines", name="有效前緣",
                        line=dict(color="royalblue", width=2),
                    ))
                    fig_ef.add_trace(go.Scatter(
                        x=[result.annual_volatility * 100],
                        y=[result.expected_annual_return * 100],
                        mode="markers", name="目前組合",
                        marker=dict(color="red", size=12, symbol="star"),
                    ))
                    fig_ef.update_layout(
                        title="有效前緣曲線",
                        xaxis_title="年化波動率 (%)",
                        yaxis_title="預期年化報酬 (%)",
                        height=400,
                    )
                    st.plotly_chart(fig_ef, use_container_width=True)
                except Exception as e:
                    st.warning(f"有效前緣計算失敗：{e}")

            # Save optimized portfolio to session_state for Backtesting page
            st.session_state["optimized_portfolio"] = {
                "tickers": tickers,
                "weights": result.weights,
                "method": method,
                "base_currency": base_currency,
            }

            # LLM analysis — streaming with step-by-step status
            st.subheader("LLM 投資組合分析")
            _llm_text = None
            try:
                from src.llm.model_manager import trim_to_complete_sentence
                from src.llm.analyzer import _ingest_if_needed
                from src.rag.retriever import retrieve_compressed
                from src.llm.prompts import portfolio_analysis_prompt
                from frontend.model_cache import get_model_manager
                model_manager = get_model_manager()

                _metrics = {
                    "expected_return": result.expected_annual_return,
                    "volatility": result.annual_volatility,
                    "sharpe_ratio": result.sharpe_ratio,
                    "max_drawdown": 0,
                }

                with st.status("🔄 LLM 分析準備中...", expanded=True) as _llm_status:
                    if model_manager.is_loaded and model_manager.active_mode == model_mode:
                        st.write("✅ 語言模型已就緒")
                    else:
                        st.write("⏳ 載入語言模型...")
                        model_manager.load(model_mode)

                    st.write("📊 計算相關性矩陣...")
                    try:
                        from src.portfolio.optimizer import correlation_matrix as _corr_fn
                        _corr_key = f"corr_{'_'.join(sorted(tickers))}_{period}"
                        if st.session_state.get("corr_data", {}).get("key") == _corr_key:
                            _corr_df = st.session_state["corr_data"]["matrix"]
                        else:
                            _corr_df = _corr_fn(tickers, period=period, base_currency=base_currency)
                        _corr_cols = list(_corr_df.columns)
                        _corr_pairs = [
                            f"{_corr_cols[i]}-{_corr_cols[j]}: {_corr_df.iloc[i, j]:.2f}"
                            for i in range(len(_corr_cols))
                            for j in range(i + 1, len(_corr_cols))
                        ]
                        _metrics["correlation_note"] = "，".join(_corr_pairs)
                    except Exception:
                        _metrics["correlation_note"] = "計算失敗"

                    _all_ctx = []
                    for _t in tickers:
                        st.write(f"📰 擷取 {_t} 新聞...")
                        _ingest_if_needed(_t, max_articles=5)
                        _ctx = retrieve_compressed(f"{_t} 投資分析", ticker=_t, n_results=3)
                        _all_ctx.append(_ctx.context_text)
                    st.write("🔍 RAG 語義搜尋完成，建構 Prompt...")
                    _prompt = portfolio_analysis_prompt(
                        tickers=tickers,
                        weights=result.weights,
                        metrics=_metrics,
                        context="\n\n---\n\n".join(_all_ctx),
                    )
                    _llm_status.update(label="✅ 前置完成，LLM 生成中...", state="running")

                from frontend.render_utils import render_llm_output, llm_stats
                import time as _time
                llm_placeholder = st.empty()
                _stream = model_manager.generate_stream(_prompt)
                _llm_text = ""
                _t0 = _time.time()
                for _tok in _stream:
                    _llm_text += _tok
                    llm_placeholder.markdown(_llm_text + "▌")
                _elapsed = _time.time() - _t0
                _llm_text = trim_to_complete_sentence(_llm_text)
                render_llm_output(_llm_text, llm_placeholder)
                llm_stats(len(_llm_text), _elapsed)
                _llm_status.update(label="✅ 分析完成", state="complete")

            except Exception as e:
                st.warning(f"LLM 分析失敗：{e}")

            # Save portfolio snapshot to DB (non-critical — must not interrupt the user)
            try:
                from src.db.database import SessionLocal, init_db
                from src.db import crud as _crud
                init_db()
                with SessionLocal() as _db:
                    _crud.save_portfolio(
                        _db,
                        method=method,
                        tickers=tickers,
                        weights=result.weights,
                        expected_annual_return=result.expected_annual_return,
                        annual_volatility=result.annual_volatility,
                        sharpe_ratio=result.sharpe_ratio,
                        base_currency=base_currency,
                        llm_analysis=_llm_text,
                    )
            except Exception:
                pass

        except Exception as e:
            st.error(f"最佳化失敗：{e}")

elif optimize_btn:
    st.warning("請至少輸入 2 個股票代號")
