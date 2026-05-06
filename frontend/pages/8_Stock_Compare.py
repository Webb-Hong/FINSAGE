import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd

from frontend.render_utils import render_llm_output, llm_stats

st.set_page_config(page_title="多股比較 | FinSage", page_icon="🔍", layout="wide")
st.title("🔍 多股比較分析")
st.caption("同時比較多支股票的價格走勢、基本面指標與 AI 綜合評估")

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("比較設定")
    tickers_raw = st.text_area(
        "股票代號（逗號或換行分隔）",
        value="2330.TW, AAPL, MSFT",
        height=100,
        help="最多 6 支；台股加 .TW，港股加 .HK，美股直接輸入",
    )
    period = st.selectbox("價格歷史區間", ["3mo", "6mo", "1y", "2y"], index=2)
    base_currency = st.selectbox("計價幣別", ["TWD", "USD", "HKD", "JPY"], index=0)
    compare_btn = st.button("開始比較", type="primary", use_container_width=True)

    st.markdown("---")
    st.subheader("AI 比較分析（選用）")
    run_ai = st.checkbox("啟用 AI 分析", value=False,
                          help="呼叫 LLM 生成比較報告，需要額外時間")
    model_mode = st.radio(
        "使用模型",
        ["base", "base_3b"],
        format_func=lambda x: {"base": "Qwen2.5-7B-Instruct",
                                "base_3b": "Qwen2.5-3B-Instruct"}[x],
        disabled=not run_ai,
    )
    max_articles = st.slider("爬取新聞數量（每支）", 3, 10, 5, disabled=not run_ai)

# ── Parse tickers ─────────────────────────────────────────────────────────────
import re as _re
tickers: list[str] = [
    t.strip().upper()
    for t in _re.split(r"[,\n]+", tickers_raw)
    if t.strip()
][:6]

if not compare_btn:
    st.info("請在左側輸入股票代號後點擊「開始比較」。")
    st.stop()

if len(tickers) < 2:
    st.error("請至少輸入 2 支股票代號。")
    st.stop()

# ── Load data ─────────────────────────────────────────────────────────────────
from src.data.stock_fetcher import fetch_price_history, fetch_stock_info
from src.analysis.technical import compute_indicators, get_signal

price_data: dict[str, pd.DataFrame] = {}
info_data: dict = {}
failed: list[str] = []

with st.spinner("載入股票資料中..."):
    for t in tickers:
        try:
            hist = fetch_price_history(t, period=period, base_currency=base_currency)
            df = hist.df.reset_index()
            df.columns = [str(c) for c in df.columns]
            price_data[t] = df
            info_data[t] = fetch_stock_info(t, base_currency=base_currency)
        except Exception as e:
            failed.append(t)
            st.warning(f"無法載入 {t}：{e}")

valid_tickers = [t for t in tickers if t not in failed]
if len(valid_tickers) < 2:
    st.error("有效股票數量不足，請檢查代號後重試。")
    st.stop()

# ── Section 1: Metrics comparison ─────────────────────────────────────────────
st.subheader("📋 基本面指標比較")

rows = []
for t in valid_tickers:
    inf = info_data[t]
    rows.append({
        "代號": t,
        "名稱": inf.name,
        f"現價 ({base_currency})": f"{inf.current_price:,.2f}",
        "本益比": f"{inf.pe_ratio:.1f}" if inf.pe_ratio else "—",
        f"市值 (億{base_currency})": f"{inf.market_cap/1e8:,.1f}" if inf.market_cap else "—",
        "殖利率": f"{inf.dividend_yield*100:.2f}%" if inf.dividend_yield else "—",
        f"52W高 ({base_currency})": f"{inf.fifty_two_week_high:,.2f}",
        f"52W低 ({base_currency})": f"{inf.fifty_two_week_low:,.2f}",
    })
st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

# ── Section 2: Normalized price chart ─────────────────────────────────────────
st.subheader("📈 累積報酬率走勢（歸一化至 100）")

fig_price = go.Figure()
for t in valid_tickers:
    df = price_data[t]
    date_col = df.columns[0]
    close_vals = df["Close"] if "Close" in df.columns else df.get("close", pd.Series())
    if close_vals.empty:
        continue
    normalized = close_vals / close_vals.iloc[0] * 100
    name = info_data[t].name if t in info_data else t
    fig_price.add_trace(go.Scatter(
        x=df[date_col], y=normalized,
        mode="lines", name=f"{name} ({t})",
        hovertemplate="%{x|%Y-%m-%d}<br>%{y:.2f}<extra></extra>",
    ))

fig_price.update_layout(
    height=420,
    xaxis_title="日期",
    yaxis_title="相對表現（基準=100）",
    hovermode="x unified",
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
    xaxis_rangeslider_visible=False,
)
st.plotly_chart(fig_price, use_container_width=True)

# ── Section 3: Correlation heatmap + Technical table ──────────────────────────
col_heat, col_tech = st.columns([1, 1])

with col_heat:
    st.subheader("🔗 收益率相關性")
    # Build returns matrix
    closes = {}
    for t in valid_tickers:
        df = price_data[t]
        close_col = "Close" if "Close" in df.columns else "close"
        if close_col in df.columns:
            closes[t] = df[close_col].values
    if len(closes) >= 2:
        min_len = min(len(v) for v in closes.values())
        returns_df = pd.DataFrame(
            {t: pd.Series(v[:min_len]).pct_change() for t, v in closes.items()}
        ).dropna()
        corr = returns_df.corr()
        fig_corr = px.imshow(
            corr,
            text_auto=".2f",
            color_continuous_scale="RdYlGn",
            zmin=-1, zmax=1,
            aspect="auto",
        )
        fig_corr.update_layout(height=350, margin=dict(t=20, b=20, l=20, r=20))
        st.plotly_chart(fig_corr, use_container_width=True)
    else:
        st.info("資料不足，無法計算相關性。")

with col_tech:
    st.subheader("📊 技術指標速覽")
    tech_rows = []
    for t in valid_tickers:
        df = price_data[t]
        try:
            # Rebuild a DF with proper column names for compute_indicators
            ohlcv = df.rename(columns={df.columns[0]: "Date"}).set_index("Date")
            df_ind = compute_indicators(ohlcv)
            sig = get_signal(df_ind)

            latest = df_ind.iloc[-1]
            rsi_col = next((c for c in df_ind.columns if c.startswith("rsi_")), None)
            rsi_val = f"{latest[rsi_col]:.1f}" if rsi_col else "—"

            macd_col = next((c for c in df_ind.columns
                             if c.startswith("macd_") and "s" not in c and "h" not in c), None)
            macds_col = next((c for c in df_ind.columns if "macds_" in c), None)
            if macd_col and macds_col:
                macd_sig = "多頭↑" if latest[macd_col] > latest[macds_col] else "空頭↓"
            else:
                macd_sig = "—"

            sma20_col = next((c for c in df_ind.columns if "sma_20" in c), None)
            close_col = "close" if "close" in df_ind.columns else "Close"
            if sma20_col and close_col in df_ind.columns:
                price_vs_sma = "↑ 均線上" if latest[close_col] > latest[sma20_col] else "↓ 均線下"
            else:
                price_vs_sma = "—"

            tech_rows.append({
                "代號": t,
                "RSI(14)": rsi_val,
                "MACD 訊號": macd_sig,
                "vs SMA20": price_vs_sma,
            })
        except Exception:
            tech_rows.append({"代號": t, "RSI(14)": "—", "MACD 訊號": "—", "vs SMA20": "—"})

    st.dataframe(pd.DataFrame(tech_rows), use_container_width=True, hide_index=True)

# ── Section 4: Volume comparison bar ─────────────────────────────────────────
with st.expander("📦 近期成交量比較"):
    fig_vol = go.Figure()
    for t in valid_tickers:
        df = price_data[t]
        date_col = df.columns[0]
        vol_col = next((c for c in df.columns if "volume" in c.lower()), None)
        if vol_col:
            name = info_data[t].name if t in info_data else t
            fig_vol.add_trace(go.Scatter(
                x=df[date_col], y=df[vol_col],
                mode="lines", name=f"{name} ({t})",
                hovertemplate="%{x|%Y-%m-%d}<br>%{y:,.0f}<extra></extra>",
            ))
    fig_vol.update_layout(height=300, xaxis_title="日期", yaxis_title="成交量",
                          hovermode="x unified")
    st.plotly_chart(fig_vol, use_container_width=True)

# ── Section 5: AI comparison ──────────────────────────────────────────────────
if run_ai:
    st.markdown("---")
    st.subheader("🤖 AI 比較分析報告")

    try:
        from src.llm.prompts import stock_compare_prompt
        from src.llm.model_manager import trim_to_complete_sentence
        from src.llm.analyzer import _ingest_if_needed
        from src.rag.retriever import retrieve_compressed
        from frontend.model_cache import get_model_manager
        model_manager = get_model_manager()

        with st.status("🔄 AI 分析準備中...", expanded=True) as ai_status:
            if not model_manager.is_loaded or model_manager.active_mode != model_mode:
                st.write("⏳ 載入語言模型...")
                model_manager.load(model_mode)
            else:
                st.write("✅ 語言模型已就緒")

            # Ingest news for all tickers
            st.write("📰 擷取各股票新聞...")
            all_contexts: list[str] = []
            tech_summaries: dict[str, str] = {}
            metrics: dict[str, dict] = {}

            for t in valid_tickers:
                try:
                    _ingest_if_needed(t, max_articles)
                    ctx = retrieve_compressed(f"{t} 投資分析", ticker=t, n_results=2)
                    if ctx.context_text:
                        all_contexts.append(f"【{t}】\n{ctx.context_text}")
                except Exception:
                    pass

                # Build metrics dict
                inf = info_data.get(t)
                metrics[t] = {
                    "price": inf.current_price if inf else None,
                    "pe_ratio": inf.pe_ratio if inf else None,
                    "market_cap": inf.market_cap if inf else None,
                    "dividend_yield": inf.dividend_yield if inf else None,
                }

                # Technical summary (compact)
                try:
                    from src.analysis.technical import compute_technical_summary_compact
                    hist_df = price_data[t].set_index(price_data[t].columns[0])
                    tech_summaries[t] = compute_technical_summary_compact(hist_df)
                except Exception:
                    tech_summaries[t] = "N/A"

            combined_context = "\n\n".join(all_contexts)
            stock_names = {t: info_data[t].name if t in info_data else t
                           for t in valid_tickers}

            prompt = stock_compare_prompt(
                tickers=valid_tickers,
                stock_names=stock_names,
                metrics=metrics,
                technical_summaries=tech_summaries,
                context=combined_context,
                base_currency=base_currency,
            )
            ai_status.update(label="✅ 前置完成，LLM 生成中...", state="running")

        placeholder = st.empty()
        answer = ""
        _t0 = time.time()
        for tok in model_manager.generate_stream(prompt, max_new_tokens=800):
            answer += tok
            placeholder.markdown(answer + "▌")
        _elapsed = time.time() - _t0
        answer = trim_to_complete_sentence(answer)
        render_llm_output(answer, placeholder)
        llm_stats(len(answer), _elapsed)
        ai_status.update(label="✅ 比較分析完成", state="complete")

    except Exception as e:
        st.error(f"AI 分析失敗：{e}")
