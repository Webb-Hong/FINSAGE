import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import streamlit as st
import plotly.graph_objects as go
import pandas as pd

from frontend.render_utils import render_llm_output, llm_stats

st.set_page_config(page_title="RAG 品質評估 | FinSage", page_icon="🔬", layout="wide")
st.title("🔬 RAG 品質評估")
st.caption("量化評估檢索增強生成（RAG）的三項核心品質指標")

# ── Metric descriptions ───────────────────────────────────────────────────────
with st.expander("指標說明", expanded=False):
    st.markdown("""
| 指標 | 說明 | 計算方式 |
|------|------|---------|
| 📊 **檢索相關性** | 檢索到的文件與查詢的相關程度 | ChromaDB 餘弦相似度的平均值 |
| 🔗 **回答忠實度** | 回答內容是否有充分依據檢索結果 | 回答向量 ↔ 上下文向量的語意相似度 |
| 🎯 **回答品質** | 回答對問題的針對性 | 回答向量 ↔ 問題向量的語意相似度 |

> 分數越高（接近 1.0）代表品質越佳；三項平均即為**綜合評分**。
    """)

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("評估設定")
    model_mode = st.radio(
        "使用模型",
        ["base", "base_3b"],
        format_func=lambda x: {"base": "Qwen2.5-7B-Instruct", "base_3b": "Qwen2.5-3B-Instruct"}[x],
    )
    max_articles = st.slider("爬取新聞數量", 3, 15, 5)
    st.markdown("---")
    st.subheader("🔀 檢索策略")
    use_hybrid = st.toggle("混合搜尋 (BM25 + Dense)", value=False,
                           help="開啟後以 BM25 + 向量搜尋經 RRF 合併，關閉則使用純向量搜尋")
    use_reranker = st.toggle("CrossEncoder Re-ranking", value=False,
                              disabled=not use_hybrid,
                              help="需先開啟混合搜尋；首次使用將下載 BAAI/bge-reranker-base (~280 MB)")
    if use_hybrid:
        dense_weight = st.slider("Dense 權重", 0.1, 0.9, 0.6, 0.1,
                                  help="RRF 中向量搜尋的權重（剩餘為 BM25）")
    else:
        dense_weight = 1.0
    st.markdown("---")
    if st.button("🗑️ 清除所有結果", use_container_width=True):
        for k in ("rag_single_result", "rag_batch_results"):
            st.session_state.pop(k, None)
        st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# Section 1 — 即時單筆評估
# ══════════════════════════════════════════════════════════════════════════════
with st.container(border=True):
    st.subheader("🔍 即時單筆評估")
    st.caption("針對單一股票與查詢問題，執行完整 RAG 擷取 → LLM 生成 → 品質評估")

    col_t, col_q = st.columns([1, 2])
    ticker_eval = col_t.text_input("股票代號", value="2330.TW", key="eval_ticker")
    query_eval = col_q.text_input(
        "評估問題",
        value="台積電近期財務表現與投資展望",
        key="eval_query",
    )
    eval_btn = st.button("執行評估", type="primary", key="eval_btn")

    if eval_btn and ticker_eval.strip() and query_eval.strip():
        ticker_clean = ticker_eval.strip().upper()
        answer_text = ""
        eval_result = None
        ctx = None

        with st.spinner("執行 RAG 評估中..."):
            try:
                from src.llm.analyzer import _ingest_if_needed
                from src.llm.model_manager import trim_to_complete_sentence
                from src.llm.prompts import stock_analysis_prompt
                from src.rag.evaluator import evaluate
                from src.rag.retriever import retrieve_compressed
                from src.rag.hybrid_retriever import retrieve_hybrid
                from frontend.model_cache import get_model_manager
                model_manager = get_model_manager()

                _ingest_if_needed(ticker_clean, max_articles=max_articles)
                if use_hybrid:
                    ctx = retrieve_hybrid(query_eval, ticker=ticker_clean, n_results=3,
                                          dense_weight=dense_weight, use_reranker=use_reranker)
                else:
                    ctx = retrieve_compressed(query_eval, ticker=ticker_clean, n_results=3)

                if not model_manager.is_loaded or model_manager.active_mode != model_mode:
                    model_manager.load(model_mode)

                prompt = stock_analysis_prompt(
                    ticker=ticker_clean,
                    stock_name=ticker_clean,
                    context=ctx.context_text,
                    technical_summary="（評估模式，略去技術指標）",
                )
            except Exception as e:
                st.error(f"準備失敗：{e}")
                st.stop()

        st.markdown("**生成回答：**")
        placeholder = st.empty()
        try:
            _t0 = time.time()
            _stream = model_manager.generate_stream(prompt, max_new_tokens=512)
            for _tok in _stream:
                answer_text += _tok
                placeholder.markdown(answer_text + "▌")
            _elapsed = time.time() - _t0
            answer_text = trim_to_complete_sentence(answer_text)
            render_llm_output(answer_text, placeholder)
            llm_stats(len(answer_text), _elapsed)
        except Exception as e:
            st.error(f"生成失敗：{e}")
            st.stop()

        try:
            eval_result = evaluate(query=query_eval, answer=answer_text, context=ctx)
        except Exception as e:
            st.warning(f"評估計算失敗：{e}")

        # Persist results
        retrieval_mode = ("混合搜尋" + (" + Rerank" if use_reranker else "")) if use_hybrid else "純向量搜尋"
        st.session_state["rag_single_result"] = {
            "ticker": ticker_clean,
            "query": query_eval,
            "answer": answer_text,
            "eval_result": eval_result,
            "ctx": ctx,
            "elapsed": _elapsed,
            "retrieval_mode": retrieval_mode,
        }

    # ── Always display stored single result ───────────────────────────────────
    if "rag_single_result" in st.session_state:
        _s = st.session_state["rag_single_result"]
        _er = _s.get("eval_result")
        _ctx = _s.get("ctx")

        _mode = _s.get("retrieval_mode", "純向量搜尋")
        st.markdown(f"**評估對象：** `{_s['ticker']}` ｜ **查詢：** {_s['query']} ｜ **搜尋策略：** {_mode}")
        st.divider()

        if _er:
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("📊 檢索相關性", f"{_er.context_relevance:.3f}")
            m2.metric("🔗 回答忠實度", f"{_er.answer_faithfulness:.3f}")
            m3.metric("🎯 回答品質", f"{_er.answer_relevance:.3f}")
            m4.metric("⭐ 綜合評分", f"{_er.overall_score():.3f}")

            def _gauge(value: float, title: str, color: str) -> go.Figure:
                fig = go.Figure(go.Indicator(
                    mode="gauge+number",
                    value=value,
                    number={"suffix": "", "font": {"size": 28}},
                    title={"text": title},
                    gauge={
                        "axis": {"range": [0, 1]},
                        "bar": {"color": color},
                        "steps": [
                            {"range": [0, 0.4], "color": "#fee2e2"},
                            {"range": [0.4, 0.7], "color": "#fef9c3"},
                            {"range": [0.7, 1.0], "color": "#dcfce7"},
                        ],
                        "threshold": {"line": {"color": "gray", "width": 2}, "thickness": 0.75, "value": 0.7},
                    },
                ))
                fig.update_layout(height=220, margin=dict(t=40, b=10, l=10, r=10))
                return fig

            gc1, gc2, gc3 = st.columns(3)
            gc1.plotly_chart(_gauge(_er.context_relevance, "檢索相關性", "#3b82f6"), use_container_width=True)
            gc2.plotly_chart(_gauge(_er.answer_faithfulness, "回答忠實度", "#8b5cf6"), use_container_width=True)
            gc3.plotly_chart(_gauge(_er.answer_relevance, "回答品質", "#10b981"), use_container_width=True)

            if _er.chunk_scores:
                with st.expander("各檢索區塊相關性分數"):
                    chunk_df = pd.DataFrame({
                        "區塊": [f"Chunk {i+1}" for i in range(len(_er.chunk_scores))],
                        "相關性分數": _er.chunk_scores,
                    })
                    fig_bar = go.Figure(go.Bar(
                        x=chunk_df["區塊"], y=chunk_df["相關性分數"],
                        marker_color=["#3b82f6" if s >= 0.7 else "#f59e0b" if s >= 0.4 else "#ef4444"
                                       for s in _er.chunk_scores],
                        text=[f"{s:.3f}" for s in _er.chunk_scores],
                        textposition="outside",
                    ))
                    fig_bar.update_layout(yaxis=dict(range=[0, 1], title="分數"), height=280,
                                          title="各區塊檢索相關性")
                    st.plotly_chart(fig_bar, use_container_width=True)

        if _ctx:
            with st.expander("檢索到的上下文內容"):
                for i, chunk in enumerate(_ctx.chunks, 1):
                    meta = chunk.get("metadata", {})
                    score = chunk.get("score", 0.0)
                    st.markdown(f"**[{i}]** {meta.get('title', '')[:60]}  *分數: {score:.3f}*")
                    st.caption(chunk.get("content", "")[:200])
                    st.divider()


# ══════════════════════════════════════════════════════════════════════════════
# Section 2 — 批次評估
# ══════════════════════════════════════════════════════════════════════════════
with st.container(border=True):
    st.subheader("📋 批次評估")
    st.caption("對預設測試問題集執行完整 RAG+LLM 評估，適合進行基準測試")

    with st.expander("查看預設測試問題集"):
        from src.rag.evaluator import DEFAULT_EVAL_QUERIES
        st.table(pd.DataFrame(DEFAULT_EVAL_QUERIES))

    batch_btn = st.button("執行批次評估（需要 LLM，耗時較長）", type="secondary", key="batch_btn")

    if batch_btn:
        st.warning("批次評估將呼叫 LLM 多次，預計需要 5~10 分鐘。請確認模型已載入。")
        progress = st.progress(0, text="準備中...")
        results_list = []

        try:
            from src.llm.analyzer import _ingest_if_needed
            from src.llm.model_manager import trim_to_complete_sentence
            from src.llm.prompts import stock_analysis_prompt
            from src.rag.evaluator import DEFAULT_EVAL_QUERIES, evaluate
            from src.rag.retriever import retrieve_compressed
            from frontend.model_cache import get_model_manager
            model_manager = get_model_manager()

            if not model_manager.is_loaded or model_manager.active_mode != model_mode:
                model_manager.load(model_mode)

            total = len(DEFAULT_EVAL_QUERIES)
            for idx, item in enumerate(DEFAULT_EVAL_QUERIES):
                ticker = item["ticker"].upper()
                query = item["query"]
                progress.progress(idx / total, text=f"[{idx+1}/{total}] {ticker} — {query[:30]}...")

                _ingest_if_needed(ticker, max_articles=max_articles)
                ctx = retrieve_compressed(query, ticker=ticker, n_results=3)
                prompt = stock_analysis_prompt(
                    ticker=ticker, stock_name=ticker,
                    context=ctx.context_text, technical_summary="（批次評估）",
                )
                answer = model_manager.generate(prompt, max_new_tokens=256)
                res = evaluate(query=query, answer=answer, context=ctx)
                results_list.append(res.to_dict())

            progress.progress(1.0, text="✅ 批次評估完成")
            st.session_state["rag_batch_results"] = results_list

        except Exception as e:
            st.error(f"批次評估失敗：{e}")

    # ── Always display stored batch results ───────────────────────────────────
    if "rag_batch_results" in st.session_state:
        _batch = st.session_state["rag_batch_results"]
        if _batch:
            df_batch = pd.DataFrame(_batch)
            df_batch.columns = ["查詢", "股票", "檢索相關性", "回答忠實度", "回答品質", "綜合評分", "區塊數"]

            st.subheader("批次評估結果")
            st.dataframe(df_batch, use_container_width=True, hide_index=True)

            agg = df_batch[["檢索相關性", "回答忠實度", "回答品質", "綜合評分"]].mean()
            ac1, ac2, ac3, ac4 = st.columns(4)
            ac1.metric("平均檢索相關性", f"{agg['檢索相關性']:.3f}")
            ac2.metric("平均回答忠實度", f"{agg['回答忠實度']:.3f}")
            ac3.metric("平均回答品質", f"{agg['回答品質']:.3f}")
            ac4.metric("平均綜合評分", f"{agg['綜合評分']:.3f}")

            categories = ["檢索相關性", "回答忠實度", "回答品質"]
            values = [agg["檢索相關性"], agg["回答忠實度"], agg["回答品質"]]
            fig_radar = go.Figure(go.Scatterpolar(
                r=values + [values[0]],
                theta=categories + [categories[0]],
                fill="toself",
                line_color="#3b82f6",
                fillcolor="rgba(59,130,246,0.2)",
                name="平均分數",
            ))
            fig_radar.update_layout(
                polar=dict(radialaxis=dict(range=[0, 1])),
                title="RAG 品質雷達圖（批次平均）",
                height=400,
            )
            st.plotly_chart(fig_radar, use_container_width=True)
