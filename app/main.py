from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import history, models, portfolio, stocks
from config.settings import settings
from src.utils.logger import logger


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("FinSage API starting up...")
    settings.ensure_dirs()
    from src.db.database import init_db
    init_db()
    yield
    logger.info("FinSage API shutting down...")


app = FastAPI(
    title="FinSage API",
    description="GenAI-powered stock analysis platform with RAG, LLM inference, and portfolio optimization",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(stocks.router)
app.include_router(portfolio.router)
app.include_router(models.router)
app.include_router(history.router)


@app.get("/", tags=["Health"])
async def root():
    return {
        "name": "FinSage API",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
async def health():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host=settings.APP_HOST, port=settings.APP_PORT, reload=True)
