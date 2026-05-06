import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd

st.set_page_config(page_title="股票分析 | FinSage", page_icon="📊", layout="wide")
st.title("📊 個股 AI 深度分析")

# ── Sidebar controls ──────────────────────────────────────────────────────────
with st.sidebar:
    st.header("分析設定")
    ticker_input = st.text_input(
        "股票代號",
        value=st.session_state.get("nav_ticker", st.session_state.get("quick_ticker", "2330.TW")),
        help="台股加 .TW，美股直接輸入，港股加 .HK",
    )
    model_mode = st.radio(
        "使用模型",
        ["base", "base_3b"],
        index=0,
        format_func=lambda x: {"base": "Qwen2.5-7B-Instruct", "base_3b": "Qwen2.5-3B-Instruct"}[x],
    )
    max_articles = st.slider("爬取新聞數量", 5, 30, 10)
    period = st.selectbox("價格歷史區間", ["3mo", "6mo", "1y", "2y"], index=2)
    base_currency = st.selectbox("計價幣別", ["TWD", "USD", "HKD", "JPY"], index=0)
    analyze_btn = st.button("開始分析", type="primary", use_container_width=True)

ticker = ticker_input.strip().upper()

# ── Price chart ───────────────────────────────────────────────────────────────
if ticker:
    with st.spinner(f"載入 {ticker} 價格資料..."):
        try:
            from src.data.stock_fetcher import fetch_price_history, fetch_stock_info
            from src.analysis.technical import compute_indicators

            history = fetch_price_history(ticker, period=period, base_currency=base_currency)
            df = history.df.reset_index()
            df.columns = [str(c) for c in df.columns]
            date_col = df.columns[0]

            info = fetch_stock_info(ticker, base_currency=base_currency)

            col1, col2, col3, col4, col5 = st.columns(5)
            col1.metric("公司名稱", info.name)
            col2.metric(f"現價 ({base_currency})", f"{info.current_price:,.2f}")
            col3.metric("本益比", f"{info.pe_ratio:.1f}" if info.pe_ratio else "N/A")
            col4.metric("市值", f"{info.market_cap/1e8:,.1f} 億")
            col5.metric("殖利率", f"{info.dividend_yield*100:.2f}%" if info.dividend_yield else "N/A")

            # Candlestick chart
            fig = go.Figure()
            fig.add_trace(go.Candlestick(
                x=df[date_col],
                open=df["Open"], high=df["High"],
                low=df["Low"], close=df["Close"],
                name="K線",
            ))

            # Add MA lines
            df_ind = compute_indicators(history.df).reset_index()
            df_ind.columns = [str(c) for c in df_ind.columns]
            sma20_col = next((c for c in df_ind.columns if "sma_20" in c.lower()), None)
            sma60_col = next((c for c in df_ind.columns if "sma_60" in c.lower()), None)
            if sma20_col:
                fig.add_trace(go.Scatter(x=df_ind[date_col], y=df_ind[sma20_col],
                                         name="SMA20", line=dict(color="orange", width=1)))
            if sma60_col:
                fig.add_trace(go.Scatter(x=df_ind[date_col], y=df_ind[sma60_col],
                                         name="SMA60", line=dict(color="blue", width=1)))

            fig.update_layout(
                title=f"{info.name} ({ticker}) — {base_currency}",
                xaxis_title="日期", yaxis_title=f"價格 ({base_currency})",
                height=450, xaxis_rangeslider_visible=False,
            )
            st.plotly_chart(fig, use_container_width=True)

            # Volume chart
            vol_fig = go.Figure(go.Bar(
                x=df[date_col], y=df.get("Volume", df.get("volume", [])),
                name="成交量", marker_color="rgba(99,110,250,0.5)",
            ))
            vol_fig.update_layout(height=300, title="成交量", xaxis_title="日期")
            st.plotly_chart(vol_fig, use_container_width=True)

        except Exception as e:
            st.error(f"載入資料失敗：{e}")

# ── AI Analysis ───────────────────────────────────────────────────────────────
if analyze_btn and ticker:
    st.markdown("---")
    st.subheader(f"AI 分析報告 — {ticker} [{model_mode} 模型]")

    col_news, col_report = st.columns([1, 2])

    with col_news:
        st.markdown("#### 近期新聞情緒")
        with st.spinner("爬取新聞中..."):
            try:
                from src.data.news_scraper import fetch_news_for_ticker
                from src.analysis.sentiment import analyze_news_sentiment, sentiment_to_emoji
                articles = fetch_news_for_ticker(ticker, max_articles=max_articles)
                sentiment = analyze_news_sentiment(articles)
                st.metric("情緒分析", sentiment_to_emoji(sentiment.label),
                          f"分數 {sentiment.score:+.2f}")
                for a in articles[:8]:
                    date_str = a.published_at.strftime("%m/%d") if a.published_at else "?"
                    st.markdown(f"- `{date_str}` [{a.title[:40]}...]({a.url})")
            except Exception as e:
                st.warning(f"新聞載入失敗：{e}")

    with col_report:
        st.markdown("#### LLM 分析報告")
        try:
            from src.llm.model_manager import trim_to_complete_sentence
            from src.llm.analyzer import _ingest_if_needed
            from src.rag.retriever import retrieve_compressed
            from src.analysis.technical import compute_technical_summary_compact
            from src.llm.prompts import stock_analysis_structured_prompt
            from src.llm.structured_output import parse_structured_output, strip_rating_block
            from frontend.model_cache import get_model_manager
            model_manager = get_model_manager()

            with st.status("🔄 AI 分析準備中...", expanded=True) as llm_status:
                if model_manager.is_loaded and model_manager.active_mode == model_mode:
                    st.write("✅ 語言模型已就緒")
                else:
                    st.write("⏳ 載入語言模型...")
                    model_manager.load(model_mode)

                st.write("📰 擷取並索引新聞資料...")
                _ingest_if_needed(ticker, max_articles)

                st.write("📊 計算技術指標...")
                try:
                    tech_summary = compute_technical_summary_compact(history.df)
                except Exception:
                    tech_summary = "技術指標計算失敗"
                try:
                    _stock_name = info.name
                    _base_currency_llm = info.base_currency
                except Exception:
                    _stock_name = ticker
                    _base_currency_llm = base_currency

                st.write("🔍 RAG 語義搜尋...")
                context = retrieve_compressed(
                    f"{ticker} {_stock_name} 投資分析", ticker=ticker
                )

                prompt = stock_analysis_structured_prompt(
                    ticker=ticker,
                    stock_name=_stock_name,
                    context=context.context_text,
                    technical_summary=tech_summary,
                    base_currency=_base_currency_llm,
                )
                llm_status.update(label="✅ 前置完成，LLM 生成中...", state="running")

            from frontend.render_utils import render_llm_output, llm_stats
            import time as _time
            report_placeholder = st.empty()
            stream_gen = model_manager.generate_stream(prompt)
            full_text = ""
            _t0 = _time.time()
            for token in stream_gen:
                full_text += token
                report_placeholder.markdown(full_text + "▌")
            _elapsed = _time.time() - _t0
            full_text = trim_to_complete_sentence(full_text)

            # Parse structured rating from the generated text
            rating = parse_structured_output(full_text)
            display_text = strip_rating_block(full_text) if rating else full_text
            render_llm_output(display_text, report_placeholder)
            llm_stats(len(display_text), _elapsed)
            llm_status.update(label="✅ 分析完成", state="complete")

            # Structured rating card
            if rating:
                st.markdown("---")
                st.markdown("#### 投資評級摘要")
                rc1, rc2, rc3 = st.columns([1, 1, 2])
                rc1.markdown(
                    f"<div style='background:{rating.rating_color};color:white;"
                    f"padding:12px 16px;border-radius:8px;text-align:center;"
                    f"font-size:1.3rem;font-weight:700'>{rating.rating}</div>",
                    unsafe_allow_html=True,
                )
                rc2.metric("信心指數", f"{rating.confidence_pct}%")
                rc2.markdown(
                    f"**風險等級：** <span style='color:{rating.risk_color};"
                    f"font-weight:600'>{rating.risk_level}</span>",
                    unsafe_allow_html=True,
                )
                with rc3:
                    tp_str = (f"{rating.target_price:,.1f} {rating.currency}"
                              if rating.target_price else "—")
                    sl_str = (f"{rating.stop_loss:,.1f} {rating.currency}"
                              if rating.stop_loss else "—")
                    st.markdown(
                        f"**目標價：** {tp_str}　｜　**止損：** {sl_str}　｜　**週期：** {rating.time_horizon}"
                    )
                    if rating.key_catalysts:
                        st.markdown("**催化劑：** " + "、".join(f"✅ {c}" for c in rating.key_catalysts))
                    if rating.key_risks:
                        st.markdown("**主要風險：** " + "、".join(f"⚠️ {r}" for r in rating.key_risks))

            # Save analysis to DB (non-critical — must not interrupt the user)
            try:
                from src.db.database import SessionLocal, init_db
                from src.db import crud as _crud
                init_db()
                try:
                    _score = sentiment.score
                    _label = sentiment.label
                except NameError:
                    _score = _label = None
                with SessionLocal() as _db:
                    _crud.save_analysis(
                        _db, ticker=ticker, model_mode=model_mode,
                        report=display_text, technical_summary=tech_summary,
                        sentiment_score=_score, sentiment_label=_label,
                    )
            except Exception:
                pass

            with st.expander("RAG 檢索依據"):
                for i, chunk in enumerate(context.chunks, 1):
                    meta = chunk.get("metadata", {})
                    st.markdown(f"**[{i}]** {meta.get('title','')[:60]}  "
                                f"*分數: {chunk.get('score',0):.3f}*")
                    st.caption(chunk.get("content","")[:200])
                    st.divider()

        except Exception as e:
            st.error(f"分析失敗：{e}")

    # Recent history for this ticker
    st.markdown("---")
    with st.expander(f"查看 {ticker} 歷史分析紀錄"):
        from src.db.database import SessionLocal, init_db
        from src.db import crud as _crud
        init_db()
        try:
            with SessionLocal() as _db:
                _history = _crud.get_analysis_history(_db, ticker=ticker, limit=5)
            if _history:
                for _r in _history:
                    _ts = _r.created_at.strftime("%Y-%m-%d %H:%M") if _r.created_at else "—"
                    st.markdown(f"**[{_ts}] {_r.model_mode}**")
                    _preview = _r.report[:400] + "..." if len(_r.report) > 400 else _r.report
                    from frontend.render_utils import render_llm_output as _render
                    _render(_preview)
                    st.divider()
            else:
                st.info("尚無歷史紀錄")
        except Exception as _e:
            st.warning(f"無法載入歷史紀錄：{_e}")
