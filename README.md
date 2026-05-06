# FinSage — GenAI 驅動的智慧股票分析平台

> **作品說明**：本專案為應徵「GenAI 系統平台開發工程師」職缺之作品集，展示 LLM 部署、RAG 知識增強、量化策略回測與投資組合最佳化等完整技術鏈。

---

## 目錄

1. [專案概覽](#1-專案概覽)
2. [功能特色](#2-功能特色)
3. [技術架構](#3-技術架構)
4. [核心演算法詳解](#4-核心演算法詳解)
   - [4.1 大型語言模型（LLM）](#41-大型語言模型llm)
   - [4.2 4-bit 量化（BitsAndBytes NF4）](#42-4-bit-量化bitsandbytes-nf4)
   - [4.3 RAG 知識增強生成](#43-rag-知識增強生成)
   - [4.4 混合搜尋與 Re-ranking](#44-混合搜尋與-re-ranking)
   - [4.5 結構化 LLM 輸出](#45-結構化-llm-輸出)
   - [4.6 技術分析指標](#46-技術分析指標)
   - [4.7 新聞情緒分析](#47-新聞情緒分析)
   - [4.8 投資組合最佳化](#48-投資組合最佳化)
   - [4.9 策略回測引擎](#49-策略回測引擎)
5. [專案結構](#5-專案結構)
6. [快速啟動](#6-快速啟動)
7. [環境設定](#7-環境設定)
8. [API 文件](#8-api-文件)
9. [資料庫設計（SQLAlchemy + SQLite）](#9-資料庫設計sqlalchemy--sqlite)
10. [容器化部署（Docker）](#10-容器化部署docker)
11. [硬體需求](#11-硬體需求)
12. [免責聲明](#12-免責聲明)

---

## 1. 專案概覽

FinSage 是一個端到端的 GenAI 股票分析平台，整合以下四大模組：

| 模組 | 功能 |
|------|------|
| **AI 分析引擎** | 以 Qwen2.5 LLM 生成深度個股分析報告，支援串流輸出 |
| **RAG 知識庫** | 即時爬取新聞並向量化儲存，讓 LLM 參考最新市場資訊 |
| **量化回測** | 四種策略的完整回測，輸出夏普比率、最大回撤、勝率等績效 |
| **投資組合優化** | Markowitz 有效前緣、風險平價等方法，計算最佳配置比例 |

所有股價統一換算為指定幣別（預設 TWD），支援台股（.TW/.TWO）、美股、港股（.HK）、日股（.T）等市場。

---

## 2. 功能特色

- **雙模型切換**：7B 原始模型與 3B 輕量模型（速度快 3~4 倍），一鍵切換比較
- **串流推論**：LLM 輸出逐字顯示，提升使用者體驗
- **結構化輸出**：LLM 分析報告末尾自動附加評級 JSON（買入/賣出/中立、信心指數、目標價、風險等級）
- **混合搜尋 RAG**：BM25 關鍵字搜尋 + 向量相似度，透過 RRF 融合，可選 CrossEncoder Re-ranking
- **多股比較**：最多 6 支股票並排比較走勢、基本面指標、相關性熱圖，搭配 AI 綜合評估
- **中英文雙語**：Embedding 模型支援中英文混合金融文本，台股新聞自動轉接 MoneyDJ 爬蟲
- **多幣別支援**：即時匯率換算（Frankfurter API），TWD 透過 USD 橋接計算

---

## 3. 技術架構

```
使用者 (Streamlit UI / FastAPI)
              │
              ▼
    分析流程協調層 (src/llm/analyzer.py)
      ┌────────┴────────┐
      │                 │
      ▼                 ▼
  RAG 檢索           技術分析
  (ChromaDB)         (pandas-ta)
      │                 │
      └────────┬────────┘
               ▼
     提示詞組裝 (src/llm/prompts.py)
               │
               ▼
     模型推論 (src/llm/model_manager.py)
     [Qwen2.5-7B / Qwen2.5-3B]
               │
               ▼
     分析報告 (串流 / 批次輸出)
```

**資料流向（RAG 端）：**

```
yfinance → 公司基本資料 ─┐
Yahoo RSS → 英文新聞    ─┤→ 文字清洗 → 切塊 → 向量化 → ChromaDB
MoneyDJ  → 台股新聞    ─┘            (preprocessor)  (embedder)

查詢時：
使用者問題 → 向量化 → 餘弦相似度搜尋 → Top-K 段落 → 注入 Prompt
```

**技術棧總覽：**

| 層級 | 技術 |
|------|------|
| Base LLM | Qwen2.5-7B-Instruct（4-bit NF4 量化）|
| 輕量 LLM | Qwen2.5-3B-Instruct（4-bit NF4 量化）|
| 推論加速 | SDPA（Scaled Dot Product Attention）|
| RAG 向量庫 | ChromaDB + sentence-transformers MiniLM-L12 |
| 混合搜尋 | BM25（rank-bm25）+ 向量搜尋，RRF 融合 |
| Re-ranking | CrossEncoder（BAAI/bge-reranker-base，可選）|
| 結構化輸出 | JSON 評級卡（rating/confidence/target_price/risk_level）|
| 股票資料 | yfinance + MoneyDJ 爬蟲 + Yahoo Finance RSS |
| 匯率 | Frankfurter API（免費無金鑰，TWD 橋接 USD）|
| 投資組合 | PyPortfolioOpt（Markowitz / 風險平價 / 等權重）|
| 回測引擎 | 純 pandas 向量化（四種策略）|
| Web UI | Streamlit 多頁應用（8 頁）|
| REST API | FastAPI + Pydantic v2 |
| 資料庫 | SQLAlchemy 2.0 + SQLite（分析歷史、自選股）|
| 容器化 | Docker + Docker Compose（CUDA GPU 支援）|

---

## 4. 核心演算法詳解

### 4.1 大型語言模型（LLM）

**模型選擇：Qwen2.5-Instruct 系列**

Qwen2.5 是阿里巴巴開源的多語言大型語言模型，本專案選用的理由：
- 原生支援繁體中文，金融術語理解能力優異
- Instruct 版本已進行指令對齊（RLHF），適合問答與報告生成任務
- 採用 GQA（Grouped Query Attention）架構，推論效率高於標準 MHA（Multi-Head Attention）
- 完全開源，無需付費 API 金鑰

本專案同時支援兩種規格：

| 模型 | 參數量 | VRAM（4-bit） | 推論速度 | 適用場景 |
|------|--------|---------------|----------|----------|
| Qwen2.5-7B-Instruct | 7.6B | ~5 GB | 基準 | 高品質分析報告 |
| Qwen2.5-3B-Instruct | 3.1B | ~2 GB | 3~4× 快 | 快速預覽、互動使用 |

**推論加速：SDPA（Scaled Dot Product Attention）**

載入模型時指定 `attn_implementation="sdpa"`，啟用 PyTorch 2.0+ 內建的融合注意力機制：

- 標準 Attention 需計算完整 N×N 的 attention map 並寫回記憶體
- SDPA 將 `Q·K^T → Softmax → ·V` 合併為單一 CUDA kernel（基於 Flash Attention 原理）
- 避免 attention map 的中間矩陣回寫 HBM（High Bandwidth Memory）
- 相比標準實作，記憶體用量降低約 20%，速度提升 15~30%

**Qwen2.5 Chat 格式（ChatML）：**

```
<|im_start|>system
你是 FinSage，一位專業的金融分析師 AI...<|im_end|>
<|im_start|>user
請分析台積電（2330.TW）的投資價值，以下是技術指標與新聞資料：...<|im_end|>
<|im_start|>assistant
```

模型生成的文字從 `<|im_start|>assistant` 之後開始，串流輸出時逐 token 顯示在前端。

---

### 4.2 4-bit 量化（BitsAndBytes NF4）

為在消費級 GPU（RTX 4060，8GB VRAM）上執行 7B 模型，採用 bitsandbytes 函式庫的 4-bit 量化。

**為什麼需要量化？**

未量化的 7B 模型以 FP16 儲存約需 14 GB VRAM，超過消費級 GPU 上限。量化將每個權重從 16 bits 壓縮至 4 bits，使記憶體需求降至約 4.5 GB。

**NF4（NormalFloat4）量化原理：**

一般的 INT4 量化對所有值使用等距格點（均勻量化），但模型權重分布接近**標準常態分布 N(0,1)**，均勻格點會浪費精度。

NF4 的設計：
1. **分位數量化（Quantile Quantization）**：以 N(0,1) 分布的 16 個等機率分位點作為量化格點，使每個格點包含等量的權重值，理論上最小化量化誤差
2. **Double Quantization**：對量化常數（scale factor）再次做 8-bit 量化，進一步節省約 0.37 bits/parameter，整體壓縮比接近 4×
3. **Compute dtype = BFloat16**：前向計算時將 NF4 動態還原為 BF16 進行矩陣乘法，保持數值穩定性（BF16 比 FP16 的指數位更多，不易溢出）

```python
BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_compute_dtype=torch.bfloat16,   # 計算時還原為 BF16
    bnb_4bit_quant_type="nf4",               # 使用 NF4 分位數格點
    bnb_4bit_use_double_quant=True,          # 對 scale factor 再次量化
)
```

記憶體效益對比：

| 精度 | 7B 模型 VRAM | 說明 |
|------|-------------|------|
| FP32 | ~28 GB | 無法在消費級 GPU 執行 |
| FP16 | ~14 GB | 需要 RTX 3090/4090 等高端卡 |
| NF4 4-bit | ~4.5 GB | RTX 4060（8GB）輕鬆執行 |

---

### 4.3 RAG 知識增強生成

純 LLM 的知識停留在訓練截止日，無法反映最新市場動態。RAG（Retrieval-Augmented Generation）透過即時擷取外部文件注入 Prompt，解決知識過時的問題。

**完整 RAG 流程：**

```
Step 1：資料擷取
  yfinance     → 公司基本資料（市值、本益比、殖利率、52 週高低點）
  Yahoo RSS    → 英文市場新聞（所有股票）
  MoneyDJ 爬蟲 → 台股繁體中文財經新聞（限 .TW / .TWO 後綴）

Step 2：文字預處理
  clean_text()：移除 URL、HTML 標籤、連續空白、非常用特殊符號
  chunk_text()：滑動視窗切塊
    - chunk_size = 512 tokens（約 256 中文字）
    - overlap = 64 tokens（相鄰切塊重疊，保留跨段落語意）

Step 3：向量嵌入
  模型：paraphrase-multilingual-MiniLM-L12-v2（384 維向量）
  設計特點：
    - 多語言模型，中英文混合文本無需分別處理
    - MiniLM 為 BERT 的蒸餾版，效能接近 BERT-base 但速度快 5倍
    - L12 = 12 層 Transformer（完整 BERT-base 層數）
    - L2 正規化嵌入，使餘弦相似度等同於點積，加速計算

Step 4：向量儲存（ChromaDB）
  - 持久化存儲，重啟不需重建向量庫
  - 以文件 ID 自動去重，避免重複爬取同一篇新聞
  - 儲存 metadata（ticker、標題、來源、發布日期），支援過濾查詢
  - HNSW（Hierarchical Navigable Small World）索引，近似最近鄰搜尋

Step 5：語意相似度查詢
  查詢向量 q 與所有文件向量 d_i 計算餘弦相似度：
    similarity(q, d_i) = (q · d_i) / (|q| × |d_i|)
  回傳 Top-K（預設 K=5）最相關段落，標題去重避免重複內容

Step 6：Prompt 組裝
  將 Top-K 段落 + 技術分析摘要 + 公司基本資訊 → 結構化 Prompt → LLM 生成報告
```

**TTL 快取機制：**

同一股票 1 小時內不重複爬取（`_INGEST_TTL = 3600`），避免頻繁呼叫外部 API 被封鎖，也提升回應速度。

**多幣別匯率（Frankfurter API）：**

Frankfurter 不直接支援 TWD，採用 USD 橋接計算：

```
任意幣別 X → USD（Frankfurter 支援）
USD → TWD（Frankfurter 提供 USD/TWD 匯率）
X → TWD = (X/USD 匯率) × (USD/TWD 匯率)
```

匯率結果快取 1 小時（`_CACHE_TTL = 3600`），失敗時降回 fallback rate = 32.0 TWD/USD。

---

---

### 4.4 混合搜尋與 Re-ranking

純向量搜尋（稠密檢索）善於捕捉語意相似度，但對關鍵字完全匹配的敏感度不足。混合搜尋將**稀疏檢索（BM25）**與**稠密檢索（向量相似度）**結合，互補彼此的弱點。

**BM25（Best Match 25）稀疏檢索：**

BM25 是傳統資訊檢索的標準算法，對詞頻（TF）與文件頻率（IDF）做加權：

```
BM25(q, d) = Σ IDF(t) × [tf(t,d) × (k₁+1)] / [tf(t,d) + k₁ × (1 - b + b × |d|/avgdl)]
```

- `tf(t,d)`：詞 t 在文件 d 的出現次數
- `|d|/avgdl`：文件長度正規化
- `k₁ = 1.5, b = 0.75`：BM25Okapi 預設參數

對中文文本採用**字符級分詞**（每個 CJK 字元為獨立 token），英文採用詞級分詞。

**Reciprocal Rank Fusion（RRF）：**

RRF 合併兩個排名列表，不需要分數正規化：

```
RRF_score(d) = dense_weight × 1/(k + rank_dense(d))
             + (1 - dense_weight) × 1/(k + rank_bm25(d))
```

- `k = 60`（標準 RRF 參數，緩解高排名過度主導）
- `dense_weight = 0.6`（可在 RAG 評估頁調整）
- 結合後再做標題去重，確保結果多樣性

**CrossEncoder Re-ranking（可選）：**

RRF 後可啟用 `BAAI/bge-reranker-base` CrossEncoder 對候選文件做精排：

```
score(q, d) = CrossEncoder(q, d)  // 聯合編碼查詢與文件，比 bi-encoder 更準確
```

CrossEncoder 將查詢與每個文件拼接輸入，能捕捉兩者間的細粒度交互，代價是需要對每個候選文件單獨推論（相比向量搜尋的單次查詢）。

---

### 4.5 結構化 LLM 輸出

傳統 LLM 輸出純文字，難以程式化解析。FinSage 要求模型在分析報告末尾附加一個結構化 JSON 評級卡：

```json
{
  "rating": "買入",          // 強力買入/買入/中立/賣出/強力賣出
  "confidence": 0.75,        // 信心指數 0.0~1.0
  "target_price": 950.0,     // 目標價（可為 null）
  "stop_loss": 850.0,        // 止損位（可為 null）
  "risk_level": "中",        // 低/中/高/極高
  "key_catalysts": [...],    // 最多 3 個催化劑
  "key_risks": [...],        // 最多 3 個主要風險
  "time_horizon": "中線",    // 短線/中線/長線
  "target_currency": "TWD"
}
```

**解析機制（`src/llm/structured_output.py`）：**

1. 以 regex 搜尋所有 ` ```json...``` ` 區塊，取**最後一個**含 `"rating"` 鍵的區塊
2. `json.loads()` 解析；失敗則返回 `None`（降級為純文字顯示）
3. `strip_rating_block()` 從展示文字中移除 JSON 區塊，保持報告乾淨
4. UI 以色彩編碼 badge（綠/橙/紅）、信心百分比、目標價等呈現摘要卡

---

### 4.6 技術分析指標

技術指標由 `pandas-ta` 函式庫計算，以下說明每個指標的數學定義與交易意義。

#### 移動平均線（Moving Averages）

**SMA（Simple Moving Average，簡單移動平均）：**

```
SMA_n(t) = (1/n) × Σ Close(t-i),  i = 0, 1, ..., n-1
```

本專案計算 SMA20（短期趨勢）與 SMA60（中期趨勢）。
- **黃金交叉**：SMA20 由下向上穿越 SMA60 → 趨勢轉多，買入訊號
- **死亡交叉**：SMA20 由上向下穿越 SMA60 → 趨勢轉空，賣出訊號

**EMA（Exponential Moving Average，指數移動平均）：**

```
EMA(t) = Close(t) × α + EMA(t-1) × (1 - α)
α = 2 / (n + 1)
```

EMA 對近期價格給予指數遞減的更高權重，反應較 SMA 靈敏，適合捕捉趨勢轉折。本專案計算 EMA12 與 EMA26（供 MACD 計算使用）。

#### RSI（Relative Strength Index，相對強弱指數）

```
平均漲幅 = EMA14(max(ΔClose, 0))
平均跌幅 = EMA14(max(-ΔClose, 0))
RS       = 平均漲幅 / 平均跌幅
RSI      = 100 - 100 / (1 + RS)
```

RSI 介於 0~100，衡量近期漲跌的相對強弱：
- RSI < 30：超賣區，賣壓可能耗盡，潛在買入機會
- RSI > 70：超買區，漲勢可能過熱，潛在獲利了結壓力

#### MACD（Moving Average Convergence Divergence）

```
MACD Line    = EMA12 - EMA26         （快線）
Signal Line  = EMA9(MACD Line)        （慢線）
Histogram    = MACD Line - Signal Line（柱狀圖，反映動能）
```

- Histogram 由負轉正：動能轉多，買入訊號
- Histogram 由正轉負：動能轉空，賣出訊號

#### 布林通道（Bollinger Bands）

```
Middle Band  = SMA20
Upper Band   = SMA20 + 2σ
Lower Band   = SMA20 - 2σ
σ            = 20 日收盤價標準差
```

- 價格跌破下軌：統計上的超賣，均值回歸買入訊號
- 價格突破上軌：統計上的超買，可能面臨回落壓力
- 通道帶寬收窄（Bollinger Squeeze）：市場即將出現方向性突破

#### 其他指標

| 指標 | 計算 | 用途 |
|------|------|------|
| ATR（平均真實波幅）| EMA14 of True Range | 衡量市場波動度，常用於止損設定 |
| OBV（成交量均衡）| OBV累計 ± 當日成交量 | 量價背離時提示趨勢警訊 |
| VWAP（成交量加權均價）| Σ(Price×Vol) / Σ(Vol) | 機構投資人常用的執行基準 |
| Stochastic（隨機指標）| %K = (Close-Low14)/(High14-Low14)×100 | 衡量收盤價在近期波動區間的位置 |

---

### 4.7 新聞情緒分析

採用**關鍵字評分法**（Rule-based Sentiment Scoring），無需 GPU，毫秒級即時計算。

**算法流程：**

```
對每篇新聞的 title + summary 進行掃描：
  pos = 正面關鍵字命中數
  neg = 負面關鍵字命中數
  article_score = (pos - neg) / (pos + neg)   [分母為 0 時得 0]

整體情緒分數 = 所有文章 article_score 的算術平均
```

**分類閾值：**
- score > 0.1 → **Positive**（📈 正面）
- score < -0.1 → **Negative**（📉 負面）
- −0.1 ≤ score ≤ 0.1 → **Neutral**（➡️ 中性）

---

### 4.8 投資組合最佳化

基於 **PyPortfolioOpt** 函式庫，實作四種現代投資組合理論方法。

#### 理論基礎：Markowitz 均值-變異數模型（1952）

**投資組合預期報酬：**
```
E[R_p] = w^T × μ = Σ w_i × E[R_i]
```

**投資組合變異數（風險）：**
```
σ²_p = w^T × Σ × w = Σ_i Σ_j w_i × w_j × Cov(R_i, R_j)
```

**有效前緣（Efficient Frontier）：** 在所有可能的資產配置中，對應每個報酬水準的最小風險組合所構成的曲線。

#### 最大夏普比率（Max Sharpe Ratio）

```
Sharpe = (E[R_p] - R_f) / σ_p
```

#### 最小波動率（Min Volatility）

在所有可行的資產配置中，求解 `min w^T Σ w`，適合保守型投資人。

#### 風險平價（Risk Parity）

讓每個資產貢獻**相等的風險**：

```
Risk_Contribution(i) = w_i × (Σw)_i / σ_p  對所有 i 相等
簡化近似解：w_i ∝ 1 / σ_i
```

#### 等權重（Equal Weight）

`w_i = 1/N`，DeMiguel et al. (2009) 研究顯示 1/N 策略在樣本外長期不亞於複雜最佳化方法。

---

### 4.9 策略回測引擎

回測採用**向量化純 pandas 引擎**，以收盤價序列直接計算交易訊號。

**基本假設：**
- 只做多（long-only），訊號 +1=持有，−1=現金
- 訊號延遲一天執行（`signal.shift(1)`，避免前視偏差）
- 不計算交易成本與滑點

#### 四種策略

| 策略 | 買入條件 | 賣出條件 | 適用行情 |
|------|---------|---------|---------|
| SMA 雙均線交叉 | SMA20 > SMA60 | SMA20 ≤ SMA60 | 單邊趨勢 |
| RSI 超買超賣 | RSI < 30 | RSI > 70 | 震盪行情 |
| MACD 動能 | Histogram > 0 | Histogram ≤ 0 | 中短期趨勢 |
| 布林通道 | 收盤 < 下軌 | 收盤 > 上軌 | 橫盤整理 |

#### 績效指標

**年化報酬率：**
```
Ann_Return = (1 + Total_Return)^(252/N) - 1
```

**年化夏普比率：**
```
Sharpe = mean(R_daily - R_f/252) / std(R_daily) × √252
```

**最大回撤（MDD）：**
```
MDD = min_t [ (Equity(t) - max_{s≤t} Equity(s)) / max_{s≤t} Equity(s) ]
```

---

## 5. 專案結構

```
FinSage/
├── config/
│   └── settings.py              # Pydantic BaseSettings，統一管理環境變數
├── src/
│   ├── data/
│   │   ├── forex.py             # 匯率換算，1 小時 TTL 快取，TWD 透過 USD 橋接
│   │   ├── stock_fetcher.py     # yfinance 封裝，自動幣別換算
│   │   ├── news_scraper.py      # Yahoo RSS（美股）+ MoneyDJ 爬蟲（台股）
│   │   └── preprocessor.py     # 文字清洗 + 滑動視窗切塊 + ChromaDB Document 建立
│   ├── rag/
│   │   ├── embedder.py          # sentence-transformers singleton，L2 正規化嵌入
│   │   ├── vector_store.py      # ChromaDB 持久化，ID 去重，按 ticker 過濾
│   │   ├── retriever.py         # 爬取→嵌入→查詢的完整 RAG pipeline（含標題去重）
│   │   ├── hybrid_retriever.py  # BM25 + Dense + RRF 混合搜尋，CrossEncoder Re-ranking
│   │   └── evaluator.py         # RAG 品質三指標評估（相關性/忠實度/回答品質）
│   ├── llm/
│   │   ├── model_manager.py     # 模型載入/切換/推論/串流，SDPA 加速，單例
│   │   ├── prompts.py           # Qwen2.5 ChatML 格式 Prompt 模板（含結構化/比較版）
│   │   ├── structured_output.py # StockRating 解析，JSON 評級卡提取與顯示
│   │   └── analyzer.py          # 整合 RAG + 技術分析 + LLM 的高層介面
│   ├── analysis/
│   │   ├── technical.py         # pandas-ta 指標計算 + 買賣訊號 + 文字摘要生成
│   │   └── sentiment.py         # 中英文關鍵字情緒評分，雙語詞典
│   └── portfolio/
│       ├── optimizer.py         # PyPortfolioOpt，四種最佳化方法 + 有效前緣數據
│       ├── backtester.py        # 四種策略回測，純 pandas 向量化，完整績效指標
│       └── strategy.py          # 技術+情緒+LLM評級的綜合投資建議
├── app/
│   ├── main.py                  # FastAPI app，CORS，lifespan 啟動流程
│   ├── routers/
│   │   ├── stocks.py            # GET /stocks/{ticker}, POST /stocks/analyze
│   │   ├── portfolio.py         # POST /portfolio/optimize, /backtest
│   │   ├── models.py            # GET /models/info, POST /models/switch, /compare
│   │   └── history.py           # GET /history/analysis, /portfolio, /watchlist
│   └── schemas/models.py        # 所有 Pydantic v2 Request / Response schemas
├── frontend/
│   ├── Home.py                  # 首頁，功能導覽 + 快速分析入口
│   ├── model_cache.py           # @st.cache_resource ModelManager singleton
│   └── pages/
│       ├── 1_Stock_Analysis.py  # K 線 + 技術指標 + AI 分析報告（串流）+ 評級卡
│       ├── 2_Portfolio_Optimizer.py  # 最佳化配置 + 有效前緣圖 + LLM 建議
│       ├── 3_Model_Manager.py   # 載入/切換模型 + 7B vs 3B 雙模型比較
│       ├── 4_Backtesting.py     # 策略回測 + 績效圖表 + LLM 策略評估
│       ├── 5_History_Watchlist.py  # 分析歷史 + 自選股管理
│       ├── 6_RAG_Evaluation.py  # RAG 品質儀表板（單筆/批次，可切換混合搜尋）
│       ├── 7_AI_Advisor.py      # 多輪對話投資顧問，RAG 即時資訊
│       └── 8_Stock_Compare.py   # 多股並排比較：走勢/基本面/相關性/AI 報告
├── scripts/
│   ├── download_model.py        # 從 HuggingFace 下載模型到本地
│   └── run_tests.py             # 完整功能測試（跨所有模組）
├── models/
│   ├── base/                    # Qwen2.5-7B-Instruct 本地權重（~15 GB）
│   └── base_3b/                 # Qwen2.5-3B-Instruct 本地權重（~6 GB）
├── data/
│   ├── raw/                     # 原始爬取資料（保留備查）
│   ├── processed/               # 預處理後資料
│   └── vectordb/                # ChromaDB 持久化向量資料庫
├── .env                         # 環境變數（BASE_CURRENCY、模型路徑等）
├── requirements.txt             # Python 依賴清單
└── README.md
```

---

## 6. 快速啟動

### 前置需求

- Python 3.10+
- NVIDIA GPU（建議 8GB+ VRAM）+ CUDA 12.x
- 約 21 GB 磁碟空間（7B 模型 ~15GB + 3B 模型 ~6GB，可擇一下載）

### 安裝步驟

```bash
# 1. 進入專案目錄
cd FinSage

# 2. 安裝依賴
pip install -r requirements.txt

# 3. 設定環境變數（可選）
# 直接編輯 .env 調整模型路徑、幣別、RAG 參數等

# 4. 下載模型（選擇所需規格）
python scripts/download_model.py                                        # 7B 模型（~15 GB）
python scripts/download_model.py \
    --model Qwen/Qwen2.5-3B-Instruct --output ./models/base_3b        # 3B 模型（~6 GB）

# 5. 啟動 Streamlit 前端
streamlit run frontend/Home.py

# 6. （選用）啟動 FastAPI 後端
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### 執行自動化測試

```bash
python scripts/run_tests.py
# 涵蓋 Config、Forex、股票資料、技術分析、RAG、投資組合、LLM、資料庫等所有模組（45 項）

python scripts/run_tests.py --skip-network  # 跳過需要網路的測試
```

---

## 7. 環境設定

`.env` 完整說明：

```dotenv
# ── Application ────────────────────────────────────────────────
APP_ENV=development       # development | production
APP_HOST=127.0.0.1
APP_PORT=8000

# ── Model ──────────────────────────────────────────────────────
BASE_MODEL_NAME=Qwen/Qwen2.5-7B-Instruct    # HuggingFace 模型 ID
BASE_MODEL_PATH=./models/base               # 本地快取路徑（優先使用）
BASE_MODEL_3B_NAME=Qwen/Qwen2.5-3B-Instruct
BASE_MODEL_3B_PATH=./models/base_3b
ACTIVE_MODEL=base         # base | base_3b

# ── RAG ────────────────────────────────────────────────────────
CHROMA_DB_PATH=./data/vectordb
EMBEDDING_MODEL=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
RAG_TOP_K=5               # 每次查詢回傳最相關的 K 個段落
CHUNK_SIZE=512            # 文字切塊大小（字元數）
CHUNK_OVERLAP=64          # 相鄰切塊重疊字元數（保留跨段落語意）

# ── Currency ───────────────────────────────────────────────────
BASE_CURRENCY=TWD         # 所有股價統一換算幣別
FOREX_API_URL=https://api.frankfurter.app

# ── Data ───────────────────────────────────────────────────────
DATA_PATH=./data
NEWS_MAX_ARTICLES=20      # 每次爬取新聞篇數上限
```

---

## 8. API 文件

啟動後端後，訪問 `http://127.0.0.1:8000/docs` 查看完整 Swagger 互動文件。

### 主要端點

| 方法 | 路徑 | 說明 |
|------|------|------|
| GET | `/health` | 健康檢查 |
| GET | `/stocks/{ticker}` | 取得個股基本資訊（含幣別換算）|
| POST | `/stocks/analyze` | AI 深度分析（RAG + LLM）|
| POST | `/portfolio/optimize` | 投資組合最佳化 |
| POST | `/portfolio/backtest` | 策略回測 |
| GET | `/models/info` | 取得當前模型狀態 |
| POST | `/models/switch` | 切換模型（base / base_3b）|
| POST | `/models/compare` | 雙模型同一問題比較 |
| GET | `/history/analysis` | 查詢分析歷史 |
| GET | `/history/watchlist` | 取得自選股清單 |

### 範例：分析個股

```bash
curl -X POST http://127.0.0.1:8000/stocks/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "ticker": "2330.TW",
    "model_mode": "base",
    "max_articles": 10
  }'
```

### 範例：投資組合最佳化

```bash
curl -X POST http://127.0.0.1:8000/portfolio/optimize \
  -H "Content-Type: application/json" \
  -d '{
    "tickers": ["2330.TW", "AAPL", "0050.TW"],
    "method": "max_sharpe",
    "period": "2y",
    "base_currency": "TWD"
  }'
```

---

## 9. 資料庫設計（SQLAlchemy + SQLite）

FinSage 使用 SQLAlchemy 2.0 ORM 搭配 SQLite 作為輕量級持久化層，儲存分析歷史、投資組合快照與自選股清單。

### 為什麼選擇 SQLAlchemy + SQLite？

| 考量 | 說明 |
|------|------|
| **零依賴部署** | SQLite 是 Python 標準函式庫，無需額外安裝資料庫服務 |
| **ORM 抽象** | SQLAlchemy 提供 Python 物件映射，切換至 PostgreSQL 只需更改連接字串 |
| **結構化查詢** | 可依時間、股票代號篩選歷史紀錄，支援分頁查詢 |

### 資料庫 Schema

#### `analysis_history` — 個股分析紀錄

```sql
CREATE TABLE analysis_history (
    id              INTEGER  PRIMARY KEY AUTOINCREMENT,
    ticker          VARCHAR(20) NOT NULL,
    model_mode      VARCHAR(20) NOT NULL,      -- base | base_3b
    report          TEXT    NOT NULL,
    technical_summary TEXT,
    sentiment_score FLOAT,
    sentiment_label VARCHAR(20),
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

#### `portfolio_snapshots` — 投資組合快照

```sql
CREATE TABLE portfolio_snapshots (
    id                      INTEGER PRIMARY KEY AUTOINCREMENT,
    method                  VARCHAR(30) NOT NULL,
    tickers                 JSON    NOT NULL,
    weights                 JSON    NOT NULL,
    expected_annual_return  FLOAT,
    annual_volatility       FLOAT,
    sharpe_ratio            FLOAT,
    base_currency           VARCHAR(10),
    llm_analysis            TEXT,
    created_at              DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

#### `watchlist` — 自選股清單

```sql
CREATE TABLE watchlist (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker   VARCHAR(20) UNIQUE NOT NULL,
    notes    TEXT DEFAULT '',
    added_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

---

## 10. 容器化部署（Docker）

### 快速啟動

```bash
# 在 Host 先下載模型
python scripts/download_model.py

# 複製環境設定
cp .env.example .env

# 建構 Image 並啟動
docker compose up --build

# 背景執行
docker compose up -d
```

### 服務端口

| 服務 | 端口 | URL |
|------|------|-----|
| Streamlit | 8501 | `http://localhost:8501` |
| FastAPI | 8000 | `http://localhost:8000/docs` |

### Docker Compose 架構

```yaml
services:
  streamlit:               # Streamlit 前端 (port 8501)
    build: .
    volumes:
      - ./models:/app/models   # 模型 mount（不打包進 Image）
      - ./data:/app/data       # 向量庫 + SQLite DB 持久化
    deploy.resources:
      reservations.devices:
        - driver: nvidia
          capabilities: [gpu]

  api:                     # FastAPI 後端 (port 8000)
    # 同上設定
```

**Volume 掛載原則：**

| 目錄 | 掛載原因 |
|------|---------|
| `./models` | 模型檔案共 ~21 GB，不打包進 Image |
| `./data` | ChromaDB 向量庫、SQLite DB，需跨容器重啟持久化 |

---

## 11. 硬體需求

| 模式 | GPU VRAM | RAM | 說明 |
|------|---------|-----|------|
| 3B 模型推論 | 2 GB | 8 GB | 任何現代 GPU |
| 7B 模型推論 | 6 GB | 16 GB | RTX 3060 以上 |
| 純 CPU 推論 | 無 GPU | 32 GB | 可執行但速度極慢 |

**開發與測試環境：** RTX 4060（8GB VRAM）、32GB DDR5 RAM、Windows 11

---

## 12. 免責聲明

本平台所有分析結果、投資評級、回測績效及 LLM 生成報告**僅供技術展示與學術研究目的**，不構成任何形式的投資建議。

股市投資涉及重大風險，歷史績效不代表未來表現。量化回測存在過度擬合（overfitting）及前視偏差（look-ahead bias）等固有限制。請在做出任何投資決策前諮詢合格的財務顧問。

---

*FinSage v1.0 — Built with Qwen2.5 · ChromaDB · PyPortfolioOpt · Streamlit*
