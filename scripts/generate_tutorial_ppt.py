"""
Generate FinSage Code Tutorial Presentation — beginner-friendly.
Run: python scripts/generate_tutorial_ppt.py
Output: FinSage_Tutorial.pptx (in project root)
"""
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pathlib import Path

# ── Color palette（教學版，比技術版更溫和）──────────────────────────────────────
C_BG     = RGBColor(0x1a, 0x23, 0x4e)   # dark navy (title/header bg)
C_PANEL  = RGBColor(0x1e, 0x29, 0x3b)   # dark slate (content bg)
C_WHITE  = RGBColor(0xff, 0xff, 0xff)
C_LIGHT  = RGBColor(0xe8, 0xf0, 0xfe)   # near white
C_GRAY   = RGBColor(0x94, 0xa3, 0xb8)
C_TEAL   = RGBColor(0x0d, 0x9e, 0x8b)   # concept / title accent
C_GREEN  = RGBColor(0x22, 0xc5, 0x5e)   # analogy / good
C_YELLOW = RGBColor(0xf5, 0x9e, 0x0b)   # code snippet / highlight
C_BLUE   = RGBColor(0x60, 0xa5, 0xfa)   # step / info
C_PURPLE = RGBColor(0xc0, 0x84, 0xfc)   # why / rationale
C_ORANGE = RGBColor(0xf9, 0x73, 0x16)   # warning / important
C_RED    = RGBColor(0xf8, 0x71, 0x71)   # error / note
C_NAVY2  = RGBColor(0x0f, 0x17, 0x2a)   # code block bg


# ── Helpers ────────────────────────────────────────────────────────────────────

def set_bg(slide, color=C_PANEL):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def box(slide, left, top, width, height, bg_color, line_color=None):
    s = slide.shapes.add_shape(
        1, Inches(left), Inches(top), Inches(width), Inches(height)
    )
    s.fill.solid()
    s.fill.fore_color.rgb = bg_color
    lc = line_color or bg_color
    s.line.color.rgb = lc
    return s


def txt(slide, text, left, top, width, height,
        size=14, bold=False, color=C_LIGHT,
        align=PP_ALIGN.LEFT, wrap=True):
    tb = slide.shapes.add_textbox(
        Inches(left), Inches(top), Inches(width), Inches(height)
    )
    tf = tb.text_frame
    tf.word_wrap = wrap
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color
    return tb


def divider(slide, top, color=C_TEAL, width=9.5, left=0.25):
    s = slide.shapes.add_shape(
        1, Inches(left), Inches(top), Inches(width), Inches(0.04)
    )
    s.fill.solid()
    s.fill.fore_color.rgb = color
    s.line.color.rgb = color


def header(slide, title, subtitle=None, part_label=None):
    """Standard header: dark navy bar + title + optional part label."""
    box(slide, 0, 0, 10, 0.78, C_BG)
    txt(slide, title, 0.3, 0.1, 8.5, 0.58,
        size=24, bold=True, color=C_WHITE)
    if part_label:
        txt(slide, part_label, 8.5, 0.1, 1.45, 0.38,
            size=11, color=C_TEAL, align=PP_ALIGN.RIGHT)
    if subtitle:
        txt(slide, subtitle, 0.3, 0.68, 9.5, 0.32,
            size=11, color=C_GRAY)
    divider(slide, 0.82)


def bullets(slide, items, left, top, width, height,
            size=13, color=C_LIGHT, bullet="▶ ", indent=0,
            title=None, title_color=C_TEAL, title_size=None):
    tb = slide.shapes.add_textbox(
        Inches(left), Inches(top), Inches(width), Inches(height)
    )
    tf = tb.text_frame
    tf.word_wrap = True
    first = True
    if title:
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT
        r = p.add_run()
        r.text = title
        r.font.size = Pt(title_size or size + 2)
        r.font.bold = True
        r.font.color.rgb = title_color
        first = False

    for item in items:
        p = tf.add_paragraph() if not first else tf.paragraphs[0]
        first = False
        p.alignment = PP_ALIGN.LEFT
        r = p.add_run()
        r.text = " " * indent + bullet + item
        r.font.size = Pt(size)
        r.font.color.rgb = color
    return tb


def code_block(slide, code_text, left, top, width, height, size=10.5):
    """Dark code block with monospace-like appearance."""
    box(slide, left, top, width, height, C_NAVY2)
    txt(slide, code_text, left + 0.12, top + 0.1, width - 0.2, height - 0.12,
        size=size, color=C_YELLOW)


def label_box(slide, label, left, top, width, height, bg=C_TEAL, text_size=11):
    box(slide, left, top, width, height, bg)
    txt(slide, label, left + 0.06, top + 0.05, width - 0.1, height - 0.08,
        size=text_size, bold=True, color=C_BG)


def note_box(slide, text, left, top, width, height,
             bg=C_NAVY2, icon="💡", color=C_LIGHT, size=11.5):
    box(slide, left, top, width, height, bg)
    txt(slide, f"{icon} {text}", left + 0.1, top + 0.08, width - 0.15, height - 0.1,
        size=size, color=color)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE BUILDERS
# ══════════════════════════════════════════════════════════════════════════════

def s01_title(prs):
    """封面"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide, C_BG)
    box(slide, 0, 0, 10, 0.6, C_TEAL)
    box(slide, 0, 6.9, 10, 0.6, C_TEAL)

    txt(slide, "FinSage", 0.5, 0.75, 9, 1.2,
        size=54, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER)
    txt(slide, "程式碼導讀 — 初學者完全指南",
        0.5, 2.0, 9, 0.7,
        size=22, color=C_TEAL, align=PP_ALIGN.CENTER)
    divider(slide, 2.85, width=9.5)

    txt(slide, "本簡報目標：帶你逐層看懂 FinSage 的每一行程式碼是在做什麼",
        0.5, 3.05, 9, 0.5,
        size=14, color=C_LIGHT, align=PP_ALIGN.CENTER)

    chapters = [
        ("第一章", "大架構"),
        ("第二章", "資料擷取"),
        ("第三章", "RAG 管線"),
        ("第四章", "LLM 推論"),
        ("第五章", "分析引擎"),
        ("第六章", "前後端"),
    ]
    for i, (ch, label) in enumerate(chapters):
        x = 0.55 + i * 1.55
        box(slide, x, 3.72, 1.42, 1.15, C_PANEL)
        txt(slide, ch, x, 3.78, 1.42, 0.42,
            size=10, bold=True, color=C_TEAL, align=PP_ALIGN.CENTER)
        txt(slide, label, x, 4.2, 1.42, 0.42,
            size=12, color=C_LIGHT, align=PP_ALIGN.CENTER)

    txt(slide, "閱讀前不需要任何 AI 知識，只需要基本 Python 概念即可",
        0.5, 5.1, 9, 0.45,
        size=13, color=C_GREEN, align=PP_ALIGN.CENTER)
    txt(slide, "每個概念都會先給一個生活比喻，再說明程式碼如何實現",
        0.5, 5.58, 9, 0.45,
        size=12, color=C_GRAY, align=PP_ALIGN.CENTER)
    txt(slide, "★ 建議搭配 VS Code 同步對照程式碼，效果最佳",
        0.5, 6.12, 9, 0.45,
        size=12, color=C_YELLOW, align=PP_ALIGN.CENTER)


def s02_bigpicture(prs):
    """FinSage 用一句話理解"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide)
    header(slide, "第一章：大架構 — FinSage 整體是在做什麼？",
           "在看任何程式碼之前，先建立整體認知", "第一章")

    # Analogy
    box(slide, 0.25, 0.9, 9.5, 1.4, C_BG)
    txt(slide, "🏦  生活比喻", 0.4, 0.95, 9.2, 0.35,
        size=13, bold=True, color=C_GREEN)
    txt(slide,
        "想像你雇了一位 AI 股票分析師助理。你只要說「幫我分析台積電」，"
        "他就會：① 自動去網路上搜尋最新新聞  ② 計算股票的技術指標  "
        "③ 整理成一份分析報告寫給你  ④ 還能告訴你目前評級是「買入」還是「賣出」。"
        "FinSage 就是這位 AI 助理的程式碼實作。",
        0.4, 1.35, 9.2, 0.88, size=13, color=C_LIGHT)

    txt(slide, "使用者點擊「分析」之後，程式碼的旅程（共 6 站）：",
        0.25, 2.45, 9.5, 0.38, size=14, bold=True, color=C_TEAL)

    steps = [
        ("① 擷取資料", "yfinance 抓股價\n新聞爬蟲抓最新報導", C_BLUE),
        ("② 向量化", "把新聞文字轉成\n384 個數字（向量）", C_GREEN),
        ("③ 存入資料庫", "向量存入 ChromaDB\n方便之後搜尋", C_TEAL),
        ("④ 搜尋相關資訊", "用問題去搜尋\n最相關的新聞片段", C_YELLOW),
        ("⑤ 建立 Prompt", "把技術指標＋新聞\n組合成 AI 的問題單", C_ORANGE),
        ("⑥ LLM 生成報告", "Qwen2.5 逐字輸出\n分析報告給使用者", C_PURPLE),
    ]
    for i, (step, desc, c) in enumerate(steps):
        x = 0.25 + i * 1.6
        box(slide, x, 2.9, 1.5, 1.5, C_BG)
        box(slide, x, 2.9, 1.5, 0.38, c)
        txt(slide, step, x + 0.06, 2.93, 1.38, 0.3,
            size=10, bold=True, color=C_BG)
        txt(slide, desc, x + 0.08, 3.34, 1.34, 1.0,
            size=11, color=C_LIGHT)
        if i < 5:
            txt(slide, "→", x + 1.52, 3.45, 0.15, 0.38,
                size=13, bold=True, color=C_TEAL)

    txt(slide,
        "對應程式碼：src/llm/analyzer.py → analyze_stock() 函式，這個函式把以上 6 個步驟全部串起來",
        0.25, 4.52, 9.5, 0.4, size=12, color=C_YELLOW)

    note_box(slide,
             "關鍵原則：每一層只做一件事。資料層不管 AI，AI 層不管資料庫，前端層不管計算。"
             "這讓每個檔案都很容易讀懂，因為它的職責很單純。",
             0.25, 5.02, 9.5, 0.68, icon="📌", color=C_LIGHT)

    txt(slide, "整個專案的「神經中樞」是 src/llm/analyzer.py，閱讀順序建議從這裡開始。",
        0.25, 5.82, 9.5, 0.38, size=12, color=C_GRAY)


def s03_project_structure(prs):
    """專案結構地圖"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide)
    header(slide, "程式碼地圖：每個資料夾在做什麼？",
           "先認識地形，才不會讀程式碼時迷路", "第一章")

    folders = [
        ("config/", C_TEAL,
         "settings.py：整個專案的設定中心\n所有的路徑、參數都從這裡讀取\n比喻：餐廳的菜單設定檔"),
        ("src/data/", C_BLUE,
         "stock_fetcher.py：抓股價（yfinance）\nnews_scraper.py：爬新聞\nforex.py：計算匯率換算\npreprocessor.py：清理文字切成小塊"),
        ("src/rag/", C_GREEN,
         "embedder.py：把文字變向量\nvector_store.py：ChromaDB 存取\nretriever.py：搜尋最相關文件\nhybrid_retriever.py：進階混合搜尋"),
        ("src/llm/", C_PURPLE,
         "model_manager.py：載入/使用 LLM\nprompts.py：寫給 AI 的問題模板\nanalyzer.py：整合協調中心\nstructured_output.py：解析 AI 的 JSON 輸出"),
        ("src/analysis/", C_YELLOW,
         "technical.py：計算 RSI/MACD/布林通道\nsentiment.py：判斷新聞是正面/負面"),
        ("src/portfolio/", C_ORANGE,
         "optimizer.py：投資組合最佳化\nbacktester.py：策略回測引擎\nstrategy.py：綜合評分"),
        ("src/db/", C_RED,
         "database.py：初始化 SQLite 資料庫\nmodels.py：定義資料表結構\ncrud.py：新增/查詢/刪除操作"),
        ("frontend/", C_TEAL,
         "Home.py：首頁（Streamlit 入口）\npages/：8 個功能頁面\nrender_utils.py：共用 UI 工具"),
        ("app/", C_BLUE,
         "main.py：FastAPI 主程式\nrouters/：各功能的 API 路由\nschemas/：API 輸入輸出格式定義"),
    ]

    for i, (name, c, desc) in enumerate(folders):
        col = i % 3
        row = i // 3
        x = 0.25 + col * 3.25
        y = 0.95 + row * 2.12
        box(slide, x, y, 3.0, 0.35, c)
        txt(slide, name, x + 0.08, y + 0.04, 2.84, 0.27,
            size=12, bold=True, color=C_BG)
        box(slide, x, y + 0.35, 3.0, 1.6, C_BG)
        txt(slide, desc, x + 0.1, y + 0.42, 2.82, 1.5,
            size=10.5, color=C_LIGHT)

    txt(slide, "scripts/ → 工具程式（下載模型/生成 PPT/執行測試）　　models/ → 存放 LLM 模型檔案　　data/ → 向量庫與原始資料",
        0.25, 7.22, 9.5, 0.3, size=10, color=C_GRAY)


def s04_data_flow(prs):
    """完整資料流：從使用者點擊到看到報告"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide)
    header(slide, "一次分析的完整旅程：程式碼如何被呼叫？",
           "追蹤 analyze_stock('2330.TW') 被呼叫後，程式碼執行的每一步", "第一章")

    flow = [
        ("使用者",       "在 Streamlit 頁面輸入「2330.TW」\n點擊「開始分析」按鈕",
         "frontend/pages/1_Stock_Analysis.py", C_BLUE),
        ("analyzer.py",  "analyze_stock('2330.TW') 被呼叫\n① 載入 LLM ② 觸發 ingest ③ 技術分析",
         "src/llm/analyzer.py  line 44", C_TEAL),
        ("news_scraper", "fetch_news_for_ticker('2330.TW')\n抓取 Yahoo RSS / MoneyDJ 最新新聞",
         "src/data/news_scraper.py", C_GREEN),
        ("retriever",    "ingest_ticker() → 切塊 → 嵌入 → 存入 ChromaDB\n然後 retrieve_compressed() 搜尋最相關 3 篇",
         "src/rag/retriever.py", C_YELLOW),
        ("technical.py", "fetch_price_history() 抓股價\ncompute_technical_summary_compact() 計算指標",
         "src/analysis/technical.py", C_ORANGE),
        ("prompts.py",   "stock_analysis_prompt() 把三份資料\n（股票資訊＋技術摘要＋新聞）組合成 Prompt",
         "src/llm/prompts.py", C_PURPLE),
        ("model_manager","generate_stream(prompt) 逐 token 輸出\n前端即時顯示每個字",
         "src/llm/model_manager.py", C_RED),
    ]

    for i, (actor, action, path, c) in enumerate(flow):
        y = 0.92 + i * 0.87
        box(slide, 0.25, y, 1.55, 0.72, c)
        txt(slide, actor, 0.28, y + 0.16, 1.49, 0.42,
            size=11, bold=True, color=C_BG, align=PP_ALIGN.CENTER)
        box(slide, 1.85, y, 5.55, 0.72, C_BG)
        txt(slide, action, 1.95, y + 0.06, 5.35, 0.62,
            size=11, color=C_LIGHT)
        box(slide, 7.45, y, 2.3, 0.72, C_NAVY2)
        txt(slide, path, 7.52, y + 0.15, 2.2, 0.42,
            size=9.5, color=C_GRAY)
        if i < len(flow) - 1:
            txt(slide, "↓", 0.85, y + 0.73, 1.0, 0.2,
                size=10, color=C_GRAY, align=PP_ALIGN.CENTER)

    note_box(slide,
             "閱讀技巧：在 analyzer.py 的 analyze_stock() 函式中按住 Ctrl 點函式名稱可以直接跳到該函式的定義（VS Code Go to Definition）",
             0.25, 7.15, 9.5, 0.48, icon="💡")


def s05_settings(prs):
    """config/settings.py 設定系統"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide)
    header(slide, "config/settings.py — 整個專案的設定中心",
           "所有的「神秘數字」和路徑都在這裡定義，不要用硬編碼", "第一章")

    note_box(slide,
             "比喻：settings.py 就像餐廳的「設定檔」——廚師不用記憶食材放哪，查一下設定就知道。"
             "程式碼裡所有 settings.XXX 都是從這裡讀取的。",
             0.25, 0.9, 9.5, 0.65, icon="🏪", color=C_LIGHT)

    code_block(slide,
               "# config/settings.py\n"
               "class Settings(BaseSettings):\n"
               "    # 模型設定\n"
               "    BASE_MODEL_PATH: str = './models/base'   # 7B 模型存放位置\n"
               "    BASE_MODEL_3B_PATH: str = './models/base_3b'\n"
               "    ACTIVE_MODEL: str = 'base'               # 預設使用哪個模型\n\n"
               "    # RAG 設定\n"
               "    CHUNK_SIZE: int = 512        # 每塊新聞最多 512 個字元\n"
               "    CHUNK_OVERLAP: int = 64      # 相鄰兩塊重疊 64 個字元\n"
               "    RAG_TOP_K: int = 5           # 每次搜尋取前 5 篇\n\n"
               "    # 資料設定\n"
               "    BASE_CURRENCY: str = 'TWD'  # 所有股價換算成台幣\n"
               "    NEWS_MAX_ARTICLES: int = 10\n\n"
               "settings = Settings()  # 全域單例，整個專案都用這一個",
               0.25, 1.65, 9.5, 2.9, size=10.5)

    bullets(slide, [
        "Pydantic BaseSettings：自動讀取 .env 檔案，環境變數會自動覆蓋預設值（不用改程式碼就能改設定）",
        "為什麼要有 settings？避免「魔法數字」——如果到處寫 512，以後要改很麻煩；集中管理只需改一個地方",
        "ensure_dirs()：程式啟動時自動建立 logs/、data/raw/ 等目錄，避免「找不到目錄」的錯誤",
        "使用方式：from config.settings import settings  →  settings.CHUNK_SIZE",
    ], 0.25, 4.65, 9.5, 1.65, size=12,
        title="重點解析", title_color=C_TEAL)

    note_box(slide,
             "常見問題：看到 settings.BASE_MODEL_PATH 不知道值是什麼？→ 打開 config/settings.py 找對應欄位的預設值",
             0.25, 6.42, 9.5, 0.45, icon="❓", color=C_LIGHT)


def s06_yfinance(prs):
    """第二章：yfinance 抓股價"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide)
    header(slide, "第二章：資料擷取 — yfinance 如何抓股價？",
           "src/data/stock_fetcher.py — 封裝 yfinance，加上匯率換算", "第二章")

    note_box(slide,
             "比喻：yfinance 就像一個幫你查「台積電股價是多少」的 Google Assistant。"
             "你只要告訴它股票代號（2330.TW），它就去 Yahoo Finance 查資料回傳給你。",
             0.25, 0.9, 9.5, 0.65, icon="📈", color=C_LIGHT)

    code_block(slide,
               "# src/data/stock_fetcher.py — fetch_stock_info() 簡化版\n"
               "import yfinance as yf\n\n"
               "def fetch_stock_info(ticker: str) -> StockInfo:\n"
               "    yf_ticker = yf.Ticker('2330.TW')     # 建立 Ticker 物件\n"
               "    info = yf_ticker.info                  # 抓取所有基本資料（dict）\n\n"
               "    original_currency = info['currency']   # 股票原本幣別（TWD）\n"
               "    rate = get_rate_to_base('TWD', 'TWD')  # 換算匯率（1.0 不需換）\n\n"
               "    current_price = info['currentPrice'] * rate  # 換算後價格\n"
               "    return StockInfo(ticker=ticker, name=info['longName'], ...)",
               0.25, 1.65, 9.5, 2.35, size=10.5)

    code_block(slide,
               "# fetch_price_history() — 抓歷史 K 線資料\n"
               "def fetch_price_history(ticker: str) -> PriceHistory:\n"
               "    hist = yf.Ticker(ticker).history(period='1y')  # 抓 1 年資料\n"
               "    # hist 是一個 DataFrame，每列是一天：Open High Low Close Volume\n"
               "    # 例：2024-01-02  780  795  775  788  32000000\n"
               "    df = hist * rate   # 所有價格乘以匯率，統一換算成台幣\n"
               "    return PriceHistory(ticker=ticker, df=df, ...)",
               0.25, 4.1, 9.5, 1.75, size=10.5)

    bullets(slide, [
        "StockInfo dataclass：把「info 這個 dict」包裝成有型別的物件，讓其他程式碼用 stock_info.name 而非 info['longName']",
        "匯率換算：美股是 USD，港股是 HKD，全部轉成 TWD，這樣所有股票可以直接比較",
        "PriceHistory.df_native：同時保留原始幣別的資料，避免匯率換算後資料遺失",
    ], 0.25, 5.95, 9.5, 1.22, size=12, bullet="▶ ",
        title="為什麼這樣設計？", title_color=C_TEAL)


def s07_scraper(prs):
    """新聞爬蟲"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide)
    header(slide, "第二章：新聞爬蟲 — 自動讀取最新財經新聞",
           "src/data/news_scraper.py — 台股走 MoneyDJ，其他走 Yahoo RSS", "第二章")

    note_box(slide,
             "比喻：爬蟲就像僱了一個人每天早上去書報攤，幫你買指定公司的相關新聞剪下來。"
             "程式碼的「剪刀」是 requests（下載網頁）和 BeautifulSoup（解析 HTML 找到文字）。",
             0.25, 0.9, 9.5, 0.65, icon="📰", color=C_LIGHT)

    code_block(slide,
               "# 判斷要走哪條路（簡化）\n"
               "def fetch_news_for_ticker(ticker, max_articles=10):\n"
               "    if ticker.endswith('.TW') or ticker.endswith('.TWO'):\n"
               "        return _fetch_moneydj(ticker, max_articles)   # 台股 → MoneyDJ\n"
               "    else:\n"
               "        return _fetch_yahoo_rss(ticker, max_articles)  # 其他 → Yahoo RSS\n\n"
               "# Yahoo RSS 範例（簡化）\n"
               "def _fetch_yahoo_rss(ticker, max_articles):\n"
               "    url = f'https://finance.yahoo.com/rss/headline?s={ticker}'\n"
               "    resp = requests.get(url, timeout=5)  # 下載 RSS XML\n"
               "    soup = BeautifulSoup(resp.text, 'xml')\n"
               "    items = soup.find_all('item')[:max_articles]\n"
               "    return [{'title': i.title.text, 'summary': i.description.text, ...}\n"
               "            for i in items]",
               0.25, 1.65, 9.5, 2.8, size=10.5)

    bullets(slide, [
        "requests.get(url)：向指定網址發出 HTTP GET 請求，就像你在瀏覽器輸入網址，但用程式碼做",
        "BeautifulSoup：解析 HTML / XML，讓你用 soup.find('title') 直接取得標題，不用自己用 regex 解析",
        "TTL 快取（_INGEST_TTL = 3600）：同一支股票 1 小時內不重複爬取，避免網站封鎖 IP 也節省時間",
        "回傳格式：list of dict，每個 dict 含 title / summary / url / published_at，這是下一步切塊的輸入",
    ], 0.25, 4.55, 9.5, 1.75, size=12, bullet="▶ ",
        title="程式碼重點", title_color=C_TEAL)

    note_box(slide,
             "常見問題：爬蟲失敗怎麼辦？→ news_scraper.py 的每個 try/except 都有 logger.warning()，"
             "失敗時回傳空列表，不會讓整個分析流程崩潰",
             0.25, 6.42, 9.5, 0.45, icon="⚠️", color=C_LIGHT)


def s08_what_is_embedding(prs):
    """什麼是向量嵌入"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide)
    header(slide, "第三章：RAG 管線 — 什麼是「向量嵌入」？",
           "電腦不懂文字，但懂數字。嵌入把文字變成數字，讓電腦理解語意", "第三章")

    note_box(slide,
             "比喻：想像每個詞語都有一個座標位置。「漲幅」和「上漲」的座標很近，"
             "「漲幅」和「颱風」的座標很遠。向量嵌入就是這個「語意地圖上的座標系統」。",
             0.25, 0.9, 9.5, 0.75, icon="🗺️", color=C_LIGHT)

    # Visual: word → vector
    box(slide, 0.25, 1.78, 9.5, 2.0, C_BG)
    txt(slide, "文字輸入", 0.35, 1.85, 1.8, 0.35, size=12, bold=True, color=C_TEAL)
    txt(slide, "「台積電第三季\n  獲利創新高」", 0.35, 2.22, 1.9, 0.88, size=12, color=C_LIGHT)
    txt(slide, "→  嵌入模型  →", 2.35, 2.3, 2.2, 0.5,
        size=13, bold=True, color=C_YELLOW, align=PP_ALIGN.CENTER)
    txt(slide, "384 維向量（數字陣列）", 4.65, 1.85, 4.9, 0.35, size=12, bold=True, color=C_TEAL)
    code_block(slide,
               "[ 0.234, -0.156,  0.891,  0.042, -0.673,\n"
               "  0.318,  0.765, -0.234,  0.109,  0.445,\n"
               "  ... (共 384 個數字) ... ]",
               4.65, 2.22, 4.9, 0.95, size=10)

    code_block(slide,
               "# src/rag/embedder.py\n"
               "from sentence_transformers import SentenceTransformer\n\n"
               "# Singleton：全域只載入一次，避免重複佔用記憶體\n"
               "_model = None\n"
               "def get_embedder():\n"
               "    global _model\n"
               "    if _model is None:\n"
               "        _model = SentenceTransformer(\n"
               "            'paraphrase-multilingual-MiniLM-L12-v2'\n"
               "        )  # 384 維，支援中英文混合\n"
               "    return _model\n\n"
               "def embed(texts: list[str]) -> list[list[float]]:\n"
               "    return get_embedder().encode(texts).tolist()  # 每段文字 → 384 個數字",
               0.25, 3.88, 9.5, 2.45, size=10.5)

    bullets(slide, [
        "為什麼用 MiniLM-L12？：支援 50+ 種語言（含中文），體積小（~118MB），速度快，對新聞查詢夠精確",
        "384 維的意義：每個維度大致對應某個語意特徵（但無法直接解讀每個數字的意義），重要的是整體距離",
        "餘弦相似度：兩個向量的「角度」越小代表越相似，cos(0°)=1（完全相同），cos(90°)=0（毫無關聯）",
    ], 0.25, 6.43, 9.5, 1.0, size=11.5, bullet="▶ ",
        title="關鍵概念", title_color=C_TEAL)


def s09_chromadb(prs):
    """ChromaDB 向量資料庫"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide)
    header(slide, "第三章：ChromaDB — 把向量存起來，之後快速搜尋",
           "src/rag/vector_store.py — 向量資料庫的存取封裝", "第三章")

    note_box(slide,
             "比喻：ChromaDB 就像圖書館的「書架＋索引卡片」。"
             "你存入的每篇新聞（加上它的數字座標），都整齊放在書架上。"
             "查詢時不是一篇篇翻，而是直接找「座標最接近你問題的那幾篇」。",
             0.25, 0.9, 9.5, 0.75, icon="📚", color=C_LIGHT)

    code_block(slide,
               "# src/rag/vector_store.py（簡化）\n"
               "import chromadb\n\n"
               "_client = chromadb.PersistentClient(path='data/vectordb')  # 資料落地存到磁碟\n"
               "_collection = _client.get_or_create_collection('finsage_docs')\n\n"
               "# 存入文件\n"
               "def add_documents(docs: list[dict]) -> int:\n"
               "    for doc in docs:\n"
               "        _collection.add(\n"
               "            ids=[doc['id']],             # md5(內容) 當唯一 ID，重複不存\n"
               "            documents=[doc['content']],  # 原始文字\n"
               "            embeddings=[doc['embedding']],# 384 個數字\n"
               "            metadatas=[doc['metadata']]  # 來源/標題/日期/ticker\n"
               "        )\n\n"
               "# 查詢\n"
               "def query(q: str, n_results=5, ticker_filter=None):\n"
               "    q_vec = embed([q])[0]               # 把問題也變成向量\n"
               "    where = {'ticker': ticker_filter} if ticker_filter else None\n"
               "    return _collection.query(\n"
               "        query_embeddings=[q_vec],\n"
               "        n_results=n_results,\n"
               "        where=where                      # 只搜尋這支股票的新聞\n"
               "    )",
               0.25, 1.75, 9.5, 3.35, size=10)

    bullets(slide, [
        "PersistentClient：資料儲存在 data/vectordb/ 資料夾，程式重啟後向量庫完整保留（目前已有 679 筆文件）",
        "md5(內容) 作為 ID：同一篇新聞多次爬取不會重複存，自動去重（因為內容一樣 → md5 值一樣）",
        "where 過濾：查詢時加上 {'ticker': '2330.TW'}，只搜尋台積電的新聞，不會混入其他公司",
        "HNSW 索引：ChromaDB 內部用圖結構索引，查詢 679 篇文件幾乎是即時的（不是一篇篇比較）",
    ], 0.25, 5.2, 9.5, 1.65, size=12, bullet="▶ ",
        title="設計亮點", title_color=C_TEAL)


def s10_chunking(prs):
    """文字切塊"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide)
    header(slide, "第三章：文字預處理 — 為什麼要把新聞切成小塊？",
           "src/data/preprocessor.py — clean_text() + chunk_text()", "第三章")

    note_box(slide,
             "比喻：你把一本書撕成一頁一頁，再把每頁夾上「這是第幾章第幾節」的標籤存進去。"
             "查詢時你只取回最相關的幾頁，而不是整本書。這樣 AI 要讀的字數少很多。",
             0.25, 0.9, 9.5, 0.72, icon="✂️", color=C_LIGHT)

    # Before/after chunk visual
    box(slide, 0.25, 1.72, 4.65, 0.3, C_BLUE)
    txt(slide, "原始新聞（一整篇，可能 2000 字）", 0.35, 1.74, 4.45, 0.26,
        size=11, bold=True, color=C_BG)
    box(slide, 0.25, 2.02, 4.65, 1.75, C_BG)
    txt(slide,
        "台積電今日宣布第三季合併營收達新台幣5,484億元，"
        "較去年同期成長39%。法人表示這是因為CoWoS先進封裝需求大幅成長。"
        "外資持續買超...（後續 1500 字省略）",
        0.35, 2.08, 4.45, 1.65, size=11, color=C_LIGHT)

    txt(slide, "↓ chunk_text(size=512, overlap=64) ↓",
        0.25, 3.85, 4.65, 0.38, size=12, bold=True, color=C_YELLOW, align=PP_ALIGN.CENTER)

    box(slide, 0.25, 4.28, 4.65, 0.3, C_GREEN)
    txt(slide, "切成 3~4 塊，每塊最多 512 字元", 0.35, 4.3, 4.45, 0.26,
        size=11, bold=True, color=C_BG)
    for i, text in enumerate([
        "塊①：...台積電第三季合併營收\n     達5,484億，較去年+39%...",
        "塊②：...CoWoS封裝需求大幅成長\n     外資持續買超...（重疊64字）",
    ]):
        box(slide, 0.25, 4.58 + i * 1.0, 4.65, 0.88, C_BG)
        txt(slide, text, 0.35, 4.64 + i * 1.0, 4.45, 0.78, size=11, color=C_LIGHT)

    code_block(slide,
               "# src/data/preprocessor.py — chunk_text() 核心邏輯（簡化）\n"
               "def chunk_text(text, chunk_size=512, overlap=64):\n"
               "    chunks = []\n"
               "    start = 0\n"
               "    while start < len(text):\n"
               "        end = start + chunk_size\n"
               "        chunk = text[start:end]         # 取一塊\n"
               "        chunks.append(chunk)\n"
               "        start += chunk_size - overlap   # 下一塊往後移，但保留前 64 字元重疊\n"
               "    return chunks                        # 回傳所有小塊",
               5.1, 1.72, 4.65, 2.55, size=10.5)

    bullets(slide, [
        "為什麼要切塊？：LLM 的輸入有長度限制（Context Window），整篇新聞太長塞不進去",
        "為什麼要 overlap=64（重疊）？：如果一句話剛好被切斷，重疊區域確保語意的連貫性",
        "clean_text()：先去除 HTML 標籤、多餘空白、URL，再切塊，確保切出來的內容是純文字",
    ], 5.1, 4.35, 4.65, 2.2, size=11.5, bullet="▶ ",
        title="設計原因", title_color=C_TEAL)


def s11_retriever(prs):
    """retriever.py 詳解"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide)
    header(slide, "第三章：retriever.py — 把爬取、切塊、存儲、搜尋串起來",
           "這是 RAG 管線的「總指揮」，其他 RAG 元件都被它呼叫", "第三章")

    code_block(slide,
               "# src/rag/retriever.py — 兩個最重要的函式\n\n"
               "# ① ingest_ticker()：把新聞存進向量庫\n"
               "def ingest_ticker(ticker, max_articles=10):\n"
               "    articles = fetch_news_for_ticker(ticker)  # 爬新聞\n"
               "    stock_info = fetch_stock_info(ticker)     # 抓基本資料\n"
               "    documents = prepare_rag_documents(articles, ...)  # 切塊+加metadata\n"
               "    return vector_store.add_documents(documents)      # 存入 ChromaDB\n\n"
               "# ② retrieve_compressed()：搜尋最相關的文件（實際使用這個版本）\n"
               "def retrieve_compressed(query, ticker=None, n_results=3):\n"
               "    # 多撈 3 倍，再去重（同一篇新聞可能有多塊）\n"
               "    raw_chunks = vector_store.query(query, n_results=n_results*3)\n"
               "    seen_titles = set()         # 已看過的標題\n"
               "    filtered = []\n"
               "    for chunk in raw_chunks:\n"
               "        title = chunk['metadata']['title']\n"
               "        if title in seen_titles:   # 跳過重複標題\n"
               "            continue\n"
               "        seen_titles.add(title)\n"
               "        compressed = _compress_chunk(chunk['content'], max_chars=180)\n"
               "        filtered.append(compressed)  # 每塊最多 180 字元\n"
               "    return RetrievedContext(...)",
               0.25, 0.9, 9.5, 3.65, size=10)

    bullets(slide, [
        "_compress_chunk()：以句號「。」為分割點截斷，而非在句中截斷，確保每塊都是完整的語意單元",
        "3× 過採樣再去重：同一篇新聞可能被切成 chunk_0 / chunk_1 / chunk_2，去重後只保留一篇的代表塊",
        "RetrievedContext dataclass：把 query、chunks、context_text 封裝在一起，呼叫者只需要 .context_text",
        "TTL 快取（analyzer.py 的 _ingest_cache）：1 小時內同一 ticker 不重複爬取，避免每次分析都等爬蟲",
    ], 0.25, 4.65, 9.5, 1.72, size=12, bullet="▶ ",
        title="程式碼設計解析", title_color=C_TEAL)

    note_box(slide,
             "retrieve() vs retrieve_compressed()：前者保留完整文件（RAG 評估頁用），後者壓縮成 180 字/塊"
             "（實際分析用），目的是省 Prompt Token，讓 LLM 讀更快",
             0.25, 6.48, 9.5, 0.5, icon="💡")


def s12_what_is_llm(prs):
    """第四章：LLM 是什麼"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide)
    header(slide, "第四章：LLM 推論 — LLM 到底在做什麼？",
           "大型語言模型的直觀理解，不需要數學背景", "第四章")

    note_box(slide,
             "比喻：LLM 就像一個超強的「自動補字」系統。"
             "你給它一段開頭文字，它預測「下一個字最可能是什麼」，然後補上去，"
             "再預測再補，直到生成完整段落。"
             "所謂的「分析報告」就是這樣一個字一個字補出來的。",
             0.25, 0.9, 9.5, 0.82, icon="🤖", color=C_LIGHT)

    # Token flow visual
    box(slide, 0.25, 1.85, 9.5, 0.32, C_BG)
    txt(slide, "Prompt（你給的輸入）", 0.35, 1.88, 4.5, 0.26, size=12, bold=True, color=C_TEAL)
    txt(slide, "→  LLM 預測  →", 4.9, 1.88, 2.0, 0.26, size=11, color=C_YELLOW, align=PP_ALIGN.CENTER)
    txt(slide, "生成的文字（逐 token）", 7.0, 1.88, 2.7, 0.26, size=12, bold=True, color=C_GREEN)

    code_block(slide,
               "系統角色：你是 FinSage，一位專業的金融分析師...\n"
               "使用者問：請分析台積電 (2330.TW)\n"
               "  技術摘要：RSI=45.2, MACD_Hist=-2.3, 價格在SMA20以下...\n"
               "  新聞：[2025-01-15] CoWoS需求持續攀升...（180字）\n"
               "  [2025-01-14] 外資買超台積電32億...\n"
               "AI助理：                ← LLM 從這裡開始補字",
               0.25, 2.25, 9.5, 1.72, size=10.5)

    bullets(slide, [
        "Token 不等於字：LLM 讀的是「token」，中文一個字≈1 token，英文 4 個字母≈1 token",
        "Temperature 參數：temperature=0（固定，每次輸出相同）vs temperature=0.7（有創意，略帶隨機性）",
        "max_new_tokens=1024：最多生成 1024 個 token 就停，避免模型一直說個沒完",
        "do_sample=False（預設）：每次選最可能的下一個 token，輸出穩定可預測，適合分析報告",
    ], 0.25, 4.08, 9.5, 1.72, size=12, bullet="▶ ",
        title="LLM 推論關鍵概念", title_color=C_TEAL)

    note_box(slide,
             "為什麼用 Qwen2.5 而不用 GPT-4？兩個原因：① 本地部署，資料不上傳外部，保護隱私 ② 零成本，"
             "GPT-4 每次分析可能花費 0.1~0.5 美元，本地 LLM 完全免費",
             0.25, 5.9, 9.5, 0.55, icon="💰", color=C_LIGHT)


def s13_model_manager(prs):
    """model_manager.py 詳解"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide)
    header(slide, "第四章：model_manager.py — 如何載入和使用 LLM？",
           "這是整個 LLM 功能的核心，封裝了載入/切換/生成/串流四大操作", "第四章")

    code_block(slide,
               "# src/llm/model_manager.py（重要片段）\n\n"
               "class ModelManager:\n"
               "    def __init__(self):\n"
               "        self._tokenizer = None   # 文字 ↔ 數字 的轉換器\n"
               "        self._model = None       # 神經網路本體\n"
               "        self._active_mode = ''   # 目前載入哪個模型\n\n"
               "    def load(self, mode='base'):\n"
               "        if mode == self._active_mode and self.is_loaded:\n"
               "            return  # 已載入相同模型，直接跳過\n"
               "        self.unload()            # 先卸載舊模型，釋放 GPU 記憶體\n"
               "        gc.collect()             # 強制垃圾回收\n"
               "        torch.cuda.empty_cache() # 清理 GPU 快取\n"
               "        self._model = AutoModelForCausalLM.from_pretrained(\n"
               "            './models/base',\n"
               "            quantization_config=_QUANTIZATION_CONFIG,  # NF4 4-bit 量化\n"
               "            device_map='auto',        # 自動分配到 GPU / CPU\n"
               "            low_cpu_mem_usage=True,   # 用 mmap 逐層載入，省 RAM\n"
               "            attn_implementation='sdpa'# GPU 加速注意力運算\n"
               "        )",
               0.25, 0.9, 9.5, 3.25, size=10)

    code_block(slide,
               "    def generate_stream(self, prompt) -> Iterator[str]:  # 串流輸出\n"
               "        streamer = TextIteratorStreamer(self._tokenizer, skip_special_tokens=True)\n"
               "        kwargs = {'streamer': streamer, 'max_new_tokens': 1024, ...}\n"
               "        thread = Thread(target=self._model.generate, kwargs=kwargs)\n"
               "        thread.start()            # 子執行緒跑模型推論\n"
               "        for token in streamer:    # 主執行緒逐 token 取得輸出\n"
               "            yield _to_traditional(token)  # OpenCC 轉繁體後回傳\n"
               "        thread.join()             # 等子執行緒完成\n\n"
               "model_manager = ModelManager()    # 全域唯一實例（Singleton 設計模式）",
               0.25, 4.25, 9.5, 2.0, size=10)

    bullets(slide, [
        "Singleton（單例）模式：最後一行 model_manager = ModelManager() 建立全域唯一物件，整個專案共用，避免重複載入",
        "為什麼用 Thread？：model.generate() 會一直佔用 CPU/GPU 直到完成。放進 Thread 讓主執行緒可以同時處理其他事",
        "yield（生成器）：generate_stream() 是生成器函式，每次呼叫 next() 取得一個 token，前端邊收邊顯示",
    ], 0.25, 6.35, 9.5, 1.1, size=12, bullet="▶ ",
        title="關鍵設計模式", title_color=C_TEAL)


def s14_quantization_simple(prs):
    """量化簡單解釋"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide)
    header(slide, "第四章：4-bit 量化 — 讓 7B 模型塞進 8GB 顯卡",
           "為什麼 7B 模型可以在消費級 GPU 上跑？量化是關鍵", "第四章")

    note_box(slide,
             "比喻：模型的參數就像一大堆精確到小數點後 16 位的測量值（FP16）。"
             "量化就是把每個值四捨五入到只剩 4-bit 精度（NF4）——精度稍降，但檔案大小縮小 4 倍。",
             0.25, 0.9, 9.5, 0.72, icon="🗜️", color=C_LIGHT)

    # Memory comparison
    box(slide, 0.25, 1.72, 9.5, 0.3, C_BG)
    txt(slide, "記憶體占用對比（Qwen2.5-7B 為例）", 0.35, 1.75, 9.2, 0.25,
        size=13, bold=True, color=C_TEAL)
    rows = [
        ("原始 FP32（32位元）",  "~28 GB", "❌ RTX 4060 (8GB) 完全放不下", C_RED),
        ("FP16（16位元）",       "~14 GB", "❌ 放不下", C_RED),
        ("INT8（8位元）",        "~7 GB",  "△ 勉強，但沒有餘裕", C_YELLOW),
        ("NF4 4-bit（本專案用）", "~4.5 GB","✅ 放得下，還剩 3.5 GB 可用", C_GREEN),
    ]
    for i, (name, size, verdict, c) in enumerate(rows):
        y = 2.08 + i * 0.52
        box(slide, 0.25, y, 9.5, 0.48, C_BG if i % 2 == 0 else C_NAVY2)
        txt(slide, name,    0.35, y + 0.08, 3.5,  0.32, size=12, color=C_LIGHT)
        txt(slide, size,    3.9,  y + 0.08, 1.2,  0.32, size=12, bold=True, color=c)
        txt(slide, verdict, 5.2,  y + 0.08, 4.4,  0.32, size=12, color=c)

    code_block(slide,
               "# src/llm/model_manager.py — 量化設定\n"
               "from transformers import BitsAndBytesConfig\n\n"
               "_QUANTIZATION_CONFIG = BitsAndBytesConfig(\n"
               "    load_in_4bit=True,                       # 開啟 4-bit 量化\n"
               "    bnb_4bit_quant_type='nf4',               # 使用 NF4 格式（誤差最小的 4-bit 方案）\n"
               "    bnb_4bit_use_double_quant=True,          # 對 scale 值再量化一次，再省 ~320 MB\n"
               "    bnb_4bit_compute_dtype=torch.bfloat16,  # 計算時用 bf16（比 f16 更不易溢出）\n"
               ")",
               0.25, 4.2, 9.5, 1.85, size=10.5)

    bullets(slide, [
        "NF4 vs INT4：INT4 是均勻切 16 格，NF4 是依照正態分布在密集區多切幾格，量化誤差更小",
        "low_cpu_mem_usage=True：用 mmap（記憶體映射）逐層讀模型，而非一次全部放進 RAM，避免 Windows 分頁檔不足",
        "device_map='auto'：GPU 放不下的層自動移到 CPU，不會因為 VRAM 不足就報錯",
    ], 0.25, 6.15, 9.5, 1.28, size=12, bullet="▶ ",
        title="程式碼解析", title_color=C_TEAL)


def s15_prompts(prs):
    """prompts.py：Prompt 是什麼"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide)
    header(slide, "第四章：prompts.py — 怎麼跟 AI 溝通？",
           "Prompt 就是給 AI 的「填空題範本」，設計好 Prompt 輸出品質差很多", "第四章")

    note_box(slide,
             "比喻：Prompt 就像填空試卷。「請幫我分析 ___(股票)，技術指標是 ___(數字)，"
             "最新新聞是 ___(內容)，請按照以下格式回答：1.基本面 2.技術面...」"
             "每次分析只是把空格填入不同的值。",
             0.25, 0.9, 9.5, 0.75, icon="📝", color=C_LIGHT)

    code_block(slide,
               "# src/llm/prompts.py — build_chat_prompt()（ChatML 格式）\n"
               "def build_chat_prompt(system: str, user: str) -> str:\n"
               "    return (\n"
               "        f'<|im_start|>system\\n{system}<|im_end|>\\n'   # 角色設定\n"
               "        f'<|im_start|>user\\n{user}<|im_end|>\\n'       # 使用者的問題\n"
               "        f'<|im_start|>assistant\\n'                     # AI 開始回答的標記\n"
               "    )\n\n"
               "# stock_analysis_prompt() — 單股分析的 Prompt 模板\n"
               "def stock_analysis_prompt(ticker, stock_name, context, technical_summary, ...):\n"
               "    user = f'''\n"
               "請針對以下股票進行全面分析：\n"
               "## 股票資訊\n"
               "- 代號：{ticker}           ← Python f-string，自動填入變數\n"
               "- 名稱：{stock_name}\n"
               "## 技術分析摘要\n"
               "{technical_summary}         ← compute_technical_summary_compact() 的輸出\n"
               "## 相關新聞（RAG 檢索）\n"
               "{context}                   ← retrieve_compressed() 的輸出\n"
               "## 分析要求\n"
               "1. 基本面評估  2. 技術面分析  ...  7. 投資評級（買入/中立/賣出）'''\n"
               "    return build_chat_prompt(SYSTEM_FINANCIAL_ANALYST, user)",
               0.25, 1.75, 9.5, 3.45, size=10)

    bullets(slide, [
        "ChatML 格式：<|im_start|>role\\ncontent<|im_end|> 是 Qwen2.5 的「對話標記」，告訴模型誰在說話",
        "系統角色（SYSTEM_FINANCIAL_ANALYST）：告訴 AI 它是「FinSage，專業金融分析師」，決定它的「人設」",
        "f-string 填空：Python 的 f'...' 字串讓你用 {變數名} 直接插入值，這就是 Prompt 模板的實作方式",
        "7 段分析結構：Prompt 明確要求輸出 1~7 段，AI 更容易生成格式一致的報告",
    ], 0.25, 5.3, 9.5, 1.75, size=12, bullet="▶ ",
        title="Prompt 設計解析", title_color=C_TEAL)


def s16_technical_analysis(prs):
    """第五章：技術指標"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide)
    header(slide, "第五章：分析引擎 — 技術指標是什麼？程式怎麼算？",
           "src/analysis/technical.py — 用 pandas-ta 一行程式碼計算所有指標", "第五章")

    note_box(slide,
             "比喻：技術指標就是對股價做各種「統計整理」。RSI 告訴你漲太多還是跌太多，"
             "MACD 告訴你趨勢正在加速還是減速，布林通道告訴你現在股價算是正常還是異常。",
             0.25, 0.9, 9.5, 0.72, icon="📊", color=C_LIGHT)

    code_block(slide,
               "# src/analysis/technical.py — compute_indicators()\n"
               "import pandas_ta as ta\n\n"
               "def compute_indicators(df):  # df 是 K 線 DataFrame（OHLCV）\n"
               "    df.ta.sma(length=20, append=True)  # 20日移動平均線 → 欄位名：sma_20\n"
               "    df.ta.rsi(length=14, append=True)  # RSI 指標     → 欄位名：rsi_14\n"
               "    df.ta.macd(fast=12, slow=26, signal=9, append=True)\n"
               "    #   → 欄位：macd_12_26_9 / macds_12_26_9 / macdh_12_26_9\n"
               "    df.ta.bbands(length=20, std=2, append=True)\n"
               "    #   → 欄位：bbl_20_2 (下軌) / bbm_20_2 (中線) / bbu_20_2 (上軌)\n"
               "    df.columns = [c.lower() for c in df.columns]  # 統一轉小寫！\n"
               "    return df",
               0.25, 1.72, 9.5, 2.55, size=10.5)

    # Indicator explanations
    indicators = [
        ("RSI（相對強弱指標）", C_TEAL,
         "> 70 = 超買，可能反轉向下\n< 30 = 超賣，可能反彈\n介於 30-70 = 正常趨勢\n計算：上漲幅度 / 總波動的比率（14日）"),
        ("MACD（移動平均收斂散度）", C_BLUE,
         "快線(12日EMA) - 慢線(26日EMA) = MACD\n柱狀圖(Histogram) > 0 = 多頭動能\nHistogram 由負轉正 = 潛在買入訊號"),
        ("布林通道（Bollinger Bands）", C_GREEN,
         "中線 = 20日均價\n上軌 = 中線 + 2個標準差\n下軌 = 中線 - 2個標準差\n股價超出通道 = 異常波動"),
    ]
    for i, (name, c, desc) in enumerate(indicators):
        x = 0.25 + i * 3.25
        box(slide, x, 4.38, 3.0, 0.3, c)
        txt(slide, name, x + 0.08, 4.4, 2.84, 0.26, size=10.5, bold=True, color=C_BG)
        box(slide, x, 4.68, 3.0, 1.55, C_BG)
        txt(slide, desc, x + 0.1, 4.75, 2.82, 1.42, size=11, color=C_LIGHT)

    note_box(slide,
             "重要踩坑點：pandas-ta 算出來的欄位名稱是大寫（RSI_14），但搜尋時用小寫（rsi_14）。"
             "解法：最後一行 df.columns = [c.lower() for c in df.columns] 統一轉小寫。",
             0.25, 6.35, 9.5, 0.5, icon="⚠️", color=C_ORANGE, bg=C_NAVY2)


def s17_backtesting(prs):
    """回測引擎"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide)
    header(slide, "第五章：回測引擎 — 用歷史資料「時光機測試」策略",
           "src/portfolio/backtester.py — 純 pandas 向量化，嚴防前視偏差", "第五章")

    note_box(slide,
             "比喻：回測就像拿 2020-2024 的歷史股價，假裝你當時使用某個策略買賣，"
             "看看最終賺了多少或賠了多少。但有個大陷阱：不能用「明天的收盤價」來決定「今天要不要買」。",
             0.25, 0.9, 9.5, 0.72, icon="⏰", color=C_LIGHT)

    code_block(slide,
               "# src/portfolio/backtester.py — SMA 策略核心邏輯（簡化）\n\n"
               "def run_sma_strategy(df, short=20, long=60):\n"
               "    # 第一步：計算指標\n"
               "    df['sma_short'] = df['close'].rolling(short).mean()  # 20日均線\n"
               "    df['sma_long']  = df['close'].rolling(long).mean()   # 60日均線\n\n"
               "    # 第二步：產生訊號（今天的技術指標決定今天的訊號）\n"
               "    df['signal'] = (df['sma_short'] > df['sma_long']).astype(int)\n"
               "    # signal = 1 代表「此時應該持有」，0 代表「不持有」\n\n"
               "    # 第三步：延遲一天執行 ← 這行是關鍵！防前視偏差！\n"
               "    df['position'] = df['signal'].shift(1)  # 今天訊號 → 明天才買\n\n"
               "    # 第四步：計算每日報酬\n"
               "    df['daily_return'] = df['close'].pct_change()       # 今日漲跌幅\n"
               "    df['strategy_return'] = df['position'] * df['daily_return']  # 持倉×漲跌\n\n"
               "    # 第五步：扣除交易成本\n"
               "    trades = df['position'].diff().abs()       # 換手次數\n"
               "    df['strategy_return'] -= trades * 0.001425  # 佣金 0.1425%\n"
               "    return df",
               0.25, 1.72, 9.5, 3.45, size=10)

    bullets(slide, [
        "前視偏差（Look-ahead Bias）是什麼？：如果用「今天的均線」決定「今天的持倉」，等於你已經「看到今天的收盤價才買」，現實中不可能！shift(1) 強制你只能用昨天的資訊",
        ".rolling().mean()：滾動視窗計算，rolling(20) 就是取最近 20 天的資料，.mean() 算平均",
        ".pct_change()：計算每天的漲跌百分比，例如昨天 100 今天 105 → pct_change() = 0.05 (5%)",
        "向量化優勢：以上計算沒有 for loop，pandas 底層用 C++ 同時計算所有列，速度快 ~100 倍",
    ], 0.25, 5.27, 9.5, 1.72, size=12, bullet="▶ ",
        title="程式碼逐行解析", title_color=C_TEAL)


def s18_portfolio(prs):
    """投資組合最佳化"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide)
    header(slide, "第五章：投資組合最佳化 — 數學幫你決定買多少",
           "src/portfolio/optimizer.py — PyPortfolioOpt 求解最佳配置比例", "第五章")

    note_box(slide,
             "比喻：假設你有 100 萬，想買台積電、鴻海、聯發科三支股票。"
             "到底各買多少才能讓「報酬/風險比」最好？這就是最佳化要解決的問題。",
             0.25, 0.9, 9.5, 0.72, icon="⚖️", color=C_LIGHT)

    code_block(slide,
               "# src/portfolio/optimizer.py（簡化）\n"
               "from pypfopt import EfficientFrontier, risk_models, expected_returns\n\n"
               "def optimize_portfolio(price_df, method='max_sharpe'):\n"
               "    # 計算預期報酬（各股票的歷史平均年化報酬）\n"
               "    mu = expected_returns.mean_historical_return(price_df)\n"
               "    # 計算協方差矩陣（各股票之間的相關性）\n"
               "    S = risk_models.sample_cov(price_df)\n\n"
               "    ef = EfficientFrontier(mu, S)\n\n"
               "    if method == 'max_sharpe':\n"
               "        ef.max_sharpe()    # 最大化（報酬-無風險利率）/風險\n"
               "    elif method == 'min_volatility':\n"
               "        ef.min_volatility() # 最小化整體波動率\n\n"
               "    weights = ef.clean_weights()  # 取得各股票配置比例\n"
               "    perf = ef.portfolio_performance(verbose=True)\n"
               "    # 回傳：weights = {'2330.TW': 0.45, '2317.TW': 0.30, ...}\n"
               "    return weights, perf",
               0.25, 1.72, 9.5, 3.15, size=10.5)

    bullets(slide, [
        "協方差矩陣（S）是什麼？：描述每兩支股票「一起漲跌的程度」。相關性高 = 一起漲跌，分散化效果差",
        "夏普比率（Sharpe Ratio）：(年化報酬 - 無風險利率) / 年化波動率。數值越高，代表每承擔一單位風險能換到更多報酬",
        "clean_weights()：把求解出的比例四捨五入（避免 0.0001% 這種無意義的小倉位）",
        "有效前緣（Efficient Frontier）：在報酬-風險圖上，不可能在不增加風險的情況下再提高報酬的那條邊界線",
    ], 0.25, 4.97, 9.5, 1.72, size=12, bullet="▶ ",
        title="概念解析", title_color=C_TEAL)


def s19_streamlit(prs):
    """第六章：Streamlit"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide)
    header(slide, "第六章：前後端 — Streamlit 怎麼把 Python 變成網頁？",
           "frontend/ — 每個 .py 檔就是一個網頁，Python 寫完直接看結果", "第六章")

    note_box(slide,
             "比喻：Streamlit 就像「程式碼界的 PowerPoint」。"
             "你寫 st.title('Hello') 就會顯示一個大標題，"
             "st.button('分析') 就出現一個按鈕，完全不需要寫 HTML / JavaScript。",
             0.25, 0.9, 9.5, 0.72, icon="🖥️", color=C_LIGHT)

    code_block(slide,
               "# frontend/pages/1_Stock_Analysis.py（概念簡化版）\n"
               "import streamlit as st\n"
               "from src.llm.analyzer import analyze_stock\n\n"
               "st.title('📊 股票分析')              # 顯示頁面標題\n\n"
               "ticker = st.text_input('輸入股票代號', '2330.TW')  # 文字輸入框\n"
               "if st.button('開始分析'):             # 按下按鈕時執行\n\n"
               "    with st.status('分析中...'):       # 顯示進度狀態框\n"
               "        st.write('① 擷取資料...')\n"
               "        stream, chunks, tech = analyze_stock(ticker, stream=True)\n"
               "        st.write('② 技術分析完成')\n"
               "        st.write('③ 搜尋相關新聞...')\n\n"
               "    # 重要：placeholder 要在 with st.status() 結束後才建立！\n"
               "    # 否則 LLM 輸出會出現在進度條上面\n"
               "    placeholder = st.empty()           # 建立空白佔位符\n"
               "    buffer = ''\n"
               "    for token in stream:               # 逐 token 顯示\n"
               "        buffer += token\n"
               "        placeholder.markdown(buffer)   # 更新畫面",
               0.25, 1.72, 9.5, 3.32, size=10)

    bullets(slide, [
        "st.empty()：建立一個「空的佔位符」，之後可以用 placeholder.markdown(text) 隨時更新內容，這是串流顯示的關鍵",
        "多頁應用：pages/ 資料夾裡的每個 .py 就是一個頁面，Streamlit 自動產生側邊欄導覽",
        "session_state：st.session_state['history'] 存跨次請求的資料（例如對話歷史），不會因頁面刷新消失",
        "render_utils.py：共用的 UI 工具，例如 render_llm_output() 處理貨幣符號 $ 避免被當成數學公式",
    ], 0.25, 5.14, 9.5, 1.72, size=12, bullet="▶ ",
        title="Streamlit 關鍵用法", title_color=C_TEAL)


def s20_database(prs):
    """資料庫"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide)
    header(slide, "第六章：資料庫 — 如何儲存分析歷史和自選股？",
           "src/db/ — SQLite + SQLAlchemy ORM，讓資料庫操作像操作 Python 物件", "第六章")

    note_box(slide,
             "比喻：SQLite 就像一個「單機版 Excel 檔案」，整個資料庫只有一個檔案（finsage.db）。"
             "SQLAlchemy 是「翻譯官」——你用 Python 寫操作，它翻成 SQL 語法幫你執行。",
             0.25, 0.9, 9.5, 0.72, icon="💾", color=C_LIGHT)

    code_block(slide,
               "# src/db/models.py — 資料表定義\n"
               "from sqlalchemy import Column, Integer, String, Float, DateTime, Text\n"
               "from src.db.database import Base\n\n"
               "class AnalysisHistory(Base):       # 每次分析都存一筆\n"
               "    __tablename__ = 'analysis_history'\n"
               "    id = Column(Integer, primary_key=True)\n"
               "    ticker = Column(String)         # 股票代號：'2330.TW'\n"
               "    model_mode = Column(String)     # 使用哪個模型：'base' 或 'base_3b'\n"
               "    report = Column(Text)           # LLM 生成的完整報告（可能很長）\n"
               "    created_at = Column(DateTime)   # 幾點幾分分析的\n\n"
               "class WatchlistItem(Base):          # 自選股清單\n"
               "    __tablename__ = 'watchlist'\n"
               "    id = Column(Integer, primary_key=True)\n"
               "    ticker = Column(String, unique=True)  # 一支股票只能加一次\n"
               "    added_at = Column(DateTime)",
               0.25, 1.72, 9.5, 2.78, size=10.5)

    code_block(slide,
               "# src/db/crud.py — 增刪查（CRUD 操作）\n"
               "def save_analysis(ticker, model_mode, report, db_session):\n"
               "    record = AnalysisHistory(ticker=ticker, report=report, ...)\n"
               "    db_session.add(record)    # 加入「待存清單」\n"
               "    db_session.commit()       # 真正寫入資料庫\n\n"
               "def get_history(ticker=None, db_session=None):\n"
               "    query = db_session.query(AnalysisHistory)\n"
               "    if ticker:\n"
               "        query = query.filter(AnalysisHistory.ticker == ticker)\n"
               "    return query.order_by(AnalysisHistory.created_at.desc()).all()",
               0.25, 4.6, 9.5, 2.0, size=10.5)

    bullets(slide, [
        "ORM（Object-Relational Mapping）：不用寫 SQL，用 Python 的 class 定義資料表，db_session.add(record) 就能存入",
        "SessionLocal：database.py 的 SessionLocal() 建立資料庫連線，每次請求用完關閉，避免連線洩漏",
        "init_db()：FastAPI 啟動時呼叫，用 Base.metadata.create_all() 自動建立資料表（如果不存在的話）",
    ], 0.25, 6.7, 9.5, 0.75, size=12, bullet="▶ ", title=None, color=C_LIGHT)


def s21_fastapi(prs):
    """FastAPI"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide)
    header(slide, "第六章：FastAPI — 提供 REST API 讓外部程式也能呼叫",
           "app/ — Streamlit 是給人用的介面，FastAPI 是給程式用的介面", "第六章")

    note_box(slide,
             "比喻：FastAPI 就像餐廳的「外送窗口」。"
             "Streamlit 是客人直接進餐廳用餐（人機介面），"
             "FastAPI 是外送員來拿餐點（程式呼叫 API）。兩者可以同時存在。",
             0.25, 0.9, 9.5, 0.72, icon="🌐", color=C_LIGHT)

    code_block(slide,
               "# app/main.py — FastAPI 主程式\n"
               "from fastapi import FastAPI\n"
               "from app.routers import stocks, portfolio, models, history\n\n"
               "app = FastAPI(title='FinSage API')\n\n"
               "# lifespan：程式啟動/關閉時的初始化\n"
               "from contextlib import asynccontextmanager\n"
               "@asynccontextmanager\n"
               "async def lifespan(app):\n"
               "    init_db()        # 啟動時建立資料表\n"
               "    yield\n"
               "    model_manager.unload()  # 關閉時釋放 GPU 記憶體\n\n"
               "# 掛載路由\n"
               "app.include_router(stocks.router,    prefix='/stocks')\n"
               "app.include_router(portfolio.router, prefix='/portfolio')",
               0.25, 1.72, 9.5, 2.78, size=10.5)

    code_block(slide,
               "# app/routers/stocks.py — API 端點範例\n"
               "from fastapi import APIRouter\n"
               "from app.schemas.models import AnalyzeRequest\n\n"
               "router = APIRouter()\n\n"
               "@router.post('/analyze')              # POST /stocks/analyze\n"
               "async def analyze(req: AnalyzeRequest):  # Pydantic 自動驗證輸入格式\n"
               "    result = analyze_stock(req.ticker, req.model_mode)\n"
               "    return {'report': result.report, 'rating': result.rating}\n\n"
               "# 呼叫範例（用 curl 或 Postman）：\n"
               "# POST http://localhost:8000/stocks/analyze\n"
               "# Body: {'ticker': '2330.TW', 'model_mode': 'base'}",
               0.25, 4.6, 9.5, 2.2, size=10.5)

    bullets(slide, [
        "@router.post('/analyze')：裝飾器（Decorator）語法，告訴 FastAPI 這個函式負責處理 POST /stocks/analyze 請求",
        "Pydantic BaseModel（AnalyzeRequest）：自動驗證輸入，如果 ticker 是空的或格式不對，自動回傳錯誤訊息",
        "OpenAPI 文件：啟動後訪問 http://localhost:8000/docs 可以看到自動生成的 API 說明頁，還可以直接測試",
    ], 0.25, 6.9, 9.5, 0.75, size=12, bullet="▶ ", title=None, color=C_LIGHT)


def s22_design_patterns(prs):
    """常見設計模式解析"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide)
    header(slide, "讀程式碼必知：FinSage 用到的四個設計模式",
           "理解這四個模式，就能理解 80% 的程式碼架構決策", "附錄")

    patterns = [
        ("Singleton（單例）", C_TEAL,
         "問題：模型、向量庫每次建立都很慢，\n不能每次用到就新建一個。\n\n"
         "解法：全域只建立一個實例，所有人共用。\n\n"
         "範例：model_manager.py 最後一行\n"
         "model_manager = ModelManager()\n"
         "所有 import 都取到同一個物件。",
         "embedder.py 的 _model\n"
         "vector_store.py 的 _collection"),
        ("Lazy Loading（懶加載）", C_BLUE,
         "問題：7B 模型載入需要 30+ 秒，\n不應該在程式啟動時就載入。\n\n"
         "解法：第一次需要用到時才載入，\n之後直接返回已載入的實例。\n\n"
         "範例：model_manager.load() 被\n"
         "呼叫時才真的載入，不用時不佔資源。",
         "CrossEncoder（reranker）\n"
         "也是懶加載，首次用到才下載"),
        ("TTL Cache（定時快取）", C_YELLOW,
         "問題：每次分析都去爬新聞太慢，\n也可能被網站封鎖 IP。\n\n"
         "解法：爬一次後存記錄，1 小時內\n再次請求直接跳過，不重複爬取。\n\n"
         "範例：analyzer.py 的 _ingest_cache\n"
         "dict：{ticker: 最後爬取時間戳}\n"
         "time.time() - last_fetch < 3600 → skip",
         "forex.py 的 _CACHE 也是\n"
         "同樣的 TTL 快取模式"),
        ("Graceful Degradation（優雅降級）", C_GREEN,
         "問題：爬蟲失敗、LLM 輸出格式錯誤、\n匯率 API 連不上... 不能直接崩潰。\n\n"
         "解法：try/except 捕捉錯誤，\n失敗時回傳「預設值/空值」繼續執行。\n\n"
         "範例：parse_structured_output()\n"
         "JSON 解析失敗 → 回傳 None\n"
         "analyzer 偵測到 None → 不顯示評級卡",
         "forex.py 連不到 API\n"
         "→ fallback 固定匯率 32.0"),
    ]

    for i, (name, c, desc, example) in enumerate(patterns):
        col = i % 2
        row = i // 2
        x = 0.25 + col * 4.9
        y = 0.9 + row * 3.15
        box(slide, x, y, 4.65, 0.38, c)
        txt(slide, name, x + 0.1, y + 0.05, 4.45, 0.3, size=13, bold=True, color=C_BG)
        box(slide, x, y + 0.38, 4.65, 2.65, C_BG)
        txt(slide, desc, x + 0.1, y + 0.44, 2.95, 2.52, size=11, color=C_LIGHT)
        box(slide, x + 3.1, y + 0.44, 1.45, 2.52, C_NAVY2)
        txt(slide, "範例位置：\n\n" + example, x + 3.15, y + 0.5, 1.38, 2.4,
            size=9.5, color=C_YELLOW)


def s23_reading_guide(prs):
    """如何閱讀程式碼：建議路徑"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide)
    header(slide, "建議閱讀順序：從哪裡開始讀？",
           "初學者最容易迷失的原因是「找不到入口」——這裡給你一張路線圖", "附錄")

    # Reading path
    paths = [
        ("第 1 步（30 分鐘）", C_TEAL,
         "config/settings.py\n→ 認識所有設定值和路徑\n→ 了解整個專案的「神秘數字」",
         "理解基礎參數"),
        ("第 2 步（1 小時）", C_BLUE,
         "src/llm/analyzer.py\n→ analyze_stock() 函式\n→ 看整個分析流程的骨架\n→ 每行都有 import，跟著跳轉",
         "掌握主流程"),
        ("第 3 步（1 小時）", C_GREEN,
         "src/rag/retriever.py\n→ ingest_ticker()\n→ retrieve_compressed()\n→ 理解 RAG 的進出",
         "讀懂 RAG 管線"),
        ("第 4 步（1 小時）", C_YELLOW,
         "src/llm/model_manager.py\n→ load() / generate() / generate_stream()\n→ 理解模型如何被管理",
         "理解 LLM 使用"),
        ("第 5 步（1 小時）", C_PURPLE,
         "src/llm/prompts.py\n→ stock_analysis_prompt()\n→ 理解 Prompt 模板如何建構",
         "讀懂 Prompt"),
        ("第 6 步（按需）", C_ORANGE,
         "frontend/pages/1_Stock_Analysis.py\n→ 從前端追蹤 UI 到後端邏輯\n→ 理解 Streamlit 互動流程",
         "前端追蹤"),
    ]
    for i, (step, c, content, summary) in enumerate(paths):
        col = i % 3
        row = i // 3
        x = 0.25 + col * 3.25
        y = 0.9 + row * 2.95
        box(slide, x, y, 3.0, 0.38, c)
        txt(slide, step, x + 0.08, y + 0.05, 2.84, 0.28, size=11, bold=True, color=C_BG)
        box(slide, x, y + 0.38, 3.0, 2.45, C_BG)
        txt(slide, content, x + 0.1, y + 0.45, 2.82, 1.72, size=11, color=C_LIGHT)
        box(slide, x, y + 2.2, 3.0, 0.62, C_NAVY2)
        txt(slide, "✔ " + summary, x + 0.1, y + 2.28, 2.82, 0.48, size=11, bold=True, color=c)

    note_box(slide,
             "VS Code 快捷鍵備忘：Ctrl+點擊 = 跳到定義 ｜ Alt+F12 = Peek定義 ｜ Shift+F12 = 查所有呼叫點 ｜ Ctrl+P = 快速開啟檔案",
             0.25, 7.08, 9.5, 0.45, icon="⌨️", color=C_LIGHT)


def s24_common_questions(prs):
    """常見問題解答"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide)
    header(slide, "讀程式碼時常見的疑問 — 快速解答",
           "整理初學者最常卡住的地方，附上查找位置", "附錄")

    qas = [
        ("Q: 看到 from config.settings import settings，\n   settings 是從哪裡來的？",
         "A: settings.py 最後一行 settings = Settings()，\n   這是模組級別的物件，import 時已自動建立。\n   等同 Python 的「全域變數」但有型別驗證。",
         C_TEAL),
        ("Q: 為什麼很多函式都有 @dataclass？\n   dataclass 是什麼？",
         "A: dataclass 自動幫你的 class 產生 __init__()。\n   例：@dataclass class StockInfo(ticker, name, ...)\n   之後用 StockInfo(ticker='2330.TW', name='台積電') 建立。",
         C_BLUE),
        ("Q: 函式寫 -> str | Iterator[str]，\n   這個「|」是什麼意思？",
         "A: Python 3.10+ 的型別提示語法，意思是「回傳值\n   可能是 str 或 Iterator[str] 其中一種」。\n   加 stream=True 回 Iterator，否則回 str。",
         C_GREEN),
        ("Q: 常看到 Optional[float] 或 float | None，\n   有什麼差別？",
         "A: 兩者等效，都表示「可能是 float，也可能是 None」。\n   Optional[float] 是舊寫法，float | None 是 Python 3.10+。\n   表示這個值有時候抓不到（例如 PE ratio）。",
         C_YELLOW),
        ("Q: model_manager 是哪個檔案的？\n   為什麼不用 import 就能用？",
         "A: 需要 import！寫法是：\n   from src.llm.model_manager import model_manager\n   它是 model_manager.py 最後一行建立的全域物件。",
         C_PURPLE),
        ("Q: 看到 yield token，這個 yield\n   和 return 有什麼不同？",
         "A: yield 讓函式變成「生成器」，每次呼叫 next()\n   只回傳一個值暫停，下次再從暫停點繼續。\n   generate_stream() 用 yield 讓前端逐字顯示。",
         C_ORANGE),
    ]

    for i, (q, a, c) in enumerate(qas):
        col = i % 2
        row = i // 2
        x = 0.25 + col * 4.9
        y = 0.9 + row * 2.1
        box(slide, x, y, 4.65, 0.38, c)
        txt(slide, q, x + 0.1, y + 0.04, 4.45, 0.3, size=10.5, bold=True, color=C_BG)
        box(slide, x, y + 0.38, 4.65, 1.58, C_BG)
        txt(slide, a, x + 0.1, y + 0.45, 4.45, 1.48, size=11, color=C_LIGHT)

    note_box(slide,
             "遇到看不懂的函式？在 VS Code 裡把游標移到函式名稱上，Ctrl+K Ctrl+I 可以看到函式簽名（參數和回傳型別）",
             0.25, 7.22, 9.5, 0.3, icon="💡", size=11)


def s25_closing(prs):
    """結語"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide, C_BG)
    box(slide, 0, 0, 10, 0.55, C_TEAL)
    box(slide, 0, 6.95, 10, 0.55, C_TEAL)

    txt(slide, "恭喜！你已經掌握 FinSage 的核心運作原理",
        0.5, 0.65, 9, 0.65, size=22, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER)
    divider(slide, 1.42)

    bullets(slide, [
        "資料層（src/data/）：yfinance 抓股價、BeautifulSoup 爬新聞、Frankfurter 取匯率",
        "RAG 管線（src/rag/）：文字 → 切塊 → 向量嵌入 → ChromaDB → BM25+Dense 混合搜尋",
        "LLM 推論（src/llm/）：NF4 量化載入 → ChatML Prompt 模板 → TextIteratorStreamer 串流",
        "分析引擎（src/analysis/, src/portfolio/）：pandas-ta 技術指標 + 向量化回測 + Markowitz 最佳化",
        "前後端（frontend/, app/）：Streamlit 網頁介面 + FastAPI REST API + SQLAlchemy ORM",
    ], 0.3, 1.55, 9.5, 2.35, size=13, bullet="✅ ",
        title="六章重點複習", title_color=C_TEAL, color=C_LIGHT)

    divider(slide, 4.02, color=C_GRAY)
    txt(slide, "下一步：建議閱讀這些論文（papers/ 目錄已下載）",
        0.3, 4.1, 9.5, 0.38, size=14, bold=True, color=C_YELLOW)

    papers = [
        ("RAG 原理", "Lewis et al., 2020\nRAG_Lewis_2020.pdf"),
        ("QLoRA 微調", "Dettmers et al., 2023\nQLoRA_Dettmers_2023.pdf"),
        ("BM25 算法", "Robertson et al., 2009\nBM25_Robertson_2009.pdf"),
        ("RRF 融合", "Cormack et al., 2009\nRRF_Cormack_2009.pdf"),
        ("Qwen2.5 模型", "Alibaba, 2024\nQwen2.5_Technical_Report.pdf"),
    ]
    for i, (topic, paper) in enumerate(papers):
        x = 0.25 + i * 1.92
        box(slide, x, 4.55, 1.82, 1.38, C_PANEL)
        txt(slide, topic, x + 0.08, 4.62, 1.66, 0.3, size=11, bold=True, color=C_TEAL)
        txt(slide, paper, x + 0.08, 4.95, 1.66, 0.9, size=9.5, color=C_LIGHT)

    note_box(slide,
             "最有效的學習方式：跑 streamlit run frontend/Home.py 開啟網頁，實際點每個功能，"
             "再回頭對照對應的程式碼，「看到什麼 → 找到哪行程式碼做的」是最快理解路徑。",
             0.25, 6.02, 9.5, 0.62, icon="🚀", color=C_LIGHT)


# ══════════════════════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════════════════════

def main():
    prs = Presentation()
    prs.slide_width  = Inches(10)
    prs.slide_height = Inches(7.5)

    slides = [
        (s01_title,             "封面"),
        (s02_bigpicture,        "大架構：FinSage 在做什麼"),
        (s03_project_structure, "程式碼地圖"),
        (s04_data_flow,         "完整資料流"),
        (s05_settings,          "config/settings.py"),
        (s06_yfinance,          "yfinance 抓股價"),
        (s07_scraper,           "新聞爬蟲"),
        (s08_what_is_embedding, "向量嵌入是什麼"),
        (s09_chromadb,          "ChromaDB 向量資料庫"),
        (s10_chunking,          "文字切塊"),
        (s11_retriever,         "retriever.py"),
        (s12_what_is_llm,       "LLM 是什麼"),
        (s13_model_manager,     "model_manager.py"),
        (s14_quantization_simple, "4-bit 量化"),
        (s15_prompts,           "prompts.py"),
        (s16_technical_analysis,"技術指標"),
        (s17_backtesting,       "回測引擎"),
        (s18_portfolio,         "投資組合最佳化"),
        (s19_streamlit,         "Streamlit 前端"),
        (s20_database,          "SQLite 資料庫"),
        (s21_fastapi,           "FastAPI"),
        (s22_design_patterns,   "四個設計模式"),
        (s23_reading_guide,     "建議閱讀順序"),
        (s24_common_questions,  "常見疑問解答"),
        (s25_closing,           "結語"),
    ]

    total = len(slides)
    print(f"Generating {total} tutorial slides...")
    for i, (fn, label) in enumerate(slides, 1):
        fn(prs)
        print(f"  [{i:2d}/{total}] {label}")

    out = Path(__file__).parent.parent / "FinSage_Tutorial.pptx"
    prs.save(str(out))
    print(f"\nSaved: {out}")
    print(f"Total slides: {total}")


if __name__ == "__main__":
    main()
