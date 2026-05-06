"""
LLM Model Manager.
Supports two modes:
  - "base":    Qwen2.5-7B-Instruct with 4-bit quantization
  - "base_3b": Qwen2.5-3B-Instruct with 4-bit quantization

RTX 4060 (8GB VRAM) + 32GB RAM:
  4-bit quantized 7B model ≈ 5GB VRAM — fits comfortably.
"""
from __future__ import annotations

import gc
from pathlib import Path
from typing import Iterator

import torch
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    BitsAndBytesConfig,
    TextIteratorStreamer,
)

from config.settings import settings
from src.utils.logger import logger

# OpenCC: convert simplified Chinese → traditional Chinese (Taiwan)
try:
    import opencc as _opencc
    _s2t = _opencc.OpenCC("s2twp")
    logger.info("OpenCC loaded — simplified→traditional conversion enabled.")
except Exception:
    _s2t = None


def _to_traditional(text: str) -> str:
    if _s2t is None:
        return text
    return _s2t.convert(text)


def trim_to_complete_sentence(text: str) -> str:
    """Trim generated text to the last semantically complete sentence.

    When max_new_tokens cuts generation mid-sentence, this trims back to
    the last 。！？ so the output always ends at a natural boundary.
    Only trims if the cut point is past 40% of the text to avoid
    over-aggressively shortening short responses.
    """
    stripped = text.rstrip()
    if not stripped:
        return text
    if stripped[-1] in '。！？':
        return stripped
    last_end = -1
    for punct in '。！？':
        pos = stripped.rfind(punct)
        if pos > last_end:
            last_end = pos
    if last_end >= len(stripped) * 0.4:
        return stripped[:last_end + 1]
    return stripped

_QUANTIZATION_CONFIG = BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_compute_dtype=torch.bfloat16,
    bnb_4bit_quant_type="nf4",
    bnb_4bit_use_double_quant=True,
    # Allow non-quantized layers (embed/lm_head) to offload to CPU in float32
    # when VRAM is tight. The heavy transformer layers remain on GPU in 4-bit.
    llm_int8_enable_fp32_cpu_offload=True,
)

# Reserve ~500 MB headroom for WDDM / other CUDA ops; CPU handles overflow layers
_MAX_MEMORY = {0: "7GiB", "cpu": "20GiB"}


class ModelManager:
    def __init__(self) -> None:
        self._tokenizer: AutoTokenizer | None = None
        self._model: AutoModelForCausalLM | None = None
        self._active_mode: str = ""

    @property
    def active_mode(self) -> str:
        return self._active_mode or settings.ACTIVE_MODEL

    @property
    def is_loaded(self) -> bool:
        return self._model is not None

    def _load_base_model(self) -> None:
        model_path = settings.BASE_MODEL_PATH
        model_name = settings.BASE_MODEL_NAME

        source = model_path if Path(model_path).exists() and any(Path(model_path).iterdir()) else model_name
        logger.info(f"Loading base model from: {source}")

        self._tokenizer = AutoTokenizer.from_pretrained(source, trust_remote_code=True)
        self._model = AutoModelForCausalLM.from_pretrained(
            source,
            quantization_config=_QUANTIZATION_CONFIG,
            device_map="auto",
            max_memory=_MAX_MEMORY,
            low_cpu_mem_usage=True,
            trust_remote_code=True,
            attn_implementation="sdpa",
        )
        self._model.eval()
        logger.info("Base model loaded.")

    def _load_base_3b_model(self) -> None:
        model_path = settings.BASE_MODEL_3B_PATH
        model_name = settings.BASE_MODEL_3B_NAME
        source = model_path if Path(model_path).exists() and any(Path(model_path).iterdir()) else model_name
        logger.info(f"Loading 3B model from: {source}")
        self._tokenizer = AutoTokenizer.from_pretrained(source, trust_remote_code=True)
        self._model = AutoModelForCausalLM.from_pretrained(
            source,
            quantization_config=_QUANTIZATION_CONFIG,
            device_map="auto",
            max_memory=_MAX_MEMORY,
            low_cpu_mem_usage=True,
            trust_remote_code=True,
            attn_implementation="sdpa",
        )
        self._model.eval()
        logger.info("3B model loaded.")

    def load(self, mode: str = None) -> None:
        mode = mode or settings.ACTIVE_MODEL
        if mode == self._active_mode and self.is_loaded:
            return

        self.unload()
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

        if mode == "base":
            self._load_base_model()
        elif mode == "base_3b":
            self._load_base_3b_model()
        else:
            raise ValueError(f"Unknown mode: {mode}. Choose 'base' or 'base_3b'.")

        self._active_mode = mode

    def switch(self, mode: str) -> None:
        if mode == self._active_mode and self.is_loaded:
            logger.info(f"Model already in '{mode}' mode.")
            return
        logger.info(f"Switching model from '{self._active_mode}' to '{mode}'")
        self.load(mode)

    def unload(self) -> None:
        if self._model is not None:
            del self._model
            self._model = None
        if self._tokenizer is not None:
            del self._tokenizer
            self._tokenizer = None
        self._active_mode = ""
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        logger.info("Model unloaded and GPU memory cleared.")

    def generate(
        self,
        prompt: str,
        max_new_tokens: int = 1024,
        temperature: float = 0.7,
        top_p: float = 0.9,
        do_sample: bool = False,
    ) -> str:
        if not self.is_loaded:
            self.load()

        inputs = self._tokenizer(prompt, return_tensors="pt").to(self._model.device)
        gen_kwargs = dict(
            **inputs,
            max_new_tokens=max_new_tokens,
            do_sample=do_sample,
            pad_token_id=self._tokenizer.eos_token_id,
        )
        if do_sample:
            gen_kwargs["temperature"] = temperature
            gen_kwargs["top_p"] = top_p
        with torch.no_grad():
            output_ids = self._model.generate(**gen_kwargs)
        new_ids = output_ids[0][inputs["input_ids"].shape[1]:]
        result = self._tokenizer.decode(new_ids, skip_special_tokens=True)
        return trim_to_complete_sentence(_to_traditional(result))

    def generate_stream(
        self,
        prompt: str,
        max_new_tokens: int = 1024,
    ) -> Iterator[str]:
        """Yields tokens one by one for streaming display."""
        from threading import Thread

        if not self.is_loaded:
            self.load()

        inputs = self._tokenizer(prompt, return_tensors="pt").to(self._model.device)
        streamer = TextIteratorStreamer(
            self._tokenizer, skip_prompt=True, skip_special_tokens=True
        )
        generation_kwargs = dict(
            **inputs,
            max_new_tokens=max_new_tokens,
            do_sample=False,
            streamer=streamer,
            pad_token_id=self._tokenizer.eos_token_id,
        )
        thread = Thread(target=self._model.generate, kwargs=generation_kwargs)
        thread.start()
        for token in streamer:
            yield _to_traditional(token)
        thread.join()

    def get_model_info(self) -> dict:
        if not self.is_loaded:
            return {"loaded": False, "mode": None}
        param_count = sum(p.numel() for p in self._model.parameters()) / 1e9
        model_name = {
            "base": settings.BASE_MODEL_NAME,
            "base_3b": settings.BASE_MODEL_3B_NAME,
        }.get(self._active_mode, settings.BASE_MODEL_NAME)
        return {
            "loaded": True,
            "mode": self._active_mode,
            "model_name": model_name,
            "parameters_B": round(param_count, 2),
            "device": str(next(self._model.parameters()).device),
            "quantization": "4-bit NF4",
        }


# Singleton instance
model_manager = ModelManager()
