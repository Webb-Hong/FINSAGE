import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import streamlit as st
import pandas as pd

st.set_page_config(page_title="歷史紀錄 | FinSage", page_icon="📋", layout="wide")
st.title("📋 歷史紀錄 & 自選股")

from src.db.database import SessionLocal, init_db
from src.db import crud

# Ensure DB is initialized
init_db()

tab_analysis, tab_portfolio, tab_watchlist = st.tabs(["分析歷史", "投資組合快照", "自選股"])

# ── Analysis History ──────────────────────────────────────────────────────────
with tab_analysis:
    st.subheader("個股分析歷史")
    col_f1, col_f2 = st.columns([2, 1])
    filter_ticker = col_f1.text_input("依股票篩選（留空顯示全部）", key="hist_ticker_filter")
    limit = col_f2.slider("顯示筆數", 5, 50, 20, key="hist_limit")

    with SessionLocal() as db:
        records = crud.get_analysis_history(
            db,
            ticker=filter_ticker.strip().upper() or None,
            limit=limit,
        )

    if not records:
        st.info("尚無分析紀錄。請前往「個股 AI 深度分析」頁面執行分析。")
    else:
        for r in records:
            ts = r.created_at.strftime("%Y-%m-%d %H:%M") if r.created_at else "—"
            label = f"[{ts}]  {r.ticker}  —  {r.model_mode}"
            if r.sentiment_label:
                label += f"  |  情緒: {r.sentiment_label}"
            with st.expander(label):
                if r.sentiment_score is not None:
                    st.metric("情緒分數", f"{r.sentiment_score:+.2f}", r.sentiment_label)
                if r.technical_summary:
                    st.caption(f"技術摘要：{r.technical_summary[:200]}")
                st.markdown(r.report)

# ── Portfolio Snapshots ───────────────────────────────────────────────────────
with tab_portfolio:
    st.subheader("投資組合優化快照")
    limit_p = st.slider("顯示筆數", 3, 30, 10, key="port_limit")

    with SessionLocal() as db:
        snapshots = crud.get_portfolio_history(db, limit=limit_p)

    if not snapshots:
        st.info("尚無投資組合紀錄。請前往「投資組合最佳化」頁面執行優化。")
    else:
        method_labels = {
            "max_sharpe": "最大夏普比率",
            "min_volatility": "最小波動率",
            "risk_parity": "風險平價",
            "equal_weight": "等權重",
        }
        for snap in snapshots:
            ts = snap.created_at.strftime("%Y-%m-%d %H:%M") if snap.created_at else "—"
            tickers_str = ", ".join(snap.tickers)
            method_label = method_labels.get(snap.method, snap.method)
            with st.expander(f"[{ts}]  {method_label}  —  {tickers_str}  ({snap.base_currency})"):
                col1, col2, col3 = st.columns(3)
                col1.metric("預期年化報酬", f"{snap.expected_annual_return * 100:.2f}%")
                col2.metric("年化波動率", f"{snap.annual_volatility * 100:.2f}%")
                col3.metric("夏普比率", f"{snap.sharpe_ratio:.3f}")

                weights_df = pd.DataFrame(
                    [{"股票": k, "權重": f"{v * 100:.2f}%"} for k, v in snap.weights.items()]
                )
                st.dataframe(weights_df, use_container_width=True, hide_index=True)

                if snap.llm_analysis:
                    st.markdown("**LLM 分析摘要**")
                    st.markdown(snap.llm_analysis)

# ── Watchlist ─────────────────────────────────────────────────────────────────
with tab_watchlist:
    st.subheader("自選股清單")

    col_add, col_list = st.columns([1, 2])

    with col_add:
        st.markdown("**新增自選股**")
        new_ticker = st.text_input("股票代號（如 2330.TW）", key="watch_add_ticker")
        new_notes = st.text_input("備注（選填）", key="watch_add_notes")
        if st.button("新增", type="primary", use_container_width=True):
            if new_ticker.strip():
                with SessionLocal() as db:
                    crud.add_to_watchlist(db, ticker=new_ticker.strip().upper(), notes=new_notes)
                st.success(f"{new_ticker.strip().upper()} 已加入自選股！")
                st.rerun()
            else:
                st.warning("請輸入股票代號")

    with col_list:
        st.markdown("**目前自選股**")
        with SessionLocal() as db:
            watchlist = crud.get_watchlist(db)

        if not watchlist:
            st.info("自選股清單為空。")
        else:
            for item in watchlist:
                row_cols = st.columns([2, 3, 1, 1])
                row_cols[0].markdown(f"**{item.ticker}**")
                row_cols[1].caption(item.notes or "—")
                if row_cols[2].button("分析", key=f"goto_{item.ticker}", use_container_width=True):
                    st.session_state["nav_ticker"] = item.ticker
                    st.switch_page("pages/1_Stock_Analysis.py")
                if row_cols[3].button("移除", key=f"del_{item.ticker}", use_container_width=True):
                    with SessionLocal() as db:
                        crud.remove_from_watchlist(db, ticker=item.ticker)
                    st.rerun()
