import logging
from typing import List
from fastapi import APIRouter, HTTPException, Depends, Query
from app.schemas.image import (
    ImageGenerationRequest,
    ImageGenerationResponse,
    ImageUsageResponse,
    ImageGenerationHistoryItem,
    ImageGenerationHistoryResponse,
    ErrorResponse
)
from app.services.image_generation import image_generation_service
from app.db.database import get_db
from app.auth.jwt_auth import get_current_user_id
from databases import Database
from app.model_registry import model_registry

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/images", tags=["image-generation"])


@router.post("/generate", response_model=ImageGenerationResponse)
async def generate_image(
    request: ImageGenerationRequest,
    db: Database = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """
    Generate an image using ARK API.
    
    Users are limited to 3 free images per day.
    """
    try:
        # Validate response format
        if request.response_format not in ["url", "b64_json"]:
            raise HTTPException(
                status_code=400,
                detail="response_format must be either 'url' or 'b64_json'"
            )
        
        # Validate size format
        try:
            width, height = map(int, request.size.split("x"))
            if not (512 <= width <= 2048 and 512 <= height <= 2048):
                raise ValueError("Size must be between 512x512 and 2048x2048")
        except (ValueError, AttributeError):
            raise HTTPException(
                status_code=400,
                detail="Size must be in format 'widthxheight' (e.g., '1024x1024')"
            )
        
        result = await image_generation_service.generate_image(
            db=db,
            user_id=user_id,
            prompt=request.prompt,
            size=request.size,
            guidance_scale=request.guidance_scale,
            seed=request.seed,
            watermark=request.watermark,
            response_format=request.response_format
        )
        
        return ImageGenerationResponse(**result)
        
    except ValueError as e:
        if "Daily limit" in str(e):
            raise HTTPException(
                status_code=429,
                detail=str(e)
            )
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error generating image for user {user_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate image")


@router.get("/usage", response_model=ImageUsageResponse)
async def get_usage(
    db: Database = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """
    Get current user's image generation usage for today.
    """
    try:
        usage = await image_generation_service.get_user_usage(db, user_id)
        return ImageUsageResponse(**usage)
    except Exception as e:
        logger.error(f"Error getting usage for user {user_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to get usage information")


@router.get("/history", response_model=ImageGenerationHistoryResponse)
async def get_generation_history(
    limit: int = Query(default=20, ge=1, le=100, description="Number of images to return"),
    offset: int = Query(default=0, ge=0, description="Number of images to skip"),
    db: Database = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """
    Get user's image generation history.
    """
    try:
        history = await image_generation_service.get_generation_history(
            db, user_id, limit, offset
        )
        
        # Convert to response format
        images = [ImageGenerationHistoryItem(**item) for item in history]
        
        return ImageGenerationHistoryResponse(
            images=images,
            total=len(images),
            limit=limit,
            offset=offset
        )
    except Exception as e:
        logger.error(f"Error getting history for user {user_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to get generation history")


@router.get("/models")
async def get_available_models():
    """
    Get list of all available image generation models.
    Returns information about Seedream 4.0, 3.0, and 3.0 Lite models.
    """
    try:
        models = model_registry.get_all_models()
        
        # Format the response to be user-friendly (remove sensitive API key info)
        formatted_models = {}
        for model_id, config in models.items():
            formatted_models[model_id] = {
                "model_name": config["model_name"],
                "provider": config["provider"], 
                "cost_multiplier": config["cost_multiplier"],
                "supported_resolutions": config["supported_resolutions"],
                "features": config["features"]
            }
        
        return {
            "models": formatted_models,
            "default_model": model_registry.get_default_model(),
            "total_models": len(formatted_models)
        }
        
    except Exception as e:
        logger.error(f"Error getting available models: {e}")
        raise HTTPException(status_code=500, detail="Failed to get available models")


@router.get("/available-sizes")
async def get_available_sizes():
    """
    Get list of available image sizes supported by the model.
    """
    return {
        "sizes": [
            "1024x1024",  # 1:1
            "864x1152",   # 3:4
            "1152x864",   # 4:3
            "1280x720",   # 16:9
            "720x1280",   # 9:16
            "832x1248",   # 2:3
            "1248x832",   # 3:2
            "1512x648",   # 21:9
        ],
        "description": "Supported image sizes (width x height in pixels)",
        "constraints": {
            "min_size": "512x512",
            "max_size": "2048x2048",
            "guidance_scale_range": [1.0, 10.0],
            "seed_range": [-1, 2147483647]
        }
    }
