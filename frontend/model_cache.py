"""
Streamlit-level cache for the ModelManager singleton.

Using @st.cache_resource ensures the loaded model persists across:
  - Page navigation in multi-page apps
  - Streamlit reruns triggered by widget interactions
  - Module reloads caused by the development file watcher

This is intentionally separate from the module-level singleton in
src/llm/model_manager.py, which remains available for non-Streamlit
code (FastAPI, scripts, tests).
"""
import streamlit as st


@st.cache_resource
def get_model_manager():
    from src.llm.model_manager import ModelManager
    return ModelManager()
