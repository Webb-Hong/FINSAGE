# ── Base image with CUDA 12.1 + cuDNN 8 (matches PyTorch 2.x builds) ─────────
FROM pytorch/pytorch:2.2.2-cuda12.1-cudnn8-runtime

WORKDIR /app

# System utilities needed by some Python packages
RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    curl \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies first (layer cache)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy project source
COPY . .

# Pre-create directories that the app expects at runtime
RUN mkdir -p models/base models/base_3b models/finetuned \
             data/raw data/processed data/vectordb logs

# Streamlit default port
EXPOSE 8501
# FastAPI default port
EXPOSE 8000

CMD ["streamlit", "run", "frontend/Home.py", \
     "--server.port=8501", \
     "--server.address=0.0.0.0", \
     "--server.headless=true"]
