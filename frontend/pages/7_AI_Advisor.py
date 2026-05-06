import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import streamlit as st

from frontend.render_utils import render_llm_output, llm_stats

st.set_page_config(page_title="AI 顧問 | FinSage", page_icon="💬", layout="wide")
st.title("💬 AI 投資顧問")
st.caption("與 FinSage AI 進行多輪對話，結合 RAG 即時檢索最新市場資訊")

# ── Suggested questions ───────────────────────────────────────────────────────
_SUGGESTIONS = [
    ("2330.TW", "台積電目前的投資價值如何？"),
    ("AAPL",    "AAPL 近期有什麼重大消息？"),
    ("",        "請解釋什麼是夏普比率？"),
    ("",        "如何用技術指標判斷買賣時機？"),
    ("",        "投資組合如何做到有效分散風險？"),
]

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("對話設定")
    model_mode = st.radio(
        "使用模型",
        ["base", "base_3b"],
        format_func=lambda x: {"base": "Qwen2.5-7B-Instruct", "base_3b": "Qwen2.5-3B-Instruct"}[x],
    )
    st.markdown("---")
    st.subheader("股票情境（選填）")
    ticker_input = st.text_input(
        "股票代號",
        value=st.session_state.get("advisor_ticker_val", ""),
        placeholder="例如 2330.TW 或 AAPL",
        help="填入後，AI 將自動爬取相關新聞作為背景資訊",
        key="advisor_ticker_input",
    )
    max_articles = st.slider("爬取新聞數量", 3, 10, 5)
    st.markdown("---")
    st.subheader("💡 建議問題")
    for _ticker_hint, _q in _SUGGESTIONS:
        if st.button(_q, key=f"sq_{_q[:15]}", use_container_width=True):
            st.session_state["advisor_pending_q"] = _q
            if _ticker_hint:
                st.session_state["advisor_ticker_val"] = _ticker_hint
            st.rerun()
    st.markdown("---")
    if st.button("🗑️ 清除對話", use_container_width=True):
        st.session_state["advisor_history"] = []
        st.session_state["advisor_rag_ctx"] = ""
        st.rerun()

# ── Session state ─────────────────────────────────────────────────────────────
if "advisor_history" not in st.session_state:
    st.session_state["advisor_history"] = []
if "advisor_rag_ctx" not in st.session_state:
    st.session_state["advisor_rag_ctx"] = ""

# ── Display conversation history ──────────────────────────────────────────────
for msg in st.session_state["advisor_history"]:
    with st.chat_message(msg["role"]):
        if msg["role"] == "assistant":
            render_llm_output(msg["content"])
        else:
            st.markdown(msg["content"])

# ── Chat input (or pick up a pending suggestion) ──────────────────────────────
user_input = st.chat_input("請輸入您的問題，例如：台積電近期表現如何？")
_pending = st.session_state.pop("advisor_pending_q", None)
if _pending:
    user_input = _pending

if user_input:
    with st.chat_message("user"):
        st.markdown(user_input)
    st.session_state["advisor_history"].append({"role": "user", "content": user_input})

    rag_context = ""
    ticker_clean = ticker_input.strip().upper() if ticker_input.strip() else ""

    try:
        from frontend.model_cache import get_model_manager
        from src.llm.model_manager import trim_to_complete_sentence
        from src.llm.prompts import build_conversation_prompt
        model_manager = get_model_manager()

        if not model_manager.is_loaded or model_manager.active_mode != model_mode:
            with st.spinner("載入模型中..."):
                model_manager.load(model_mode)
    except Exception as e:
        st.error(f"模型載入失敗：{e}")
        st.stop()

    if ticker_clean:
        with st.spinner(f"檢索 {ticker_clean} 相關資訊中..."):
            try:
                from src.llm.analyzer import _ingest_if_needed
                from src.rag.retriever import retrieve_compressed
                _ingest_if_needed(ticker_clean, max_articles=max_articles)
                ctx = retrieve_compressed(user_input, ticker=ticker_clean, n_results=3)
                rag_context = ctx.context_text
                st.session_state["advisor_rag_ctx"] = rag_context
            except Exception as e:
                st.warning(f"RAG 檢索失敗（將使用純模型回答）：{e}")
                rag_context = st.session_state.get("advisor_rag_ctx", "")
    else:
        rag_context = st.session_state.get("advisor_rag_ctx", "")

    prompt = build_conversation_prompt(
        history=st.session_state["advisor_history"],
        rag_context=rag_context,
    )

    with st.chat_message("assistant"):
        placeholder = st.empty()
        answer_text = ""
        try:
            _t0 = time.time()
            stream = model_manager.generate_stream(prompt, max_new_tokens=512)
            for tok in stream:
                answer_text += tok
                placeholder.markdown(answer_text + "▌")
            _elapsed = time.time() - _t0
            answer_text = trim_to_complete_sentence(answer_text)
            render_llm_output(answer_text, placeholder)
            llm_stats(len(answer_text), _elapsed)
        except Exception as e:
            st.error(f"生成失敗：{e}")
            st.stop()

    st.session_state["advisor_history"].append({"role": "assistant", "content": answer_text})

# ── Empty state hint ──────────────────────────────────────────────────────────
if not st.session_state["advisor_history"]:
    st.info("💡 您可以直接提問，或在左側設定股票代號以啟用 RAG 即時資訊檢索。點擊左側「建議問題」可快速開始對話。")
