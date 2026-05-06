"""
Generate FinSage project presentation (PowerPoint) — detailed version.
Run: python scripts/generate_ppt.py
Output: FinSage_Presentation.pptx (in project root)
"""
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pathlib import Path

# ── Color palette ─────────────────────────────────────────────────────────────
C_NAVY   = RGBColor(0x1a, 0x23, 0x4e)
C_TEAL   = RGBColor(0x0d, 0x9e, 0x8b)
C_DARK   = RGBColor(0x1e, 0x29, 0x3b)
C_LIGHT  = RGBColor(0xf0, 0xf4, 0xf8)
C_WHITE  = RGBColor(0xff, 0xff, 0xff)
C_GRAY   = RGBColor(0x64, 0x74, 0x8b)
C_YELLOW = RGBColor(0xf5, 0x9e, 0x0b)
C_GREEN  = RGBColor(0x16, 0xa3, 0x4a)
C_BLUE   = RGBColor(0x60, 0xa5, 0xfa)
C_PURPLE = RGBColor(0xc0, 0x84, 0xfc)
C_ORANGE = RGBColor(0xf9, 0x73, 0x16)
C_RED    = RGBColor(0xdc, 0x26, 0x26)


# ── Low-level helpers ──────────────────────────────────────────────────────────

def set_bg(slide, color: RGBColor):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_textbox(slide, text, left, top, width, height,
                font_size=18, bold=False, color=C_WHITE,
                align=PP_ALIGN.LEFT, wrap=True):
    txBox = slide.shapes.add_textbox(
        Inches(left), Inches(top), Inches(width), Inches(height)
    )
    tf = txBox.text_frame
    tf.word_wrap = wrap
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.size = Pt(font_size)
    run.font.bold = bold
    run.font.color.rgb = color
    return txBox


def add_bullet_box(slide, items, left, top, width, height,
                   font_size=15, title=None, title_color=C_TEAL,
                   text_color=C_LIGHT, bullet="▶ ", title_size=None):
    txBox = slide.shapes.add_textbox(
        Inches(left), Inches(top), Inches(width), Inches(height)
    )
    tf = txBox.text_frame
    tf.word_wrap = True

    if title:
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT
        run = p.add_run()
        run.text = title
        run.font.size = Pt(title_size or font_size + 2)
        run.font.bold = True
        run.font.color.rgb = title_color
    else:
        tf.paragraphs[0].text = ""

    for item in items:
        p = tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        run = p.add_run()
        run.text = f"{bullet}{item}"
        run.font.size = Pt(font_size)
        run.font.color.rgb = text_color
    return txBox


def add_rect(slide, left, top, width, height, color: RGBColor,
             line_color=None):
    from pptx.util import Pt as _Pt
    shape = slide.shapes.add_shape(
        1, Inches(left), Inches(top), Inches(width), Inches(height)
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    lc = line_color or color
    shape.line.color.rgb = lc
    return shape


def add_divider(slide, top, color=C_TEAL, width=9.5, left=0.25):
    shape = slide.shapes.add_shape(
        1, Inches(left), Inches(top), Inches(width), Inches(0.04)
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.color.rgb = color


def slide_header(slide, title, subtitle=None):
    """Standard slide header: navy bar + title + optional subtitle."""
    add_rect(slide, 0, 0, 10, 0.7, C_NAVY)
    add_textbox(slide, title, 0.3, 0.1, 9.0, 0.55,
                font_size=26, bold=True, color=C_WHITE)
    if subtitle:
        add_textbox(slide, subtitle, 0.3, 0.68, 9.0, 0.38,
                    font_size=12, color=C_GRAY)
    add_divider(slide, 0.75)


# ── Slide builders ────────────────────────────────────────────────────────────

def slide_title(prs):
    """Slide 1: Title."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide, C_NAVY)

    add_rect(slide, 0, 0, 10, 0.55, C_TEAL)
    add_rect(slide, 0, 6.95, 10, 0.55, C_TEAL)

    add_textbox(slide, "FinSage", 0.5, 0.75, 9, 1.3,
                font_size=58, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER)
    add_textbox(slide, "GenAI 驅動的智慧股票分析平台",
                0.5, 2.1, 9, 0.8,
                font_size=24, color=C_TEAL, align=PP_ALIGN.CENTER)
    add_divider(slide, 3.0, width=9.5)

    add_textbox(slide,
                "本地 LLM 推論  ｜  RAG 混合搜尋  ｜  量化回測  ｜  投資組合最佳化",
                0.5, 3.2, 9, 0.55,
                font_size=15, color=C_LIGHT, align=PP_ALIGN.CENTER)
    add_textbox(slide,
                "Qwen2.5-7B · NF4 4-bit 量化 · ChromaDB · BM25+RRF · PyPortfolioOpt · Streamlit",
                0.5, 3.85, 9, 0.5,
                font_size=12, color=C_GRAY, align=PP_ALIGN.CENTER)

    stats = [("45", "項測試通過"), ("8", "功能頁面"), ("679", "向量文件"), ("4", "回測策略")]
    for i, (n, label) in enumerate(stats):
        x = 1.0 + i * 2.1
        add_rect(slide, x, 4.55, 1.8, 1.3, C_DARK)
        add_textbox(slide, n, x, 4.6, 1.8, 0.7,
                    font_size=30, bold=True, color=C_TEAL, align=PP_ALIGN.CENTER)
        add_textbox(slide, label, x, 5.3, 1.8, 0.45,
                    font_size=11, color=C_LIGHT, align=PP_ALIGN.CENTER)

    add_textbox(slide, "GenAI 系統平台開發工程師 — 技術作品集",
                0.5, 6.15, 9, 0.45,
                font_size=13, color=C_YELLOW, align=PP_ALIGN.CENTER)


def slide_problem(prs):
    """Slide 2: Problem definition & solution."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide, C_DARK)
    slide_header(slide, "問題背景與解決方案",
                 "為什麼需要 FinSage？傳統股票分析的痛點")

    # Pain points
    add_bullet_box(slide, [
        "資訊碎片化：財報、新聞、技術指標分散在不同平台，需人工整合",
        "分析延遲：人工閱讀新聞、計算指標耗時，錯失即時機會",
        "專業門檻高：散戶難以解讀 MACD 背離、布林收斂等技術訊號",
        "商業服務昂貴：Bloomberg Terminal 年費 $24,000；個人投資者難以負擔",
        "黑盒風險：商業 AI 投資工具無法得知推論來源與依據",
    ], 0.3, 0.85, 4.7, 2.7, font_size=12,
        title="傳統方案的痛點", title_color=C_RED, bullet="✗ ")

    # FinSage solution
    add_bullet_box(slide, [
        "端到端自動化：爬取 → 向量化 → LLM 生成報告，一鍵完成",
        "透明推論：RAG 顯示所有參考來源，LLM 不幻覺（有依據才回答）",
        "零成本：完全本地部署，無 API 費用，消費級 GPU 可執行",
        "多維分析：技術面 + 基本面 + 消息面 + AI 解讀四維度整合",
        "可驗證：回測引擎讓策略在歷史資料上量化驗證效能",
    ], 5.2, 0.85, 4.7, 2.7, font_size=12,
        title="FinSage 的解法", title_color=C_GREEN, bullet="✓ ")

    add_divider(slide, 3.65, color=C_GRAY)

    # Core design philosophy
    add_textbox(slide, "核心設計哲學", 0.3, 3.75, 9.5, 0.4,
                font_size=16, bold=True, color=C_TEAL)

    principles = [
        ("開源優先", "Qwen2.5 + ChromaDB + pandas\n零授權成本"),
        ("本地推論", "資料不離機\n隱私完全保護"),
        ("透明可解釋", "RAG 來源可追溯\n非黑盒決策"),
        ("模組化架構", "各層獨立可替換\n易於擴充維護"),
    ]
    for i, (title, desc) in enumerate(principles):
        x = 0.3 + i * 2.4
        add_rect(slide, x, 4.2, 2.2, 2.0, C_NAVY)
        add_textbox(slide, title, x + 0.1, 4.28, 2.0, 0.45,
                    font_size=13, bold=True, color=C_TEAL)
        add_textbox(slide, desc, x + 0.1, 4.75, 2.0, 1.3,
                    font_size=11, color=C_LIGHT)


def slide_overview(prs):
    """Slide 3: System overview — four pillars."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide, C_DARK)
    slide_header(slide, "四大技術支柱",
                 "FinSage 的核心能力模組")

    pillars = [
        ("🧠 智慧 LLM 引擎",
         C_TEAL,
         [
             "Qwen2.5-7B-Instruct 本地部署",
             "NF4 4-bit 量化 → ~4.5 GB VRAM",
             "ChatML 格式 + RLHF 指令對齊",
             "串流逐 token 輸出，零延遲體驗",
             "OpenCC 自動轉台灣繁體中文",
             "雙模型切換：7B 精度 vs 3B 速度",
         ]),
        ("📚 RAG 知識增強",
         C_GREEN,
         [
             "即時爬取股票新聞（Yahoo RSS / MoneyDJ）",
             "滑動視窗切塊 (512/64 chars overlap)",
             "多語言向量嵌入 (MiniLM-L12, 384 維)",
             "ChromaDB HNSW 持久化索引",
             "混合搜尋：BM25 稀疏 + Dense 稠密",
             "RRF 融合 + CrossEncoder 精排",
         ]),
        ("📈 量化分析引擎",
         C_YELLOW,
         [
             "技術指標：RSI / MACD / BBands / OBV / ATR",
             "pandas-ta 向量化計算（無 for loop）",
             "4 種策略回測：SMA / RSI / MACD / BBands",
             "成本模型：佣金率 + 滑點 bps",
             "訊號 shift(1) 嚴防前視偏差",
             "績效指標：Sharpe / MDD / 勝率 / 年化報酬",
         ]),
        ("💼 投資組合最佳化",
         C_PURPLE,
         [
             "Markowitz 現代投資組合理論（1952）",
             "有效前緣視覺化（Expected Return vs σ）",
             "4 種配置策略：MaxSharpe / MinVol / 風險平價 / 等權重",
             "PyPortfolioOpt 求解 Quadratic Programming",
             "協方差矩陣估計 + Ledoit-Wolf 收縮",
             "LLM 自動生成配置建議文字報告",
         ]),
    ]

    for i, (title, color, items) in enumerate(pillars):
        col = i % 2
        row = i // 2
        x = 0.25 + col * 4.9
        y = 0.9 + row * 3.25
        add_rect(slide, x, y, 4.65, 3.0, C_NAVY)
        add_rect(slide, x, y, 4.65, 0.45, color)
        add_textbox(slide, title, x + 0.1, y + 0.05, 4.45, 0.38,
                    font_size=13, bold=True, color=C_DARK)
        for j, item in enumerate(items):
            add_textbox(slide, f"• {item}", x + 0.1, y + 0.52 + j * 0.4,
                        4.45, 0.38, font_size=10, color=C_LIGHT)


def slide_architecture(prs):
    """Slide 4: Detailed system architecture."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide, C_DARK)
    slide_header(slide, "系統分層架構",
                 "七層架構設計，各層職責清晰，可獨立替換")

    layers = [
        ("展示層",    "Streamlit 8 頁多頁應用 — Home / 股票分析 / 投組 / 模型 / 回測 / 歷史 / RAG評估 / AI顧問 / 多股比較",
         C_TEAL, "frontend/"),
        ("API 層",    "FastAPI + Pydantic v2 — /stocks/* /portfolio/* /models/* /history/* — CORS + lifespan 管理",
         C_BLUE, "app/"),
        ("協調層",    "analyzer.py — RAG ingest → 技術分析 → 建構 Prompt → LLM 推論 → 回傳 AnalysisResult",
         C_YELLOW, "src/llm/"),
        ("RAG 引擎",  "retriever.py + hybrid_retriever.py — ingest / retrieve / retrieve_compressed / retrieve_hybrid",
         C_GREEN, "src/rag/"),
        ("LLM 推論",  "model_manager.py — 懶加載 / NF4量化 / SDPA加速 / 串流 / OpenCC / 雙模型切換",
         C_TEAL, "src/llm/"),
        ("資料層",    "stock_fetcher.py + news_scraper.py + forex.py — yfinance / MoneyDJ / Yahoo RSS / Frankfurter",
         C_ORANGE, "src/data/"),
        ("持久化層",  "SQLite（ORM：AnalysisHistory / PortfolioSnapshot / WatchlistItem）+ ChromaDB（向量庫）",
         C_PURPLE, "src/db/"),
    ]

    for i, (label, desc, color, path) in enumerate(layers):
        y = 0.88 + i * 0.85
        add_rect(slide, 0.25, y, 1.45, 0.68, color)
        add_textbox(slide, label, 0.27, y + 0.1, 1.41, 0.48,
                    font_size=11, bold=True, color=C_DARK, align=PP_ALIGN.CENTER)
        add_rect(slide, 1.75, y, 7.55, 0.68, C_NAVY)
        add_textbox(slide, desc, 1.85, y + 0.08, 6.6, 0.55,
                    font_size=10.5, color=C_LIGHT)
        add_textbox(slide, path, 8.5, y + 0.15, 1.2, 0.38,
                    font_size=9, color=color, align=PP_ALIGN.RIGHT)
        if i < len(layers) - 1:
            add_textbox(slide, "↕", 0.78, y + 0.68, 0.9, 0.2,
                        font_size=9, color=C_GRAY, align=PP_ALIGN.CENTER)

    add_textbox(slide,
                "請求路徑（分析）：Browser → Streamlit → analyzer.py → RAG + LLM → 串流回傳 → 前端即時渲染",
                0.25, 6.9, 9.5, 0.35, font_size=11, color=C_YELLOW)


def slide_data_pipeline(prs):
    """Slide 5: Data acquisition pipeline."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide, C_DARK)
    slide_header(slide, "資料擷取管線",
                 "多源資料整合：股價 / 財報 / 新聞 / 匯率")

    # Data sources
    sources = [
        ("yfinance", C_BLUE,
         ["股票 OHLCV 歷史資料（最多 10 年）",
          "即時報價 / 盤中資料",
          "基本面：本益比 / 市值 / 殖利率",
          "財報摘要：EPS / 毛利率 / 自由現金流"]),
        ("Yahoo Finance RSS", C_ORANGE,
         ["英文財經新聞即時 RSS Feed",
          "標題 + 摘要 + 發布時間 + 來源",
          "支援美股 / 港股 / 歐股",
          "免金鑰，無請求限制"]),
        ("MoneyDJ 爬蟲", C_GREEN,
         ["台股專屬中文財經新聞",
          ".TW / .TWO 後綴自動觸發",
          "BeautifulSoup4 HTML 解析",
          "包含法人動態 / 產業分析"]),
        ("Frankfurter API", C_TEAL,
         ["即時匯率（歐洲央行資料源）",
          "無需 API 金鑰，免費使用",
          "TWD 不支援 → 橋接 USD 計算",
          "TTL=1hr 快取，避免過度請求"]),
    ]

    for i, (name, color, items) in enumerate(sources):
        col = i % 2
        row = i // 2
        x = 0.25 + col * 4.9
        y = 0.88 + row * 2.75
        add_rect(slide, x, y, 4.65, 0.4, color)
        add_textbox(slide, name, x + 0.1, y + 0.05, 4.4, 0.32,
                    font_size=13, bold=True, color=C_DARK)
        add_rect(slide, x, y + 0.4, 4.65, 2.1, C_NAVY)
        for j, item in enumerate(items):
            add_textbox(slide, f"• {item}", x + 0.1, y + 0.48 + j * 0.48,
                        4.45, 0.44, font_size=11, color=C_LIGHT)

    add_divider(slide, 6.45, color=C_GRAY)
    add_bullet_box(slide, [
        "多幣別自動換算：.TW→TWD, .HK→HKD, .T→JPY, 預設 BASE_CURRENCY=TWD",
        "ingest TTL 快取：_INGEST_TTL=3600，同一 ticker 1 小時內不重複爬取，節省頻寬",
        "資料品質：clean_text() 去除 HTML 標籤 / URL / 特殊字元，chunk_text() 滑動視窗切塊",
    ], 0.25, 6.5, 9.5, 1.0, font_size=11, bullet="▸ ", title=None, text_color=C_LIGHT)


def slide_llm_model(prs):
    """Slide 6: LLM model selection & inference design."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide, C_DARK)
    slide_header(slide, "LLM 選型與推論設計",
                 "為什麼選 Qwen2.5？如何設計高效串流推論？")

    # Why Qwen2.5
    add_bullet_box(slide, [
        "原生中文支援：在 3 兆 token（中英混合）資料上預訓練，中文理解顯著優於 LLaMA/Mistral",
        "GQA（Grouped Query Attention）架構：多查詢共享 Key/Value，推論時 KV-cache 記憶體減少 ~4×",
        "RLHF 指令對齊：Instruct 版經 SFT + RLHF 微調，遵循指令能力強，結構化輸出穩定",
        "ChatML 格式：<|im_start|>role\\ncontent<|im_end|> 標準化，避免角色混淆",
        "開源可控：Apache 2.0 授權，可本地部署、可微調，無 API 費用",
    ], 0.3, 0.88, 9.5, 2.35, font_size=12,
        title="選擇 Qwen2.5-Instruct 的理由", title_color=C_TEAL)

    # Dual model
    add_rect(slide, 0.3, 3.35, 9.5, 0.38, C_NAVY)
    add_textbox(slide, "雙模型架構設計", 0.45, 3.4, 9.2, 0.3,
                font_size=14, bold=True, color=C_YELLOW)

    cols = [
        ("Qwen2.5-7B-Instruct", C_TEAL,
         ["7.62B 參數 · 28 層 Transformer",
          "隱藏維度 3584 · 28 個注意力頭",
          "GQA: 4 個 KV Head",
          "適合：深度分析報告 / 投組建議",
          "速度：~60 tokens/sec (RTX 4060)"]),
        ("Qwen2.5-3B-Instruct", C_BLUE,
         ["3.09B 參數 · 36 層 Transformer",
          "隱藏維度 2048 · 16 個注意力頭",
          "GQA: 8 個 KV Head",
          "適合：快速問答 / 比較測試",
          "速度：~150 tokens/sec (RTX 4060)"]),
        ("ModelManager 設計", C_PURPLE,
         ["懶加載：首次呼叫才載入模型",
          "switch() 切換前呼叫 unload()",
          "gc.collect() + cuda.empty_cache()",
          "Streamlit 跨頁快取：model_cache.py",
          "active_mode 記錄當前使用模型"]),
    ]
    for i, (title, color, items) in enumerate(cols):
        x = 0.3 + i * 3.2
        add_rect(slide, x, 3.8, 3.0, 0.38, color)
        add_textbox(slide, title, x + 0.08, 3.85, 2.84, 0.3,
                    font_size=11, bold=True, color=C_DARK)
        add_rect(slide, x, 4.18, 3.0, 2.05, C_NAVY)
        for j, item in enumerate(items):
            add_textbox(slide, f"• {item}", x + 0.1, 4.25 + j * 0.38,
                        2.8, 0.35, font_size=10, color=C_LIGHT)

    # Streaming
    add_bullet_box(slide, [
        "TextIteratorStreamer：多執行緒架構，主執行緒逐 token 讀取，子執行緒執行 model.generate()",
        "Streamlit 前端：for token in streamer: placeholder.write(buffer)，視覺上即時顯示",
        "OpenCC s2twp.json：將模型輸出的簡體字自動轉為台灣繁體（例：「优化」→「優化」）",
    ], 0.3, 6.35, 9.5, 1.05, font_size=11, bullet="▸ ",
        title="串流輸出 + 繁體轉換", title_color=C_TEAL, title_size=13)


def slide_quantization(prs):
    """Slide 7: NF4 quantization deep dive."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide, C_DARK)
    slide_header(slide, "NF4 量化原理深入解析",
                 "QLoRA (Dettmers et al., 2023) — 讓 7B 模型在 8GB GPU 上運行")

    # NF4 theory
    add_bullet_box(slide, [
        "核心假設：預訓練神經網路的權重值近似常態分布 N(0, σ²)",
        "NF4 做法：取 N(0,1) 的 16 個等機率（等面積）分位點作為量化格點",
        "等機率格點 vs 均勻格點：更多格點集中在高密度區域（靠近 0），量化誤差最小化",
        "INT4 均勻量化：-8,-7,...,+7（間距固定），在稀疏的尾部浪費精度",
        "Double Quantization（DQ）：對 NF4 的 scale constants 再做 8-bit 量化",
        "DQ 效益：進一步節省 0.37 bits/param，7B 模型約再省 ~320 MB",
    ], 0.3, 0.88, 9.5, 2.65, font_size=12,
        title="NormalFloat4 (NF4) 量化原理", title_color=C_TEAL)

    # Memory comparison table
    add_textbox(slide, "記憶體佔用對比（Qwen2.5-7B）", 0.3, 3.65, 9.5, 0.38,
                font_size=14, bold=True, color=C_TEAL)

    headers = ["精度", "位元數", "記憶體", "RTX 4060 可執行", "品質損失"]
    widths  = [1.6, 1.2, 1.6, 2.1, 2.0]
    data = [
        ["FP32", "32-bit", "~28 GB", "✗ 不可（超出）", "基準（無損）"],
        ["FP16", "16-bit", "~14 GB", "✗ 不可（超出）", "極小"],
        ["INT8", "8-bit",  "~7 GB",  "△ 勉強（無餘裕）", "小"],
        ["NF4",  "4-bit",  "~4.5 GB","✓ 可（餘 3.5 GB）", "中等（可接受）"],
    ]

    y_head = 4.1
    x_start = 0.3
    add_rect(slide, x_start, y_head, 9.5, 0.35, C_NAVY)
    x = x_start + 0.05
    for j, (h, w) in enumerate(zip(headers, widths)):
        add_textbox(slide, h, x, y_head + 0.04, w, 0.28,
                    font_size=11, bold=True, color=C_TEAL)
        x += w

    row_colors = [C_DARK, C_NAVY, C_DARK, C_NAVY]
    for i, (row, rc) in enumerate(zip(data, row_colors)):
        y_row = y_head + 0.38 + i * 0.42
        add_rect(slide, x_start, y_row, 9.5, 0.4, rc)
        x = x_start + 0.05
        text_colors = [C_LIGHT, C_LIGHT, C_LIGHT,
                       C_RED if "不可" in row[3] else (C_YELLOW if "勉強" in row[3] else C_GREEN),
                       C_LIGHT]
        for j, (cell, w) in enumerate(zip(row, widths)):
            add_textbox(slide, cell, x, y_row + 0.05, w - 0.05, 0.32,
                        font_size=10.5, color=text_colors[j])
            x += w

    # SDPA and memory optimization
    add_bullet_box(slide, [
        "attn_implementation='sdpa'：Scaled Dot Product Attention — Q·Kᵀ→Softmax→·V 融合為單一 CUDA kernel",
        "FlashAttention-2 原理：分塊計算（tiling），避免將完整 attention matrix 存入 HBM，節省 O(n²) 記憶體",
        "low_cpu_mem_usage=True：以 mmap 逐層載入，CPU RAM 峰值從 ~28GB 降至 ~8GB（避免 Windows OS Error 1455）",
    ], 0.3, 6.25, 9.5, 1.05, font_size=11, bullet="⚡ ",
        title="SDPA 加速 + Windows 記憶體優化", title_color=C_YELLOW, title_size=13)


def slide_rag_pipeline(prs):
    """Slide 8: RAG pipeline design."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide, C_DARK)
    slide_header(slide, "RAG 知識增強生成管線",
                 "Retrieval-Augmented Generation — 解決 LLM 知識截止 & 幻覺問題")

    steps = [
        ("① 爬取", C_BLUE,
         "news_scraper.py",
         "ticker 觸發 → Yahoo RSS / MoneyDJ\n→ 取得 title + summary + date + url"),
        ("② 切塊", C_TEAL,
         "preprocessor.py",
         "clean_text() 去除 HTML/URL\nchunk_text(size=512, overlap=64)"),
        ("③ 嵌入", C_GREEN,
         "embedder.py",
         "paraphrase-multilingual-MiniLM-L12-v2\n384 維向量，支援中英文混合"),
        ("④ 儲存", C_PURPLE,
         "vector_store.py",
         "ChromaDB PersistentClient\nHNSW 索引，md5 ID 去重，metadata 含來源"),
        ("⑤ 檢索", C_YELLOW,
         "retriever.py",
         "retrieve_compressed()：3× 過採樣\n→ 去重 → 截斷 180 字元/塊"),
        ("⑥ 生成", C_ORANGE,
         "model_manager.py",
         "Prompt = System + 技術摘要 + RAG 內容 + 使用者問題\n→ LLM 串流生成報告"),
    ]

    for i, (step, color, module, desc) in enumerate(steps):
        col = i % 3
        row = i // 3
        x = 0.25 + col * 3.25
        y = 0.9 + row * 2.85
        add_rect(slide, x, y, 3.0, 0.38, color)
        add_textbox(slide, step, x + 0.08, y + 0.04, 1.5, 0.3,
                    font_size=12, bold=True, color=C_DARK)
        add_textbox(slide, module, x + 1.6, y + 0.04, 1.35, 0.3,
                    font_size=9, color=C_DARK, align=PP_ALIGN.RIGHT)
        add_rect(slide, x, y + 0.38, 3.0, 2.15, C_NAVY)
        add_textbox(slide, desc, x + 0.1, y + 0.48, 2.8, 2.0,
                    font_size=11, color=C_LIGHT)
        if col < 2:
            add_textbox(slide, "→", x + 3.08, y + 0.6, 0.25, 0.5,
                        font_size=14, bold=True, color=C_TEAL)

    add_divider(slide, 6.82, color=C_GRAY)
    add_bullet_box(slide, [
        "RAG 解決的核心問題：LLM 訓練截止日後的新聞 → 注入 Context Window 讓模型「知道最新事件」",
        "幻覺抑制：有具體新聞文本支撐，模型較少生成虛假事實；retrieve_compressed 壓縮後最多 ~3000 token",
    ], 0.25, 6.88, 9.5, 0.9, font_size=11, bullet="▸ ", title=None, text_color=C_LIGHT)


def slide_embedding(prs):
    """Slide 9: Embedding model & ChromaDB."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide, C_DARK)
    slide_header(slide, "向量嵌入與 ChromaDB 設計",
                 "為什麼選 MiniLM-L12？HNSW 如何做近似最近鄰搜尋？")

    # Embedding model choice
    add_bullet_box(slide, [
        "paraphrase-multilingual-MiniLM-L12-v2：支援 50+ 語言（含中文），384 維密集向量",
        "MiniLM 蒸餾自 BERT-Large：參數量僅 ~118M，推論速度快 4~5×，精度損失可忽略",
        "L2 正規化輸出：向量長度歸一化為 1，餘弦相似度等價於點積，HNSW 計算更快",
        "為何不用 OpenAI text-embedding-ada-002？：需付費 API，且本地無法運行，資料需上傳外部",
        "Singleton 設計：embedder.py 全域一次載入，避免多請求重複加載佔用記憶體",
    ], 0.3, 0.88, 9.5, 2.5, font_size=12,
        title="嵌入模型選型", title_color=C_TEAL)

    # ChromaDB design
    add_textbox(slide, "ChromaDB 設計決策", 0.3, 3.45, 9.5, 0.4,
                font_size=14, bold=True, color=C_GREEN)

    chroma_items = [
        ("HNSW 索引\n（Hierarchical NSW）",
         C_NAVY,
         "• 圖結構近似最近鄰搜尋\n• O(log n) 查詢複雜度\n• 比 Flat index 快 ~100×\n• 精度 ~95-99%（可調 ef）"),
        ("md5 ID 去重",
         C_NAVY,
         "• 以 md5(text_chunk) 為文件 ID\n• 同一新聞重複 ingest 不重複存\n• 解決多次爬取重疊問題\n• 確保 679 筆文件無重複"),
        ("metadata 過濾",
         C_NAVY,
         "• 每筆文件存 ticker/title/date/url\n• 查詢時加 where={ticker: X}\n• 避免 A 股新聞混入 B 股分析\n• 多 ticker 可 where_or 批次查詢"),
        ("PersistentClient",
         C_NAVY,
         "• 資料落地 data/vectordb/ 目錄\n• 程式重啟後向量庫完整保留\n• 679 筆文件已持久化（2026-05）\n• 支援 EphemeralClient 做單元測試"),
    ]

    for i, (title, bg, desc) in enumerate(chroma_items):
        x = 0.25 + i * 2.42
        add_rect(slide, x, 3.9, 2.28, 0.38, C_GREEN)
        add_textbox(slide, title, x + 0.08, 3.93, 2.12, 0.32,
                    font_size=10, bold=True, color=C_DARK)
        add_rect(slide, x, 4.28, 2.28, 2.15, bg)
        add_textbox(slide, desc, x + 0.1, 4.35, 2.1, 2.0,
                    font_size=10, color=C_LIGHT)

    add_textbox(slide,
                "目前狀態：collection 'finsage_docs' 已有 679 筆向量化文件（台股 + 美股 + 港股新聞）",
                0.3, 6.55, 9.5, 0.4, font_size=12, color=C_YELLOW)


def slide_hybrid(prs):
    """Slide 10: Hybrid search + re-ranking."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide, C_DARK)
    slide_header(slide, "混合搜尋 + Re-ranking",
                 "BM25 稀疏 + 向量稠密 + RRF 融合 + CrossEncoder 精排 — 四層 RAG 升級")

    # Motivation
    add_bullet_box(slide, [
        "純向量搜尋的弱點：語意相似但關鍵字不同的文件排名過高（例：「蘋果公司」vs「Apple Inc.」新聞）",
        "純 BM25 的弱點：無法捕捉同義詞語意（「漲幅」vs「上揚」視為不同詞）",
        "混合解法：稀疏（精確匹配）+ 稠密（語意理解）互補，覆蓋兩種查詢需求",
    ], 0.3, 0.88, 9.5, 1.5, font_size=12,
        title="為什麼需要混合搜尋？", title_color=C_TEAL, bullet="")

    # BM25
    add_bullet_box(slide, [
        "BM25(q,d) = Σᵢ IDF(tᵢ) × [f(tᵢ,d) × (k₁+1)] / [f(tᵢ,d) + k₁ × (1-b+b × |d|/avgdl)]",
        "k₁=1.5（詞頻飽和係數）, b=0.75（文件長度懲罰係數）— BM25Okapi 標準參數",
        "IDF(t) = log[(N-n(t)+0.5)/(n(t)+0.5)]，罕見詞（低文件頻率）得更高分",
        "中文字符級分詞：每個 CJK 字元獨立為 token（無需 jieba），英文詞級分詞",
    ], 0.3, 2.5, 9.5, 1.9, font_size=11,
        title="BM25 稀疏檢索（rank-bm25 BM25Okapi）", title_color=C_TEAL)

    # RRF
    add_bullet_box(slide, [
        "RRF(d) = dense_w × 1/(60+rank_dense) + (1-dense_w) × 1/(60+rank_bm25)",
        "k=60：緩解高排名文件過度主導，對 top-1 vs top-2 的分數差距有平滑效果",
        "dense_weight=0.6（預設）：稍偏向語意相似度；可在 RAG 評估頁 Sidebar 即時調整",
        "核心優勢：不需要對向量分數（-1~+1）和 BM25 分數（0~∞）做歸一化，天然解決尺度問題",
    ], 0.3, 4.52, 9.5, 1.75, font_size=11,
        title="Reciprocal Rank Fusion (RRF) 融合排名", title_color=C_YELLOW)

    # CrossEncoder
    add_rect(slide, 0.3, 6.4, 9.5, 0.88, C_NAVY)
    add_textbox(slide,
                "CrossEncoder Re-ranking（可選）：BAAI/bge-reranker-base — 聯合編碼 query+document，"
                "cross-attention 捕捉細粒度交互，精排精度高於 bi-encoder。"
                "懶加載設計（首次下載 ~280MB），不影響主流程啟動。",
                0.45, 6.45, 9.1, 0.8, font_size=11, color=C_LIGHT)


def slide_rag_eval(prs):
    """Slide 11: RAG evaluation framework."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide, C_DARK)
    slide_header(slide, "RAG 品質評估框架",
                 "三維度量化評估，確保 RAG 管線品質可追蹤、可改善")

    # Three metrics
    metrics = [
        ("Context Relevance\n上下文相關性", C_BLUE,
         "衡量：檢索到的文件是否與查詢問題相關",
         "計算方法：",
         [
             "對每個 chunk，計算其 embedding 與 query embedding 的餘弦相似度",
             "分數 = mean(sim(query, chunkᵢ) for i in retrieved_chunks)",
             "門檻值 > 0.5 視為相關（可調整）",
             "反映 RAG 檢索品質，低分→改善 embedding 或查詢措辭",
         ]),
        ("Faithfulness\n忠實度", C_GREEN,
         "衡量：LLM 的回答是否基於 RAG 提供的文件",
         "計算方法：",
         [
             "提取回答中的關鍵句，查找每句在哪個 chunk 中有依據",
             "分數 = 有依據的句子數 / 總句子數",
             "高忠實度 → 模型使用了 RAG 內容而非依賴訓練記憶",
             "低忠實度 → 模型可能在產生幻覺（Hallucination）",
         ]),
        ("Answer Relevance\n回答相關性", C_TEAL,
         "衡量：最終回答是否真正回應了使用者的問題",
         "計算方法：",
         [
             "計算 answer embedding 與 question embedding 的餘弦相似度",
             "分數 = cos_sim(embed(answer), embed(question))",
             "綜合考量長度懲罰（過短/過長均降分）",
             "三指標加權平均 = 整體 RAG 品質分數",
         ]),
    ]

    for i, (title, color, subtitle, method_label, items) in enumerate(metrics):
        x = 0.25 + i * 3.25
        add_rect(slide, x, 0.88, 3.0, 0.65, color)
        add_textbox(slide, title, x + 0.1, 0.93, 2.8, 0.55,
                    font_size=11, bold=True, color=C_DARK)
        add_rect(slide, x, 1.53, 3.0, 0.38, C_DARK)
        add_textbox(slide, subtitle, x + 0.1, 1.57, 2.8, 0.32,
                    font_size=10, color=color)
        add_rect(slide, x, 1.91, 3.0, 0.3, C_NAVY)
        add_textbox(slide, method_label, x + 0.1, 1.94, 2.8, 0.25,
                    font_size=10, bold=True, color=C_YELLOW)
        add_rect(slide, x, 2.21, 3.0, 2.75, C_NAVY)
        for j, item in enumerate(items):
            add_textbox(slide, f"• {item}", x + 0.1, 2.28 + j * 0.63,
                        2.8, 0.58, font_size=10, color=C_LIGHT)

    add_divider(slide, 5.08, color=C_GRAY)

    add_bullet_box(slide, [
        "評估頁（6_RAG_Evaluation.py）：支援單筆測試（輸入問題立即評分）和批次測試（CSV 輸入）",
        "Sidebar 控制項：混合搜尋開關 + dense_weight 滑桿（0.0~1.0），即時對比純向量 vs 混合搜尋效果",
        "結果持久化：session_state 儲存所有評估紀錄，不因頁面重整而消失",
    ], 0.25, 5.15, 9.5, 1.55, font_size=12, bullet="▸ ",
        title="RAG 評估頁面設計", title_color=C_TEAL, title_size=13)


def slide_structured(prs):
    """Slide 12: Structured output & rating card."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide, C_DARK)
    slide_header(slide, "結構化 LLM 輸出與評級卡",
                 "Prompt Engineering 讓 LLM 輸出可程式化解析的 JSON 評級摘要")

    # Left: mechanism
    add_bullet_box(slide, [
        "Prompt 工程：在分析 Prompt 末尾嵌入 JSON schema 範本，要求模型「在最末尾」輸出",
        "無需 Function Calling：避免依賴模型原生工具支援，相容所有 Qwen2.5 版本",
        "解析：re.findall(r'```json(.*?)```', text, re.DOTALL) 取最後一個含 rating 鍵的區塊",
        "降級機制：json.loads() 失敗時自動降級為純文字，流程不中斷，使用者不感知錯誤",
        "strip_rating_block()：清除展示文字中的 JSON 區塊，報告與評級卡分離顯示",
    ], 0.3, 0.88, 5.6, 2.55, font_size=12,
        title="解析機制與設計", title_color=C_TEAL)

    # Right: JSON example
    json_text = ('{\n'
                 '  "rating": "買入",\n'
                 '  "confidence": 0.75,\n'
                 '  "target_price": 950.0,\n'
                 '  "stop_loss": 820.0,\n'
                 '  "risk_level": "中",\n'
                 '  "key_catalysts": [\n'
                 '    "AI 伺服器需求爆發",\n'
                 '    "CoWoS 封裝供不應求"\n'
                 '  ],\n'
                 '  "key_risks": [\n'
                 '    "中美貿易摩擦升溫",\n'
                 '    "客戶庫存去化不及"\n'
                 '  ],\n'
                 '  "time_horizon": "中線",\n'
                 '  "target_currency": "TWD"\n'
                 '}')
    add_rect(slide, 6.0, 0.88, 3.8, 3.35, C_NAVY)
    add_textbox(slide, json_text, 6.12, 0.93, 3.6, 3.25,
                font_size=9.5, color=C_GREEN)

    # StockRating dataclass
    add_bullet_box(slide, [
        "StockRating dataclass：8 個欄位 + 兩個 @property（rating_color / risk_color）",
        "rating_color：強力買入→深綠, 買入→綠, 中立→橙, 賣出→紅, 強力賣出→深紅",
        "risk_color：低風險→綠, 中風險→橙, 高風險→紅",
        "Streamlit 展示：st.metric() 顯示目標價 / 止損位，st.badge() 顯示評級 badge",
    ], 0.3, 3.55, 5.6, 1.8, font_size=12,
        title="StockRating Dataclass 設計", title_color=C_TEAL)

    # Seven sections
    add_textbox(slide, "分析報告七大結構（7-Section Prompt）", 0.3, 5.45, 9.5, 0.38,
                font_size=13, bold=True, color=C_YELLOW)
    sections = [
        "①基本面評估", "②技術面分析", "③消息面解讀",
        "④風險因素", "⑤短線展望", "⑥中線展望", "⑦投資評級",
    ]
    for i, sec in enumerate(sections):
        x = 0.3 + i * 1.35
        add_rect(slide, x, 5.9, 1.28, 0.5, C_NAVY)
        add_textbox(slide, sec, x + 0.05, 5.95, 1.18, 0.42,
                    font_size=9.5, color=C_TEAL, align=PP_ALIGN.CENTER)

    add_textbox(slide,
                "技術摘要壓縮：compute_technical_summary_compact() 將 10+ 項指標壓縮為 ~80 字元輸入 Prompt，節省約 60% Token",
                0.3, 6.55, 9.5, 0.45, font_size=11, color=C_GRAY)


def slide_portfolio(prs):
    """Slide 13: Portfolio optimization theory."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide, C_DARK)
    slide_header(slide, "投資組合最佳化理論",
                 "Modern Portfolio Theory (Markowitz, 1952) — 量化資產配置的數學基礎")

    # MPT theory
    add_bullet_box(slide, [
        "目標：在給定風險水準下最大化期望報酬，或在給定報酬水準下最小化風險",
        "投組期望報酬：E[Rₚ] = Σᵢ wᵢ × E[Rᵢ]（各資產期望報酬的加權平均）",
        "投組方差：σ²ₚ = Σᵢ Σⱼ wᵢ wⱼ σᵢⱼ = wᵀΣw（考慮資產間協方差）",
        "分散化效果：相關係數 ρ < 1 時，投組風險 < 加權個股風險，此為分散化的數學基礎",
        "有效前緣（Efficient Frontier）：在 E[R]-σ 空間中，無法在不增加風險下提升報酬的投組集合",
    ], 0.3, 0.88, 9.5, 2.45, font_size=12,
        title="Markowitz 現代投資組合理論", title_color=C_TEAL)

    # 4 methods
    methods = [
        ("最大夏普比率\nMaxSharpe", C_GREEN,
         "max (E[Rₚ]-Rƒ) / σₚ\n夏普比率最大化\n風險調整後報酬最優"),
        ("最小波動率\nMinVolatility", C_BLUE,
         "min wᵀΣw\n整體風險最小化\n保守型配置策略"),
        ("風險平價\nRisk Parity", C_YELLOW,
         "wᵢ ∝ 1/σᵢ（簡化）\n各資產風險貢獻相等\n避免單一資產主導"),
        ("等權重\nEqual Weight", C_TEAL,
         "wᵢ = 1/N\n樣本外表現常優於\n理論最優（DeMiguel 2009）"),
    ]
    for i, (name, color, formula) in enumerate(methods):
        x = 0.25 + i * 2.42
        add_rect(slide, x, 3.45, 2.28, 0.45, color)
        add_textbox(slide, name, x + 0.08, 3.5, 2.12, 0.38,
                    font_size=11, bold=True, color=C_DARK)
        add_rect(slide, x, 3.9, 2.28, 1.65, C_NAVY)
        add_textbox(slide, formula, x + 0.1, 3.97, 2.1, 1.52,
                    font_size=11, color=C_LIGHT)

    add_divider(slide, 5.65, color=C_GRAY)

    # PyPortfolioOpt details
    add_bullet_box(slide, [
        "PyPortfolioOpt：EfficientFrontier 類 → 求解 Quadratic Programming（CVXPY 後端）",
        "協方差估計：sample_cov() 標準樣本協方差，或 risk_models.CovarianceShrinkage（Ledoit-Wolf）",
        "Ledoit-Wolf 收縮：解決歷史資料期間短時協方差矩陣估計不穩定的問題（正則化收縮向對角矩陣）",
        "最佳化結果：weights dict + expected_annual_return + annual_volatility + sharpe_ratio",
        "視覺化：有效前緣圖（多個最佳化點）+ 配置圓餅圖，Streamlit Plotly 渲染",
    ], 0.25, 5.72, 9.5, 1.5, font_size=12, bullet="▸ ",
        title="PyPortfolioOpt 實作細節", title_color=C_TEAL, title_size=13)


def slide_backtesting(prs):
    """Slide 14: Backtesting engine design."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide, C_DARK)
    slide_header(slide, "回測引擎設計",
                 "純 pandas 向量化引擎 — 嚴格避免前視偏差，含完整成本模型")

    # 4 strategies
    strategies = [
        ("SMA 雙均線交叉", C_TEAL,
         "SMA_20 > SMA_60 → 買入\nSMA_20 < SMA_60 → 賣出\n捕捉中長期趨勢行情"),
        ("RSI 超買超賣", C_GREEN,
         "RSI_14 < 30 → 買入（超賣）\nRSI_14 > 70 → 賣出（超買）\n適合震盪橫盤行情"),
        ("MACD 動能策略", C_YELLOW,
         "MACD_Histogram > 0 → 買入\nMACD_Histogram < 0 → 賣出\n動能方向改變時進出"),
        ("布林通道突破", C_PURPLE,
         "收盤 < 下軌 → 買入（低估）\n收盤 > 上軌 → 賣出（高估）\n標準差帶：20日均±2σ"),
    ]
    for i, (name, color, desc) in enumerate(strategies):
        x = 0.25 + i * 2.42
        add_rect(slide, x, 0.88, 2.28, 0.42, color)
        add_textbox(slide, name, x + 0.08, 0.92, 2.12, 0.34,
                    font_size=11, bold=True, color=C_DARK)
        add_rect(slide, x, 1.3, 2.28, 1.55, C_NAVY)
        add_textbox(slide, desc, x + 0.1, 1.37, 2.1, 1.42,
                    font_size=11, color=C_LIGHT)

    # Anti look-ahead bias
    add_bullet_box(slide, [
        "訊號延遲執行：signal = compute_signal(df)，持倉 = signal.shift(1)，避免用「明日才有的收盤價」做當日決策",
        "向量化計算：所有指標與訊號一次性計算，無 for loop 逐日模擬，速度快 ~100×",
        "成本模型：每次方向改變（由 0→1 或 1→0）扣除 commission_rate + slippage_bps",
        "cost_drag = (commission_rate + slippage_bps/10000) × 2 × 交易次數 / 總報酬（可視化）",
        "買持基準（Buy & Hold）：與所有策略並排比較，量化策略的實際超額報酬",
    ], 0.25, 3.0, 9.5, 2.35, font_size=12, bullet="✔ ",
        title="工程設計：嚴格防前視偏差 + 成本模型", title_color=C_YELLOW)

    # Performance metrics
    add_textbox(slide, "績效指標一覽", 0.3, 5.45, 9.5, 0.38,
                font_size=13, bold=True, color=C_TEAL)
    kpis = [
        ("總報酬率", "(期末淨值-初始)/初始"),
        ("年化報酬率", "(1+R)^(252/天數)-1"),
        ("夏普比率", "(R-Rƒ)/σ × √252"),
        ("最大回撤", "max(peak-trough)/peak"),
        ("勝率", "獲利交易數/總交易數"),
        ("成本拖累", "實際報酬-無成本報酬"),
    ]
    for i, (name, formula) in enumerate(kpis):
        x = 0.25 + i * 1.62
        add_rect(slide, x, 5.88, 1.55, 0.4, C_NAVY)
        add_textbox(slide, name, x + 0.06, 5.9, 1.43, 0.18,
                    font_size=9.5, bold=True, color=C_TEAL)
        add_textbox(slide, formula, x + 0.06, 6.09, 1.43, 0.18,
                    font_size=8.5, color=C_LIGHT)

    add_textbox(slide, "LLM 策略評估：回測完成後自動調用 analyze_strategy()，生成自然語言解讀報告",
                0.25, 6.38, 9.5, 0.4, font_size=11, color=C_GRAY)


def slide_finetune(prs):
    """Slide 15: QLoRA fine-tuning architecture."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide, C_DARK)
    slide_header(slide, "QLoRA 微調架構設計",
                 "Parameter-Efficient Fine-Tuning — 以少量資料讓 LLM 精通台股財報語言")

    # LoRA theory
    add_bullet_box(slide, [
        "核心假設（Hu et al., 2022）：預訓練 LLM 的權重更新矩陣 ΔW 具有低秩結構",
        "LoRA 做法：ΔW ≈ A × B，其中 A ∈ R^(d×r)，B ∈ R^(r×k)，r << min(d,k)",
        "只訓練 A、B 兩個小矩陣，原始權重 W 凍結，可訓練參數量從 7B → ~17M（減少 ~99.8%）",
        "推論時：W' = W + αΔW/r = W + α(AB)/r，無額外推論延遲（可合併）",
        "LoRA rank=16, alpha=32：alpha/rank=2 為 learning rate 的有效縮放因子",
    ], 0.3, 0.88, 9.5, 2.6, font_size=12,
        title="LoRA 低秩適應原理（Hu et al., 2022）", title_color=C_TEAL)

    # QLoRA combination
    add_bullet_box(slide, [
        "QLoRA = NF4 量化基底模型 + LoRA 適配器：基底凍結並量化，只訓練 LoRA 小矩陣",
        "記憶體效益：全參數微調需 ~56 GB（FP32）→ QLoRA 約 8-10 GB（含梯度 + 優化器狀態）",
        "PEFT 配置：target_modules=['q_proj','v_proj']（注意力層的 Query/Value 投影矩陣）",
        "訓練精度：bf16（梯度計算），量化基底 nf4（前向傳播），paged_adamw_8bit 優化器",
    ], 0.3, 3.6, 9.5, 1.9, font_size=12,
        title="QLoRA = NF4 量化 + LoRA（Dettmers et al., 2023）", title_color=C_GREEN)

    # Dataset design
    add_textbox(slide, "微調資料集設計（規劃）", 0.3, 5.6, 9.5, 0.38,
                font_size=13, bold=True, color=C_YELLOW)

    dataset_cols = [
        ("訓練資料來源", C_NAVY,
         "• 台股季報 + 法說會逐字稿\n• Yahoo Finance 分析師報告\n• 本系統歷史 LLM 輸出（DPO）\n• 目標：~5000 筆指令對"),
        ("任務格式", C_NAVY,
         "• Instruction：分析 {ticker}\n• Input：技術摘要 + 新聞\n• Output：7段分析 + JSON卡\n• ChatML 格式封裝"),
        ("評估指標", C_NAVY,
         "• ROUGE-L（文字相似度）\n• BERTScore（語意相似度）\n• 結構化輸出解析成功率\n• 人工盲評（vs base model）"),
    ]
    for i, (title, bg, desc) in enumerate(dataset_cols):
        x = 0.25 + i * 3.25
        add_rect(slide, x, 6.05, 3.0, 0.3, C_YELLOW)
        add_textbox(slide, title, x + 0.08, 6.08, 2.84, 0.24,
                    font_size=10, bold=True, color=C_DARK)
        add_rect(slide, x, 6.35, 3.0, 1.1, bg)
        add_textbox(slide, desc, x + 0.08, 6.38, 2.84, 1.05,
                    font_size=9.5, color=C_LIGHT)


def slide_features(prs):
    """Slide 16: Feature gallery — 8 pages."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide, C_DARK)
    slide_header(slide, "8 大功能頁面",
                 "Streamlit 多頁應用 — 完整覆蓋個人投資者的分析工作流")

    pages = [
        ("📊 1. 股票分析",  C_TEAL,
         "K 線圖 + 技術指標疊加\n串流 AI 深度報告\n結構化評級卡（JSON 解析）\n支援台股 / 美股 / 港股"),
        ("🗂️ 2. 投資組合",  C_GREEN,
         "多股選擇 + 配置比例\nMarkowitz 最佳化求解\n有效前緣 + 相關矩陣熱圖\nLLM 配置建議報告"),
        ("🤖 3. 模型管理",  C_BLUE,
         "一鍵載入 / 卸載模型\n7B vs 3B 同問題並排比較\n記憶體使用量即時監控\n模型狀態持久化快取"),
        ("📉 4. 回測引擎",  C_YELLOW,
         "4 種策略一鍵回測\n參數可調（均線週期 / RSI 門檻）\n淨值曲線 + 買賣訊號圖\nLLM 策略評估報告"),
        ("🗒️ 5. 歷史紀錄",  C_PURPLE,
         "分析歷史查詢 + 匯出\n投資組合快照版本管理\n自選股 CRUD（新增/刪除）\nSQLite + SQLAlchemy ORM"),
        ("🔬 6. RAG 評估",  C_ORANGE,
         "相關性/忠實度/品質三指標\n單筆測試 + CSV 批次測試\n混合搜尋 vs 純向量對比\ndense_weight 滑桿即時調整"),
        ("💬 7. AI 顧問",  C_TEAL,
         "多輪對話（含歷史上下文）\nRAG 即時注入市場資訊\nSidebar 建議問題快捷鍵\n對話歷史清除 / 匯出"),
        ("🔍 8. 多股比較",  C_GREEN,
         "最多 6 支股票並排\n正規化走勢圖（100 基準）\n相關性熱圖 + 技術指標表\n可選 AI 比較分析報告"),
    ]

    for i, (name, color, desc) in enumerate(pages):
        col = i % 4
        row = i // 4
        x = 0.22 + col * 2.42
        y = 0.9 + row * 3.15
        add_rect(slide, x, y, 2.28, 0.42, color)
        add_textbox(slide, name, x + 0.08, y + 0.06, 2.12, 0.32,
                    font_size=11, bold=True, color=C_DARK)
        add_rect(slide, x, y + 0.42, 2.28, 2.55, C_NAVY)
        add_textbox(slide, desc, x + 0.1, y + 0.5, 2.1, 2.42,
                    font_size=10.5, color=C_LIGHT)


def slide_engineering(prs):
    """Slide 17: Engineering quality & infrastructure."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide, C_DARK)
    slide_header(slide, "工程品質與基礎設施",
                 "生產級程式碼標準：型別安全 / 結構化日誌 / 完整測試 / RESTful API")

    cols = [
        ("型別安全\n& Pydantic", C_TEAL,
         [
             "全程使用 Python type hints",
             "Pydantic v2 BaseSettings：config 驗證，確保啟動時即早發現設定錯誤",
             "Pydantic v2 BaseModel：API schema，自動生成 OpenAPI 文件",
             "dataclass（StockRating, AnalysisResult, PriceHistory）：內部資料結構型別安全",
             "from __future__ import annotations：支援前向引用型別",
         ]),
        ("Loguru 日誌\n& 錯誤處理", C_YELLOW,
         [
             "loguru logger 取代 logging 標準庫：更簡潔的 API、自動 traceback 格式化",
             "日誌等級：DEBUG / INFO / WARNING / ERROR，Streamlit 頁面不顯示原始 traceback",
             "優雅降級：fetch 失敗 → fallback 值，LLM 解析失敗 → 純文字，不中斷流程",
             "TTL 快取：_INGEST_TTL（RAG）、_CACHE_TTL（匯率），避免過度請求外部服務",
             "try/except 邊界：所有外部 I/O（網路/磁碟/模型）均有 exception handling",
         ]),
        ("測試套件\n& API", C_GREEN,
         [
             "run_tests.py：45 項測試通過（含單元 + 整合測試）",
             "涵蓋：設定讀取 / 資料擷取 / 技術分析 / RAG / 投組最佳化 / 回測 / DB",
             "--skip-network：跳過需網路的測試（CI 環境友善）",
             "FastAPI + Pydantic v2：/stocks/* /portfolio/* /models/* /history/*",
             "CORS middleware + lifespan（啟動時 init_db()，關閉時釋放資源）",
             "SQLAlchemy 2.0 + SessionLocal + CRUD pattern（ORM 解耦 DB 細節）",
         ]),
    ]

    for i, (title, color, items) in enumerate(cols):
        x = 0.25 + i * 3.25
        add_rect(slide, x, 0.88, 3.0, 0.5, color)
        add_textbox(slide, title, x + 0.08, 0.92, 2.84, 0.42,
                    font_size=12, bold=True, color=C_DARK)
        add_rect(slide, x, 1.38, 3.0, 4.95, C_NAVY)
        for j, item in enumerate(items):
            add_textbox(slide, f"• {item}", x + 0.1, 1.45 + j * 0.82,
                        2.8, 0.78, font_size=10.5, color=C_LIGHT)

    add_divider(slide, 6.45, color=C_GRAY)
    add_bullet_box(slide, [
        "專案結構：config/ src/ app/ frontend/ scripts/ models/ data/ papers/（模組化，各層獨立）",
        "requirements.txt：精確版本鎖定，確保環境可重現；scripts/download_model.py 自動化模型下載",
    ], 0.25, 6.5, 9.5, 0.9, font_size=11, bullet="▸ ", title=None, text_color=C_LIGHT)


def slide_tech_stack(prs):
    """Slide 18: Technology stack summary."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide, C_DARK)
    slide_header(slide, "技術棧全覽",
                 "完整開源技術棧 — 從 GPU 底層到 Web 前端的垂直整合")

    categories = [
        ("AI / LLM 推論", C_TEAL, [
            "Qwen2.5-7B/3B-Instruct — 雙模型架構",
            "BitsAndBytes — NF4 4-bit 量化推論",
            "Accelerate — 多設備 / CPU offload",
            "Transformers — 推論 + 串流生成",
            "OpenCC — 簡繁轉換（tw 用語）",
            "PEFT — LoRA 微調適配器管理",
        ]),
        ("RAG / 向量搜尋", C_GREEN, [
            "ChromaDB — 向量持久化（HNSW 索引）",
            "sentence-transformers MiniLM-L12",
            "rank-bm25 BM25Okapi — 稀疏檢索",
            "BAAI/bge-reranker-base — CrossEncoder",
            "scikit-learn — 相似度計算輔助",
            "BeautifulSoup4 — HTML 新聞爬蟲",
        ]),
        ("量化分析", C_YELLOW, [
            "pandas-ta — RSI/MACD/BBands/OBV/ATR",
            "PyPortfolioOpt — Markowitz 最佳化",
            "yfinance — 股價 / 財報資料",
            "pandas + numpy — 向量化回測引擎",
            "CVXPY — 二次規劃求解器後端",
            "Frankfurter API — 即時匯率（免費）",
        ]),
        ("基礎設施 / UI", C_PURPLE, [
            "Streamlit 1.40 — 8 頁多頁應用",
            "FastAPI + Pydantic v2 — REST API",
            "SQLAlchemy 2.0 + SQLite — 持久化",
            "Plotly — 互動式圖表（K 線 / 熱圖）",
            "Loguru — 結構化日誌",
            "python-pptx — 簡報自動化生成",
        ]),
    ]

    for i, (cat, color, items) in enumerate(categories):
        col = i % 2
        row = i // 2
        x = 0.25 + col * 4.9
        y = 0.88 + row * 3.2
        add_rect(slide, x, y, 4.65, 0.42, color)
        add_textbox(slide, cat, x + 0.12, y + 0.06, 4.4, 0.32,
                    font_size=13, bold=True, color=C_DARK)
        add_rect(slide, x, y + 0.42, 4.65, 2.65, C_NAVY)
        for j, item in enumerate(items):
            add_textbox(slide, f"• {item}", x + 0.15, y + 0.5 + j * 0.42,
                        4.45, 0.38, font_size=11, color=C_LIGHT)


def slide_closing(prs):
    """Slide 19: Closing — achievements & future."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide, C_NAVY)
    add_rect(slide, 0, 0, 10, 0.55, C_TEAL)
    add_rect(slide, 0, 6.95, 10, 0.55, C_TEAL)

    add_textbox(slide, "專案成果與展望", 0.5, 0.65, 9, 0.65,
                font_size=28, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER)
    add_divider(slide, 1.42)

    # Stats
    stats = [
        ("45", "項測試\n通過 / 0 失敗"),
        ("8", "功能頁面\n完整覆蓋"),
        ("679", "ChromaDB\n向量文件"),
        ("4", "種回測策略\n含成本模型"),
        ("2", "個本地 LLM\n7B + 3B"),
    ]
    for i, (num, label) in enumerate(stats):
        x = 0.25 + i * 1.9
        add_rect(slide, x, 1.58, 1.8, 1.45, C_DARK)
        add_textbox(slide, num, x, 1.62, 1.8, 0.75,
                    font_size=34, bold=True, color=C_TEAL, align=PP_ALIGN.CENTER)
        add_textbox(slide, label, x, 2.38, 1.8, 0.6,
                    font_size=10, color=C_LIGHT, align=PP_ALIGN.CENTER)

    # Core achievements
    add_bullet_box(slide, [
        "完整 GenAI 鏈路：資料擷取 → 向量化 → 混合搜尋 → LLM 推論 → 結構化輸出 → Web 展示",
        "消費級 GPU 部署：RTX 4060 (8GB) 執行 Qwen2.5-7B，NF4+SDPA+mmap 三重優化",
        "工程品質：型別提示全覆蓋 · Pydantic v2 驗證 · Loguru 日誌 · SQLAlchemy ORM · 45 項測試",
        "可量化回測：4 種策略 · 嚴防前視偏差 · 完整成本模型 · LLM 自動策略評估",
    ], 0.3, 3.15, 9.5, 2.05, font_size=13, bullet="✅ ",
        title="核心技術亮點", title_color=C_TEAL, text_color=C_LIGHT)

    # Future
    add_bullet_box(slide, [
        "QLoRA 微調：以台股法說會 + 季報資料微調，提升財報語言理解精度",
        "Agent 架構：LangGraph 多步推理，自動選股 + 動態調倉 + 風險警示",
        "即時資料流：WebSocket K 線 + 盤中 RAG 更新，實現分鐘級分析",
    ], 0.3, 5.25, 9.5, 1.3, font_size=12, bullet="🚀 ",
        title="未來發展方向", title_color=C_YELLOW, text_color=C_LIGHT)

    add_textbox(slide,
                "Qwen2.5 · ChromaDB · BM25+RRF · PyPortfolioOpt · Streamlit · FastAPI",
                0.5, 6.55, 9, 0.38,
                font_size=12, color=C_GRAY, align=PP_ALIGN.CENTER)


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    prs = Presentation()
    prs.slide_width  = Inches(10)
    prs.slide_height = Inches(7.5)

    slides = [
        (slide_title,       "Title"),
        (slide_problem,     "Problem & Solution"),
        (slide_overview,    "Four Pillars"),
        (slide_architecture,"Architecture"),
        (slide_data_pipeline,"Data Pipeline"),
        (slide_llm_model,   "LLM Design"),
        (slide_quantization,"NF4 Quantization"),
        (slide_rag_pipeline,"RAG Pipeline"),
        (slide_embedding,   "Embedding & ChromaDB"),
        (slide_hybrid,      "Hybrid Search"),
        (slide_rag_eval,    "RAG Evaluation"),
        (slide_structured,  "Structured Output"),
        (slide_portfolio,   "Portfolio Theory"),
        (slide_backtesting, "Backtesting Engine"),
        (slide_finetune,    "QLoRA Fine-tuning"),
        (slide_features,    "Feature Gallery"),
        (slide_engineering, "Engineering Quality"),
        (slide_tech_stack,  "Tech Stack"),
        (slide_closing,     "Closing"),
    ]

    total = len(slides)
    print(f"Generating {total} slides...")
    for i, (fn, label) in enumerate(slides, 1):
        fn(prs)
        print(f"  [{i:2d}/{total}] {label}")

    out = Path(__file__).parent.parent / "FinSage_Presentation.pptx"
    prs.save(str(out))
    print(f"\nSaved: {out}")
    print(f"Total slides: {total}")


if __name__ == "__main__":
    main()
