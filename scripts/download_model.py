"""
Download the base LLM model from HuggingFace and save it locally.

Usage:
    python scripts/download_model.py
    python scripts/download_model.py --model Qwen/Qwen2.5-7B-Instruct --output ./models/base
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from transformers import AutoModelForCausalLM, AutoTokenizer
from config.settings import settings
from src.utils.logger import logger


def download_model(model_name: str, output_dir: str) -> None:
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    logger.info(f"Downloading tokenizer: {model_name}")
    tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=True)
    tokenizer.save_pretrained(str(output_path))
    logger.info(f"Tokenizer saved to {output_path}")

    logger.info(f"Downloading model: {model_name}  (this may take a while...)")
    model = AutoModelForCausalLM.from_pretrained(model_name, trust_remote_code=True)
    model.save_pretrained(str(output_path))
    logger.info(f"Model saved to {output_path}")
    logger.info("Download complete! You can now use the local path in .env: BASE_MODEL_PATH=" + str(output_path))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Download HuggingFace model for FinSage")
    parser.add_argument("--model", default=settings.BASE_MODEL_NAME, help="HuggingFace model ID")
    parser.add_argument("--output", default=settings.BASE_MODEL_PATH, help="Local output directory")
    args = parser.parse_args()
    download_model(args.model, args.output)
