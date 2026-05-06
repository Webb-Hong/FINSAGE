# FinSage — Claude Code 專案記憶

## 專案背景

FinSage 是一個 GenAI 驅動的股票分析平台，作為應徵「GenAI 系統平台開發工程師」職缺的作品。

**開發者硬體：** RTX 4060（8GB VRAM）、32GB RAM

**核心目標：** 展示 LLM、RAG、Fine-tuning 技術能力，架構清晰、功能完整、易於操作。

---

## 技術棧

| 層級 | 技術 |
|------|------|
| Base LLM | Qwen2.5-7B-Instruct + Qwen2.5-3B-Instruct（4-bit NF4 量化） |
| Fine-tuning | PEFT + bitsandbytes QLoRA（LoRA r=16, alpha=32） |
| RAG | ChromaDB + sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 |
| 混合搜尋 | BM25（rank-bm25）+ 向量搜尋，RRF 融合 |
| Re-ranking | CrossEncoder（BAAI/bge-reranker-base，可選，首次下載 ~280 MB） |
| 結構化輸出 | JSON 評級卡（rating/confidence/target_price/risk_level） |
| 股票資料 | yfinance + MoneyDJ 爬蟲 + Yahoo Finance RSS |
| 匯率 | Frankfurter API（免費無金鑰，TWD 橋接 USD 計算） |
| 投資組合 | PyPortfolioOpt（Markowitz / 風險平價 / 等權重） |
| 回測 | 純 pandas 向量化引擎（4 種策略，含 commission_rate + slippage_bps 成本模型） |
| Web UI | Streamlit 多頁應用（8 頁） |
| API | FastAPI + Pydantic v2 |
| 資料庫 | SQLite + SQLAlchemy（分析歷史、投資組合快照、自選股） |
| 日誌 | Loguru |

---

## 重要設計決策

- **雙模型架構：** Base（7B）與 3B 兩個 base 模型，用 `ModelManager.switch()` 動態切換，使用者可一鍵比較差異。
- **結構化輸出：** `stock_analysis_structured_prompt()` 要求模型在分析末尾附加 JSON 評級卡；`parse_structured_output()` 以 regex 提取最後一個 ```json``` 區塊。若解析失敗則降級為純文字（不中斷流程）。
- **混合搜尋：** `retrieve_hybrid()` 以向量搜尋取得候選集，對候選集做 BM25 re-scoring，RRF 合併排名，可選 CrossEncoder 精排。`dense_weight=0.6` 可在 RAG 評估頁調整。
- **CrossEncoder：** `BAAI/bge-reranker-base` 支援中英文，懶加載（首次使用才下載）。
- **多幣別：** 所有股價在 fetch 時統一換算為 `BASE_CURRENCY`（預設 TWD）。
- **Frankfurter TWD 問題：** `/latest?from=USD&to=TWD` 回傳 404，fallback 固定匯率 32.0，透過 USD 橋接修正。
- **台股新聞：** `.TW` / `.TWO` 後綴自動走 MoneyDJ scraper，其他走 Yahoo Finance RSS。
- **RTX 4060 記憶體優化：** 4-bit 量化（~5GB VRAM）、SDPA 加速、CPU offload。
- **OpenCC：** model_manager 啟動時自動載入，做簡體→繁體轉換。
- **ChromaDB 狀態：** collection `finsage_docs` 已有 679 筆文件（2026-05-04 最新確認）。
- **模型狀態：** `./models/base/`（7B）與 `./models/base_3b/`（3B）均已下載完成。
- **低記憶體載入：** `from_pretrained` 加入 `low_cpu_mem_usage=True`，避免 Windows OS Error 1455（分頁檔不足）。CPU max_memory 從 24GiB 降至 20GiB。
- **pandas-ta 欄位大小寫：** `compute_indicators` 末尾加一次全欄位 lowercase，確保 RSI_14/MACD_12_26_9 等 pandas-ta 附加欄位可被搜尋邏輯正確找到。
- **進度條順序：** st.status() 結束後才建立 st.empty()，確保 LLM 輸出出現在進度條下方。
- **Telegram 已移除：** src/utils/notifier.py 刪除，config/settings.py 移除相關欄位，run_tests.py 移除相關測試與通知。

---

## 專案結構

```
FinSage/
├── config/settings.py          # Pydantic BaseSettings，含 ensure_dirs()
├── src/
│   ├── data/
│   │   ├── forex.py            # 匯率換算，TTL=1hr cache
│   │   ├── stock_fetcher.py    # yfinance 封裝，含匯率轉換
│   │   ├── news_scraper.py     # Yahoo RSS + MoneyDJ
│   │   └── preprocessor.py    # 文件切塊，供 RAG 使用
│   ├── rag/
│   │   ├── embedder.py         # sentence-transformers singleton
│   │   ├── vector_store.py     # ChromaDB persistent client
│   │   ├── retriever.py        # ingest + retrieve pipeline（含 retrieve_compressed）
│   │   ├── hybrid_retriever.py # BM25 + Dense + RRF + CrossEncoder（retrieve_hybrid）
│   │   └── evaluator.py        # RAG 品質評估（context_relevance / faithfulness / relevance）
│   ├── llm/
│   │   ├── model_manager.py    # 模型載入/切換/推論/streaming，OpenCC 簡繁轉換
│   │   ├── prompts.py          # Qwen2.5 chat format，含結構化分析/比較/多輪對話 prompt
│   │   ├── structured_output.py# StockRating dataclass + parse_structured_output() + strip_rating_block()
│   │   └── analyzer.py         # 整合 RAG + 技術分析 + LLM
│   ├── analysis/
│   │   ├── technical.py        # pandas-ta 指標 + 買賣訊號
│   │   └── sentiment.py        # 中英文關鍵字情緒分析
│   ├── portfolio/
│   │   ├── optimizer.py        # PyPortfolioOpt，efficient frontier
│   │   ├── backtester.py       # 回測引擎 + 4 種策略 + 成本模型
│   │   └── strategy.py         # 綜合評分 + 建議
│   ├── db/
│   │   ├── database.py         # SQLite + SQLAlchemy，init_db()，SessionLocal
│   │   ├── models.py           # ORM 模型（AnalysisHistory, PortfolioSnapshot, WatchlistItem）
│   │   └── crud.py             # CRUD 操作
│   └── utils/
│       ├── logger.py           # Loguru 設定
│       ├── helpers.py          # 快取、JSON 序列化、幣別格式化
│       └── notifier.py         # Telegram Bot 推送
├── app/
│   ├── main.py                 # FastAPI app，CORS，lifespan
│   ├── routers/
│   │   ├── stocks.py           # /stocks/* 端點
│   │   ├── portfolio.py        # /portfolio/* 端點
│   │   ├── models.py           # /models/* 端點
│   │   └── history.py          # /history/* 端點（分析歷史、自選股）
│   └── schemas/models.py       # 所有 Pydantic v2 schemas
├── frontend/
│   ├── Home.py                 # 首頁，8 大功能卡片 + 快速分析入口
│   ├── model_cache.py          # Streamlit 跨頁面模型快取
│   ├── render_utils.py         # render_llm_output / llm_stats / LaTeX 處理
│   └── pages/
│       ├── 1_Stock_Analysis.py     # K 線 + 技術指標 + AI 分析（結構化評級卡）
│       ├── 2_Portfolio_Optimizer.py# 最佳化配置 + 有效前緣圖 + LLM 建議
│       ├── 3_Model_Manager.py      # 載入/切換模型 + 7B vs 3B 雙模型比較
│       ├── 4_Backtesting.py        # 策略回測 + 績效圖表 + LLM 策略評估
│       ├── 5_History_Watchlist.py  # 分析歷史 + 自選股管理
│       ├── 6_RAG_Evaluation.py     # RAG 品質評估（單筆/批次，混合搜尋切換）
│       ├── 7_AI_Advisor.py         # 多輪對話 AI 投資顧問
│       └── 8_Stock_Compare.py      # 多股並排比較（走勢/基本面/相關性/AI 報告）
├── scripts/
│   ├── download_model.py       # 下載 Qwen2.5-7B/3B 至 ./models/
│   └── run_tests.py            # 完整測試套件（46 tests，含網路測試）
├── models/
│   ├── base/                   # Qwen2.5-7B-Instruct（已下載）
│   ├── base_3b/                # Qwen2.5-3B-Instruct（已下載）
│   └── finetuned/final_adapter # LoRA adapter 輸出（待訓練）
└── data/
    ├── raw/
    ├── processed/
    └── vectordb/               # ChromaDB（585 筆文件，2026-05-04）
```

---

## 快速啟動

```bash
# 安裝依賴
pip install -r requirements.txt

# 下載模型（已完成，可略過）
python scripts/download_model.py

# 啟動 Web 介面
streamlit run frontend/Home.py

# 啟動 API（選用）
uvicorn app.main:app --reload --port 8000

# 執行測試
python scripts/run_tests.py
python scripts/run_tests.py --skip-network  # 跳過網路測試
```

---

## Fine-tuning 流程

> **注意：** `src/finetune/`、`scripts/build_dataset.py`、`scripts/run_finetune.py` 尚未實作。

---

## 前端共用工具

- `frontend/render_utils.py`：
  - `MODEL_LABELS`：`{"base": "Qwen2.5-7B-Instruct", "base_3b": "Qwen2.5-3B-Instruct"}`
  - `render_llm_output(text, placeholder)`：輸出 LLM 文字，自動 escape 貨幣 `$` 符號避免 KaTeX 誤判，同時保留 `$...$` / `$$...$$` 數學式渲染（Streamlit 1.27+ KaTeX）
  - `llm_stats(char_count, elapsed)`：輸出「輸出 N 字 ｜ 生成時間 X 秒」caption

## 前端 UI 規格（2026-05-04 版）

| 規格 | 內容 |
|------|------|
| 模型選擇器標籤 | 全頁統一為「使用模型」 |
| 模型選項顯示 | `Qwen2.5-7B-Instruct` / `Qwen2.5-3B-Instruct`（原名） |
| LLM 輸出統計 | 每次輸出後顯示字數與生成耗時（僅計算 LLM 推理時間） |
| RAG Evaluation | 單筆與批次結果各自持久化於 session_state；sidebar 有混合搜尋 toggle + dense_weight 滑桿 |
| AI Advisor 建議問題 | 常駐於 sidebar，可點擊直接觸發問題（含自動帶入股票代號） |
| LaTeX 渲染 | `render_llm_output` 統一處理，貨幣 `$123` → `\$123`，數學式由 KaTeX 正確渲染 |
| 結構化評級卡 | Stock Analysis 頁分析完成後，從 JSON 解析顯示彩色 badge + 信心指數 + 目標價 + 催化劑/風險 |
| 多股比較頁 | 最多 6 支，正規化走勢圖 + 相關性熱圖 + 技術指標表 + 可選 AI 比較報告 |

## 已知問題

| 問題 | 說明 | 嚴重度 |
|------|------|--------|
| Frankfurter TWD 404 | `api.frankfurter.dev/v1/latest?from=USD&to=TWD` 不支援，fallback 固定匯率 32.0 | 中 |
| Fine-tuning 未實作 | `src/finetune/` 目錄下無實際程式碼 | 低（功能尚未開始） |
| CrossEncoder 首次使用 | BAAI/bge-reranker-base 首次下載需 ~280 MB，可能耗時 | 低（懶加載，不影響主流程） |

---

## 使用者偏好

- 回應語言：繁體中文
- 開源 LLM，不使用需付費 API
- 股市範圍不限（台股 + 美股 + 其他），所有幣別統一換算
- 介面簡單易用（一般使用者也能操作）

---

## 記憶維護說明

**此檔案是主要記憶來源。** 每次對話發現新模組、設計決策、已知問題或專案狀態變化，Claude 必須在對話結束前更新此檔案。
