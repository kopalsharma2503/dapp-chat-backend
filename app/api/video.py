import logging
from typing import List
from fastapi import APIRouter, HTTPException, Depends, Query, Path
from app.schemas.video import (
    VideoGenerationRequest,
    VideoGenerationResponse,
    VideoTaskStatusResponse,
    VideoUsageResponse,
    VideoGenerationHistoryItem,
    VideoGenerationHistoryResponse,
    ErrorResponse
)
from app.services.video_generation import video_generation_service
from app.db.database import get_db
from app.auth.jwt_auth import get_current_user_id
from databases import Database

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/videos", tags=["video-generation"])


@router.post("/generate", response_model=VideoGenerationResponse)
async def generate_video(
    request: VideoGenerationRequest,
    db: Database = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """
    Generate a video using ARK API.
    
    Users are limited to 2 free videos per day.
    """
    try:
        # Validate ratio format
        valid_ratios = ["16:9", "4:3", "1:1", "3:4", "9:16", "21:9", "9:21"]
        if request.ratio not in valid_ratios:
            raise HTTPException(
                status_code=400,
                detail=f"ratio must be one of: {', '.join(valid_ratios)}"
            )
        
        # Validate resolution
        valid_resolutions = ["480p", "720p"]
        if request.resolution not in valid_resolutions:
            raise HTTPException(
                status_code=400,
                detail="resolution must be either '480p' or '720p'"
            )
        
        # Validate duration
        if request.duration not in [5, 10]:
            raise HTTPException(
                status_code=400,
                detail="duration must be either 5 or 10 seconds"
            )
        
        # Validate fps
        if request.fps not in [16, 24]:
            raise HTTPException(
                status_code=400,
                detail="fps must be either 16 or 24"
            )
        
        result = await video_generation_service.generate_video(
            db=db,
            user_id=user_id,
            prompt=request.prompt,
            ratio=request.ratio,
            resolution=request.resolution,
            duration=request.duration,
            fps=request.fps,
            watermark=request.watermark,
            seed=request.seed,
            camerafixed=request.camerafixed
        )
        
        return VideoGenerationResponse(**result)
        
    except ValueError as e:
        if "Daily limit" in str(e):
            raise HTTPException(
                status_code=429,
                detail=str(e)
            )
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error generating video for user {user_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate video")


@router.get("/status/{task_id}", response_model=VideoTaskStatusResponse)
async def get_video_status(
    task_id: str = Path(..., description="ARK task ID"),
    db: Database = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """
    Get the status of a video generation task.
    """
    try:
        # First check if the task belongs to the user
        from app.db.models import video_generations
        query = video_generations.select().where(
            video_generations.c.task_id == task_id,
            video_generations.c.user_id == user_id
        )
        task_record = await db.fetch_one(query)
        
        if not task_record:
            raise HTTPException(
                status_code=404,
                detail="Video generation task not found"
            )
        
        # Update status from ARK API
        result = await video_generation_service.update_task_status(db, task_id)
        return VideoTaskStatusResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting video status for task {task_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to get video status")


@router.get("/usage", response_model=VideoUsageResponse)
async def get_usage(
    db: Database = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """
    Get current user's video generation usage for today.
    """
    try:
        usage = await video_generation_service.get_user_usage(db, user_id)
        return VideoUsageResponse(**usage)
    except Exception as e:
        logger.error(f"Error getting usage for user {user_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to get usage information")


@router.get("/history", response_model=VideoGenerationHistoryResponse)
async def get_generation_history(
    limit: int = Query(default=20, ge=1, le=100, description="Number of videos to return"),
    offset: int = Query(default=0, ge=0, description="Number of videos to skip"),
    db: Database = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """
    Get user's video generation history.
    """
    try:
        history = await video_generation_service.get_generation_history(
            db, user_id, limit, offset
        )
        
        # Convert to response format
        videos = [VideoGenerationHistoryItem(**item) for item in history]
        
        return VideoGenerationHistoryResponse(
            videos=videos,
            total=len(videos),
            limit=limit,
            offset=offset
        )
    except Exception as e:
        logger.error(f"Error getting history for user {user_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to get generation history")


@router.get("/available-options")
async def get_available_options():
    """
    Get list of available video generation options supported by the model.
    """
    return {
        "ratios": [
            "16:9",   # Landscape
            "4:3",    # Traditional
            "1:1",    # Square
            "3:4",    # Portrait
            "9:16",   # Mobile portrait
            "21:9",   # Ultrawide
            "9:21",   # Tall portrait
        ],
        "resolutions": [
            "480p",   # Standard definition
            "720p",   # High definition
        ],
        "durations": [
            5,        # 5 seconds
            10,       # 10 seconds
        ],
        "fps_options": [
            16,       # 16 fps
            24,       # 24 fps
        ],
        "description": "Supported video generation options",
        "constraints": {
            "max_prompt_length": 1000,
            "seed_range": [-1, 2147483647],
            "daily_limit": 2
        }
    } 