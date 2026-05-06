from fastapi import APIRouter, HTTPException

from app.schemas.models import (
    ModelCompareRequest,
    ModelCompareResponse,
    ModelInfoResponse,
    ModelSwitchRequest,
)
from src.llm.analyzer import compare_models
from src.llm.model_manager import model_manager
from src.utils.logger import logger

router = APIRouter(prefix="/models", tags=["Models"])


@router.get("/info", response_model=ModelInfoResponse)
async def get_model_info():
    return ModelInfoResponse(**model_manager.get_model_info())


@router.post("/switch", response_model=ModelInfoResponse)
async def switch_model(request: ModelSwitchRequest):
    if request.mode not in ("base", "base_3b"):
        raise HTTPException(status_code=400, detail="mode must be 'base' or 'base_3b'")
    try:
        model_manager.switch(request.mode)
        return ModelInfoResponse(**model_manager.get_model_info())
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Model switch failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/load")
async def load_model(mode: str = "base"):
    try:
        model_manager.load(mode)
        return {"status": "ok", "mode": mode}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/unload")
async def unload_model():
    model_manager.unload()
    return {"status": "unloaded"}


@router.post("/compare", response_model=ModelCompareResponse)
async def compare_model_responses(request: ModelCompareRequest):
    results = compare_models(request.question)
    return ModelCompareResponse(
        question=request.question,
        base_response=results.get("base", ""),
        base_3b_response=results.get("base_3b", ""),
    )
