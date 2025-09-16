from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any


class ImageGenerationRequest(BaseModel):
    """Request schema for image generation."""
    prompt: str = Field(..., description="Text prompt for image generation", min_length=1, max_length=1000)
    size: str = Field(default="1024x1024", description="Image size (width x height)")
    guidance_scale: float = Field(default=2.5, ge=1.0, le=10.0, description="Guidance scale for generation")
    seed: Optional[int] = Field(default=None, ge=-1, le=2147483647, description="Random seed for generation")
    watermark: bool = Field(default=True, description="Whether to add watermark")
    response_format: str = Field(default="url", description="Response format: 'url' or 'b64_json'")


class ImageGenerationResponse(BaseModel):
    """Response schema for image generation."""
    id: str
    model: str
    created: int
    data: List[Dict[str, Any]]
    usage: Dict[str, Any]
    prompt: str
    size: str
    guidance_scale: float
    seed: Optional[int]
    watermark: bool


class ImageUsageResponse(BaseModel):
    """Response schema for user's image generation usage."""
    user_id: str
    date: str
    images_generated: int
    max_images_per_day: int
    remaining: int


class ImageGenerationHistoryItem(BaseModel):
    """Schema for a single image generation history item."""
    id: str
    prompt: str
    image_url: Optional[str]
    model: str
    size: Optional[str]
    guidance_scale: Optional[float]
    seed: Optional[int]
    watermark: Optional[bool]
    response_format: str
    created_at: str
    metadata: Optional[Dict[str, Any]]


class ImageGenerationHistoryResponse(BaseModel):
    """Response schema for image generation history."""
    images: List[ImageGenerationHistoryItem]
    total: int
    limit: int
    offset: int


class ErrorResponse(BaseModel):
    """Error response schema."""
    error: str
    detail: Optional[str] = None 