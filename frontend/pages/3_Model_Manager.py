import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import streamlit as st
from pathlib import Path as _Path

st.set_page_config(page_title="模型管理 | FinSage", page_icon="🤖", layout="wide")
st.title("🤖 模型管理中心")

from src.llm.model_manager import trim_to_complete_sentence
from frontend.model_cache import get_model_manager
from frontend.render_utils import render_llm_output
model_manager = get_model_manager()

# ── Model status ──────────────────────────────────────────────────────────────
st.subheader("模型狀態")
info = model_manager.get_model_info()

col1, col2, col3 = st.columns(3)
col1.metric("載入狀態", "已載入" if info["loaded"] else "未載入")
col2.metric("當前模式", info.get("mode", "—"))
col3.metric("參數量", f"{info.get('parameters_B', 0):.1f}B" if info.get("parameters_B") else "—")

if info["loaded"]:
    st.info(
        f"**模型**: {info.get('model_name', '—')}  |  "
        f"**量化**: {info.get('quantization', '—')}  |  "
        f"**裝置**: {info.get('device', '—')}"
    )

st.markdown("---")

# ── Model switching ───────────────────────────────────────────────────────────
st.subheader("切換模型")

col_base, col_3b, col_unload = st.columns(3)

with col_base:
    st.markdown("**7B 模型**")
    st.caption("Qwen2.5-7B-Instruct（高品質）")
    if st.button("載入 7B 模型", type="primary", use_container_width=True):
        with st.spinner("載入 7B 模型中（約 30 秒）..."):
            try:
                model_manager.load("base")
                st.success("7B 模型已載入！")
                st.rerun()
            except Exception as e:
                st.error(f"載入失敗：{e}")

with col_3b:
    _3b_path = _Path("./models/base_3b")
    _3b_ready = _3b_path.exists() and any(_3b_path.iterdir())
    st.markdown("**3B 模型**")
    st.caption("Qwen2.5-3B-Instruct（輕量快速）")
    if not _3b_ready:
        st.warning("尚未下載，請執行 scripts/download_model.py")
    if st.button("載入 3B 模型", disabled=not _3b_ready, use_container_width=True):
        with st.spinner("載入 3B 模型中（約 10 秒）..."):
            try:
                model_manager.load("base_3b")
                st.success("3B 模型已載入！")
                st.rerun()
            except Exception as e:
                st.error(f"載入失敗：{e}")

with col_unload:
    st.markdown("**釋放記憶體**")
    st.caption("卸載模型並釋放 GPU VRAM")
    if st.button("卸載模型", use_container_width=True):
        model_manager.unload()
        st.success("模型已卸載，GPU 記憶體已釋放")
        st.rerun()

st.markdown("---")

# ── Model comparison ──────────────────────────────────────────────────────────
st.subheader("多模型比較")
st.caption("輸入同一個問題，同時取得各模型的回答進行比較")

compare_question = st.text_area(
    "輸入分析問題",
    value="請分析台積電（2330.TW）目前的投資價值，並給出評級。",
    height=80,
)

_label_map = {"base": "Qwen2.5-7B-Instruct", "base_3b": "Qwen2.5-3B-Instruct"}
cmp_col1, cmp_col2 = st.columns(2)
cmp_base = cmp_col1.checkbox("Qwen2.5-7B-Instruct", value=True)
cmp_3b = cmp_col2.checkbox("Qwen2.5-3B-Instruct", value=_3b_ready)

if st.button("開始比較", type="primary"):
    selected_modes = []
    if cmp_base:
        selected_modes.append("base")
    if cmp_3b:
        selected_modes.append("base_3b")

    if not selected_modes:
        st.warning("請至少勾選一個模型。")
    else:
        from src.llm.prompts import model_comparison_prompt
        _prompt = model_comparison_prompt(compare_question)
        cols = st.columns(len(selected_modes))

        for col, mode in zip(cols, selected_modes):
            with col:
                st.markdown(f"#### {_label_map[mode]}")
                _cmp_status = None
                _cmp_placeholder = None
                _time_placeholder = None
                try:
                    with st.status(f"🔄 {_label_map[mode]} 準備中...", expanded=True) as _cmp_status:
                        st.write(f"⏳ 載入 {_label_map[mode]} 模型...")
                        model_manager.load(mode)
                        _cmp_status.update(label="✅ 前置完成，LLM 生成中...", state="running")

                    _cmp_placeholder = st.empty()
                    _time_placeholder = st.empty()
                    _stream = model_manager.generate_stream(_prompt)
                    _cmp_text = ""
                    _t0 = time.time()   # start timing when first token is pulled
                    for _tok in _stream:
                        _cmp_text += _tok
                        _cmp_placeholder.markdown(_cmp_text + "▌")
                    _elapsed = time.time() - _t0
                    _cmp_text = trim_to_complete_sentence(_cmp_text)
                    render_llm_output(_cmp_text, _cmp_placeholder)
                    _time_placeholder.caption(f"輸出 {len(_cmp_text)} 字 ｜ 生成時間 {_elapsed:.1f} 秒")
                    _cmp_status.update(label="✅ 完成", state="complete")
                except FileNotFoundError as e:
                    if _cmp_status:
                        _cmp_status.update(label="❌ 模型未就緒", state="error")
                    st.warning(f"[模型未就緒] {e}")
                except Exception as e:
                    if _cmp_status:
                        _cmp_status.update(label="❌ 生成失敗", state="error")
                    if _cmp_placeholder:
                        _cmp_placeholder.warning(f"[錯誤] {e}")
                    else:
                        st.warning(f"[錯誤] {e}")
