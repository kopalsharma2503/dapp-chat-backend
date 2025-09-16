from fastapi import APIRouter, Depends
from typing import List, Dict, Any
from app.core.auth import get_current_user
import os

router = APIRouter()

@router.get("/models/image", response_model=List[Dict[str, Any]])
async def get_available_image_models(current_user: str = Depends(get_current_user)):
    """Get all available image generation models"""
    
    models = [
        {
            "id": "seedream-4-0-t2i",
            "name": "SeDream 4.0",
            "version": "4.0",
            "type": "text-to-image",
            "provider": "bytedance_ark",
            "description": "Latest high-quality image generation with enhanced features",
            "model_name": "seedream-4-0-t2i-250701",
            "api_url": "https://ark.ap-southeast.bytepluses.com/api/v3/images/generations",
            "estimated_cost_per_image": 0.08,
            "supported_resolutions": ["512x512", "1024x1024", "1536x1024", "2048x2048"],
            "features": ["high_quality", "style_control", "advanced_prompting"],
            "is_available": True,
            "is_default": True
        },
        {
            "id": "seedream-3-0-t2i",
            "name": "SeDream 3.0",
            "version": "3.0",
            "type": "text-to-image", 
            "provider": "bytedance_ark",
            "description": "Reliable image generation with good quality",
            "model_name": "seedream-3-0-t2i-250415",
            "api_url": "https://ark.ap-southeast.bytepluses.com/api/v3/images/generations",
            "estimated_cost_per_image": 0.04,
            "supported_resolutions": ["512x512", "1024x1024"],
            "features": ["standard_quality", "cost_effective"],
            "is_available": True,
            "is_default": False
        },
        {
            "id": "seedream-3-0-lite",
            "name": "SeDream 3.0 Lite",
            "version": "3.0-lite",
            "type": "text-to-image",
            "provider": "bytedance_ark", 
            "description": "Fast and cost-effective image generation",
            "model_name": "seedream-3-0-lite-t2i-250415",
            "api_url": "https://ark.ap-southeast.bytepluses.com/api/v3/images/generations",
            "estimated_cost_per_image": 0.02,
            "supported_resolutions": ["512x512", "768x768"],
            "features": ["fast_generation", "low_cost"],
            "is_available": True,
            "is_default": False
        }
    ]
    
    return models