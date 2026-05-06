"""
FinSage — Main entry point for Streamlit multi-page app.
Run with: streamlit run frontend/Home.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import streamlit as st

st.set_page_config(
    page_title="FinSage — AI 股票分析平台",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Sidebar navigation hint ───────────────────────────────────────────────────
st.sidebar.title("FinSage")
st.sidebar.caption("GenAI 股票分析平台")
st.sidebar.markdown("---")
st.sidebar.markdown("""
**功能導覽**
- 📊 **股票分析** — 個股 AI 深度分析
- 🗂️ **投資組合** — 多股最佳化配置
- 🤖 **模型管理** — 切換 / 比較模型
- 📉 **回測引擎** — 策略績效驗證
- 🔬 **RAG 評估** — 量化 RAG 品質指標
- 💬 **AI 顧問** — 多輪對話投資諮詢
- 🔍 **多股比較** — 跨股票並排比較
""")

# ── Hero section ──────────────────────────────────────────────────────────────
col1, col2 = st.columns([3, 1])
with col1:
    st.title("FinSage 📈")
    st.subheader("GenAI 驅動的智慧股票分析平台")
    st.markdown("""
    結合 **RAG 知識檢索**、**LLM 深度分析**、**量化策略回測** 與 **投資組合最佳化**，
    讓 AI 成為你的專屬金融分析師。
    """)

with col2:
    st.metric("模型", "Qwen2.5-7B", "4-bit 量化")

st.markdown("---")

# ── Feature cards ─────────────────────────────────────────────────────────────
c1, c2, c3, c4 = st.columns(4)


with c1:
    st.markdown("### 📊 股票分析")
    st.markdown("""
    - 即時爬取新聞與財報
    - RAG 知識增強分析
    - 技術指標 + 情緒分析
    - LLM 生成完整報告
    """)
    if st.button("開始分析", key="go_stock"):
        st.switch_page("pages/1_Stock_Analysis.py")

with c2:
    st.markdown("### 🗂️ 投資組合")
    st.markdown("""
    - 多幣別股票統一換算
    - Markowitz 最佳化
    - 有效前緣視覺化
    - LLM 配置建議
    """)
    if st.button("最佳化組合", key="go_portfolio"):
        st.switch_page("pages/2_Portfolio_Optimizer.py")

with c3:
    st.markdown("### 🤖 模型管理")
    st.markdown("""
    - 一鍵切換 7B / 3B 模型
    - 相同問題雙模型比較
    - 即時串流輸出對比
    - GPU 記憶體管理
    """)
    if st.button("管理模型", key="go_model"):
        st.switch_page("pages/3_Model_Manager.py")

with c4:
    st.markdown("### 📉 回測引擎")
    st.markdown("""
    - SMA / RSI / MACD / 布林通道
    - 績效指標完整報告
    - 策略比較排行榜
    - LLM 策略評估
    """)
    if st.button("策略回測", key="go_backtest"):
        st.switch_page("pages/4_Backtesting.py")

st.markdown("---")

# ── Second row of feature cards ───────────────────────────────────────────────
c5, c6, c7, _ = st.columns(4)

with c5:
    st.markdown("### 🔬 RAG 評估")
    st.markdown("""
    - 檢索相關性量化評分
    - 回答忠實度與品質
    - 混合搜尋 + Re-ranking
    - 單筆 / 批次評估模式
    """)
    if st.button("評估品質", key="go_rag_eval"):
        st.switch_page("pages/6_RAG_Evaluation.py")

with c6:
    st.markdown("### 💬 AI 顧問")
    st.markdown("""
    - 多輪對話投資諮詢
    - RAG 即時市場資訊
    - 股票情境快速切換
    - 支援繁體中文問答
    """)
    if st.button("開始對話", key="go_advisor"):
        st.switch_page("pages/7_AI_Advisor.py")

with c7:
    st.markdown("### 🔍 多股比較")
    st.markdown("""
    - 累積報酬率並排走勢
    - 基本面指標對照表
    - 相關性熱圖
    - AI 綜合比較報告
    """)
    if st.button("開始比較", key="go_compare"):
        st.switch_page("pages/8_Stock_Compare.py")

st.markdown("---")

# ── Quick start ───────────────────────────────────────────────────────────────
st.markdown("### 快速開始")
quick_ticker = st.text_input(
    "輸入股票代號快速分析",
    placeholder="例：2330.TW  AAPL  0050.TW  MSFT",
    key="quick_ticker",
)
if quick_ticker:
    st.session_state["nav_ticker"] = quick_ticker.strip().upper()
    st.switch_page("pages/1_Stock_Analysis.py")

st.markdown("---")
st.caption("FinSage v1.0 | 本平台分析結果僅供參考，不構成投資建議。投資有風險，請審慎評估。")
