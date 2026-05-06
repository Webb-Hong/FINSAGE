"""
Prompt templates for FinSage financial analysis tasks.
Uses Qwen2.5-Instruct chat format: <|im_start|>role\ncontent<|im_end|>
"""
from __future__ import annotations

SYSTEM_FINANCIAL_ANALYST = """你是 FinSage，一位專業的金融分析師 AI。
你具備深度的股票分析、投資組合管理及量化金融知識。
語言規範：必須全程使用繁體中文（台灣用語）回答，嚴禁出現任何簡體字。
分析時保持客觀、數據導向，並明確標注不確定性。
重要聲明：以下分析僅供參考，不構成投資建議。"""


def build_chat_prompt(system: str, user: str) -> str:
    return (
        f"<|im_start|>system\n{system}<|im_end|>\n"
        f"<|im_start|>user\n{user}<|im_end|>\n"
        f"<|im_start|>assistant\n"
    )


def stock_analysis_prompt(
    ticker: str,
    stock_name: str,
    context: str,
    technical_summary: str,
    base_currency: str = "TWD",
) -> str:
    """7-section single-stock analysis prompt (plain text output, no JSON card)."""
    user = f"""請針對以下股票進行全面分析：

## 股票資訊
- 代號：{ticker}
- 名稱：{stock_name}
- 計價貨幣（已換算）：{base_currency}

## 技術分析摘要
{technical_summary}

## 相關新聞與資料（RAG 檢索）
{context}

## 分析要求
請依下列結構輸出分析報告：
1. **基本面評估** — 財務健康度、獲利能力
2. **技術面分析** — 趨勢、支撐/壓力、動能指標
3. **消息面解讀** — 近期重大新聞影響
4. **風險因素** — 主要下行風險
5. **短線展望（1–4週）** — 可能走勢
6. **中線展望（3–6個月）** — 趨勢預測
7. **投資評級** — 強力買入 / 買入 / 中立 / 賣出 / 強力賣出（附理由）"""
    return build_chat_prompt(SYSTEM_FINANCIAL_ANALYST, user)


def portfolio_analysis_prompt(
    tickers: list[str],
    weights: dict[str, float],
    metrics: dict,
    context: str,
    base_currency: str = "TWD",
) -> str:
    """5-section portfolio allocation analysis prompt."""
    weight_str = "\n".join(
        f"  - {t}: {w * 100:.1f}%" for t, w in weights.items()
    )
    user = f"""請分析以下投資組合的合理性與風險：

## 投資組合配置（計價：{base_currency}）
{weight_str}

## 量化指標
- 預期年化報酬：{metrics.get('expected_return', 0) * 100:.2f}%
- 年化波動率：{metrics.get('volatility', 0) * 100:.2f}%
- 夏普比率：{metrics.get('sharpe_ratio', 0):.3f}
- 最大回撤：{metrics.get('max_drawdown', 0) * 100:.2f}%
- 各股票對相關係數：{metrics.get('correlation_note', 'N/A')}

## 相關背景資料
{context}

## 分析要求
1. **配置合理性** — 各股票權重是否合理
2. **分散化評估** — 相關性與集中風險
3. **風險收益評估** — 夏普比率評價
4. **建議調整方向** — 如何優化組合
5. **市場環境考量** — 當前總經環境對組合的影響"""
    return build_chat_prompt(SYSTEM_FINANCIAL_ANALYST, user)


def trading_strategy_prompt(
    ticker: str,
    strategy_name: str,
    backtest_results: dict,
    context: str,
) -> str:
    """5-section trading strategy evaluation prompt using backtest metrics."""
    user = f"""請評估以下交易策略的有效性：

## 策略資訊
- 股票：{ticker}
- 策略名稱：{strategy_name}

## 回測結果
- 總報酬率：{backtest_results.get('total_return', 0) * 100:.2f}%
- 年化報酬率：{backtest_results.get('annualized_return', 0) * 100:.2f}%
- 夏普比率：{backtest_results.get('sharpe', 0):.3f}
- 最大回撤：{backtest_results.get('max_drawdown', 0) * 100:.2f}%
- 勝率：{backtest_results.get('win_rate', 0) * 100:.1f}%
- 交易次數：{backtest_results.get('num_trades', 0)}

## 背景資料
{context}

## 分析要求
1. **策略有效性評估**
2. **參數最佳化建議**
3. **適用市場條件**
4. **潛在風險與局限**
5. **改進建議**"""
    return build_chat_prompt(SYSTEM_FINANCIAL_ANALYST, user)


def build_conversation_prompt(
    history: list[dict],
    rag_context: str = "",
    system: str = None,
) -> str:
    """Build a multi-turn conversation prompt in Qwen2.5 ChatML format.

    history: list of {"role": "user"|"assistant", "content": str}
    rag_context: optional RAG context injected into the system prompt
    """
    sys_text = system or SYSTEM_FINANCIAL_ANALYST
    if rag_context:
        sys_text += f"\n\n## 相關市場資訊（RAG 檢索）\n{rag_context}"

    prompt = f"<|im_start|>system\n{sys_text}<|im_end|>\n"
    for msg in history:
        prompt += f"<|im_start|>{msg['role']}\n{msg['content']}<|im_end|>\n"
    prompt += "<|im_start|>assistant\n"
    return prompt


def stock_analysis_structured_prompt(
    ticker: str,
    stock_name: str,
    context: str,
    technical_summary: str,
    base_currency: str = "TWD",
) -> str:
    """Stock analysis prompt that asks the model to append a structured JSON rating card."""
    user = f"""請針對以下股票進行全面分析：

## 股票資訊
- 代號：{ticker}
- 名稱：{stock_name}
- 計價貨幣（已換算）：{base_currency}

## 技術分析摘要
{technical_summary}

## 相關新聞與資料（RAG 檢索）
{context}

## 分析要求
請依下列結構輸出分析報告：
1. **基本面評估** — 財務健康度、獲利能力
2. **技術面分析** — 趨勢、支撐/壓力、動能指標
3. **消息面解讀** — 近期重大新聞影響
4. **風險因素** — 主要下行風險
5. **短線展望（1–4週）** — 可能走勢
6. **中線展望（3–6個月）** — 趨勢預測
7. **投資評級** — 強力買入 / 買入 / 中立 / 賣出 / 強力賣出（附理由）

## 評級摘要
完成分析後，在**最末尾**輸出以下格式的 JSON（欄位依分析結果填寫，無法估算的數值填 null）：
```json
{{
  "rating": "買入",
  "confidence": 0.75,
  "target_price": null,
  "stop_loss": null,
  "risk_level": "中",
  "key_catalysts": ["催化劑1", "催化劑2"],
  "key_risks": ["風險1", "風險2"],
  "time_horizon": "中線",
  "target_currency": "{base_currency}"
}}
```"""
    return build_chat_prompt(SYSTEM_FINANCIAL_ANALYST, user)


def stock_compare_prompt(
    tickers: list[str],
    stock_names: dict[str, str],
    metrics: dict[str, dict],
    technical_summaries: dict[str, str],
    context: str,
    base_currency: str = "TWD",
) -> str:
    """Prompt for multi-stock comparative analysis."""
    stocks_block = ""
    for t in tickers:
        name = stock_names.get(t, t)
        m = metrics.get(t, {})
        price_str = f"{m.get('price', 0):,.2f}" if m.get("price") else "N/A"
        cap_str = f"{m.get('market_cap', 0)/1e8:,.1f} 億" if m.get("market_cap") else "N/A"
        pe_str = f"{m.get('pe_ratio', 0):.1f}" if m.get("pe_ratio") else "N/A"
        div_str = f"{m.get('dividend_yield', 0)*100:.2f}%" if m.get("dividend_yield") else "N/A"
        tech = technical_summaries.get(t, "N/A")
        stocks_block += f"""
### {name} ({t})
- 現價：{price_str} {base_currency}  ｜  本益比：{pe_str}  ｜  市值：{cap_str}
- 殖利率：{div_str}
- 技術指標摘要：{tech}
"""

    user = f"""請比較以下 {len(tickers)} 支股票，協助投資人做出決策：

## 股票資料（計價：{base_currency}）
{stocks_block}

## 相關市場資訊（RAG 檢索）
{context}

## 比較分析要求
1. **相對估值比較** — 各股票目前估值水準，哪支最具吸引力
2. **成長潛力排名** — 短中期成長空間排序並說明依據
3. **風險特性比較** — 各股票主要風險差異（流動性、產業、財務等）
4. **資金分配建議** — 若要在這些股票中分配資金，建議比例與邏輯
5. **綜合排名** — 從最推薦到最不推薦，逐一說明理由"""
    return build_chat_prompt(SYSTEM_FINANCIAL_ANALYST, user)


def model_comparison_prompt(question: str) -> str:
    """Generic financial Q&A prompt used for side-by-side model comparison."""
    user = f"""請針對以下問題，提供詳細的金融分析回答：

{question}

請確保回答：
- 使用具體數字和指標
- 引用相關金融理論
- 說明不確定性和風險
- 提供可操作的見解"""
    return build_chat_prompt(SYSTEM_FINANCIAL_ANALYST, user)
