"""Shared rendering utilities for FinSage Streamlit pages."""
import re
import streamlit as st

MODEL_LABELS: dict[str, str] = {
    "base": "Qwen2.5-7B-Instruct",
    "base_3b": "Qwen2.5-3B-Instruct",
}


def format_model_label(mode: str) -> str:
    return MODEL_LABELS.get(mode, mode)


def _normalize_latex(text: str) -> str:
    """Convert all common LaTeX delimiter styles to $$...$$ or $...$."""
    # \[...\]  → $$...$$  (standard display math)
    t = re.sub(r'\\\[(.+?)\\\]', r'$$\1$$', text, flags=re.DOTALL)
    # \(...\)  → $...$    (standard inline math)
    t = re.sub(r'\\\((.+?)\\\)', r'$\1$', t, flags=re.DOTALL)
    # [ \latexcmd... ]  → $$...$$
    # Handles the common model output where \[ \] appears without backslashes.
    # Only matches when content starts with a LaTeX command (\letter).
    # Negative lookbehind/lookahead protect Markdown links and [[...]] syntax.
    t = re.sub(
        r'(?<!\[)\[\s*(\\[a-zA-Z][^\[\]]*)\s*\](?!\()',
        r'$$\1$$',
        t,
        flags=re.DOTALL,
    )
    # Escape bare currency dollar signs ($ before digits/commas → \$)
    t = re.sub(r'\$(?=\s*[\d,])', r'\\$', t)
    return t


def render_llm_output(text: str, placeholder=None) -> None:
    """Render LLM output with correct LaTeX support.

    Strategy:
    - Normalise all LaTeX delimiter variants to $$...$$.
    - Split on $$...$$ boundaries.
    - Render each display-math block with st.latex() (guaranteed correct).
    - Render surrounding text with st.markdown() (handles inline $...$ too).

    When a placeholder is supplied it is cleared before the split render so
    the streaming cursor disappears cleanly.
    """
    processed = _normalize_latex(text)

    # Split on display-math blocks  $$...$$
    parts = re.split(r'(\$\$.+?\$\$)', processed, flags=re.DOTALL)
    has_display_math = any(p.startswith('$$') and p.endswith('$$') for p in parts)

    if not has_display_math:
        # No display math — simple markdown (Streamlit handles inline $...$ here)
        if placeholder:
            placeholder.markdown(processed)
        else:
            st.markdown(processed)
        return

    # Has display math: clear the streaming placeholder, then render split blocks
    if placeholder:
        placeholder.empty()

    for part in parts:
        if part.startswith('$$') and part.endswith('$$'):
            latex = part[2:-2].strip()
            if latex:
                st.latex(latex)
        elif part.strip():
            st.markdown(part)


def llm_stats(char_count: int, elapsed: float) -> None:
    """Display caption with output character count and generation time."""
    st.caption(f"輸出 {char_count} 字 ｜ 生成時間 {elapsed:.1f} 秒")
