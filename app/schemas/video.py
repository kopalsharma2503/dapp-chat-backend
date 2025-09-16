from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any


class VideoGenerationRequest(BaseModel):
    """Request schema for video generation."""
    prompt: str = Field(..., description="Text prompt for video generation", min_length=1, max_length=1000)
    ratio: str = Field(default="16:9", description="Video aspect ratio (16:9, 4:3, 1:1, 3:4, 9:16, 21:9, 9:21)")
    resolution: str = Field(default="720p", description="Video resolution (480p, 720p)")
    duration: int = Field(default=5, ge=5, le=10, description="Video duration in seconds")
    fps: int = Field(default=24, ge=16, le=24, description="Frames per second")
    watermark: bool = Field(default=False, description="Whether to add watermark")
    seed: Optional[int] = Field(default=None, ge=-1, le=2147483647, description="Random seed for generation")
    camerafixed: bool = Field(default=False, description="Whether to fix camera position")


class VideoGenerationResponse(BaseModel):
    """Response schema for video generation."""
    id: str
    task_id: str
    model: str
    prompt: str
    ratio: str
    resolution: str
    duration: int
    fps: int
    watermark: bool
    seed: Optional[int]
    camerafixed: bool
    status: str
    created_at: str


class VideoTaskStatusResponse(BaseModel):
    """Response schema for video task status."""
    id: str
    task_id: str
    model: str
    status: str
    video_url: Optional[str]
    error: Optional[Dict[str, Any]]
    usage: Optional[Dict[str, Any]]
    created_at: str
    updated_at: str


class VideoUsageResponse(BaseModel):
    """Response schema for user's video generation usage."""
    user_id: str
    date: str
    videos_generated: int
    max_videos_per_day: int
    remaining: int


class VideoGenerationHistoryItem(BaseModel):
    """Schema for a single video generation history item."""
    id: str
    task_id: Optional[str]
    prompt: str
    video_url: Optional[str]
    model: str
    ratio: Optional[str]
    resolution: Optional[str]
    duration: Optional[int]
    fps: Optional[int]
    watermark: Optional[bool]
    seed: Optional[int]
    camerafixed: Optional[bool]
    status: str
    created_at: str
    updated_at: str
    metadata: Optional[Dict[str, Any]]


class VideoGenerationHistoryResponse(BaseModel):
    """Response schema for video generation history."""
    videos: List[VideoGenerationHistoryItem]
    total: int
    limit: int
    offset: int


class ErrorResponse(BaseModel):
    """Error response schema."""
    error: str
    detail: Optional[str] = None 