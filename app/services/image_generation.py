import aiohttp
import logging
from typing import Dict, Any, Optional
from datetime import datetime, date
from app.config import settings
from app.db.database import get_db
from app.db.models import image_generation_usage, image_generations
from databases import Database
import uuid

logger = logging.getLogger(__name__)


class ImageGenerationService:
    """Service for generating images using ARK API with usage tracking."""
    
    def __init__(self):
        self.api_url = settings.ark_api_url
        self.api_key = settings.ark_api_key
        self.model = settings.ark_model
        self.max_images_per_day = settings.max_images_per_day
    
    async def check_daily_limit(self, db: Database, user_id: str) -> bool:
        """Check if user has exceeded daily image generation limit."""
        try:
            today = date.today()
            
            # Check if user has a record for today
            query = image_generation_usage.select().where(
                image_generation_usage.c.user_id == user_id,
                image_generation_usage.c.date == today
            )
            result = await db.fetch_one(query)
            
            if result:
                return result["images_generated"] < self.max_images_per_day
            else:
                # No record for today, user can generate images
                return True
                
        except Exception as e:
            logger.error(f"Error checking daily limit for user {user_id}: {e}")
            return False
    
    async def increment_usage(self, db: Database, user_id: str) -> bool:
        """Increment the daily usage count for a user."""
        try:
            today = date.today()
            
            # First, check if a record exists for today
            check_query = image_generation_usage.select().where(
                image_generation_usage.c.user_id == user_id,
                image_generation_usage.c.date == today
            )
            existing_record = await db.fetch_one(check_query)
            
            if existing_record:
                # Update existing record
                update_query = image_generation_usage.update().where(
                    image_generation_usage.c.user_id == user_id,
                    image_generation_usage.c.date == today
                ).values(
                    images_generated=image_generation_usage.c.images_generated + 1,
                    updated_at=datetime.now()
                )
                await db.execute(update_query)
            else:
                # Create new record
                insert_query = image_generation_usage.insert().values(
                    id=str(uuid.uuid4()),
                    user_id=user_id,
                    date=today,
                    images_generated=1
                )
                await db.execute(insert_query)
            
            return True
            
        except Exception as e:
            logger.error(f"Error incrementing usage for user {user_id}: {e}")
            return False
    
    async def generate_image(
        self,
        db: Database,
        user_id: str,
        prompt: str,
        size: str = "1024x1024",
        guidance_scale: float = 2.5,
        seed: Optional[int] = None,
        watermark: bool = True,
        response_format: str = "url"
    ) -> Dict[str, Any]:
        """Generate an image using ARK API with usage tracking."""
        
        # Check daily limit
        if not await self.check_daily_limit(db, user_id):
            raise ValueError(f"Daily limit of {self.max_images_per_day} images exceeded")
        
        # Prepare request payload
        payload = {
            "model": self.model,
            "prompt": prompt,
            "response_format": response_format,
            "size": size,
            "guidance_scale": guidance_scale,
            "watermark": watermark
        }
        
        if seed is not None:
            payload["seed"] = seed
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self.api_url,
                    json=payload,
                    headers=headers,
                    timeout=aiohttp.ClientTimeout(total=60)
                ) as response:
                    
                    if response.status != 200:
                        error_text = await response.text()
                        logger.error(f"ARK API error: {response.status} - {error_text}")
                        raise Exception(f"Image generation failed: {response.status} - {error_text}")
                    
                    result = await response.json()
                    
                    # Increment usage count
                    await self.increment_usage(db, user_id)
                    
                    # Store generation record
                    generation_id = str(uuid.uuid4())
                    image_data = None
                    image_url = None
                    
                    if result.get("data") and len(result["data"]) > 0:
                        if response_format == "url":
                            image_url = result["data"][0].get("url")
                        elif response_format == "b64_json":
                            image_data = result["data"][0].get("b64_json")
                    
                    # Store in database
                    insert_query = image_generations.insert().values(
                        id=generation_id,
                        user_id=user_id,
                        prompt=prompt,
                        image_url=image_url,
                        image_data=image_data,
                        model=self.model,
                        size=size,
                        guidance_scale=guidance_scale,
                        seed=seed,
                        watermark=watermark,
                        response_format=response_format,
                        metadata={
                            "ark_response": result,
                            "usage": result.get("usage", {}),
                            "created": result.get("created")
                        }
                    )
                    await db.execute(insert_query)
                    
                    return {
                        "id": generation_id,
                        "model": result.get("model"),
                        "created": result.get("created"),
                        "data": result.get("data", []),
                        "usage": result.get("usage", {}),
                        "prompt": prompt,
                        "size": size,
                        "guidance_scale": guidance_scale,
                        "seed": seed,
                        "watermark": watermark
                    }
                    
        except aiohttp.ClientError as e:
            logger.error(f"Network error during image generation: {e}")
            raise Exception(f"Network error during image generation: {e}")
        except Exception as e:
            logger.error(f"Error generating image: {e}")
            raise
    
    async def get_user_usage(self, db: Database, user_id: str) -> Dict[str, Any]:
        """Get current user's image generation usage for today."""
        try:
            today = date.today()
            
            query = image_generation_usage.select().where(
                image_generation_usage.c.user_id == user_id,
                image_generation_usage.c.date == today
            )
            result = await db.fetch_one(query)
            
            if result:
                return {
                    "user_id": user_id,
                    "date": str(result["date"]),
                    "images_generated": result["images_generated"],
                    "max_images_per_day": self.max_images_per_day,
                    "remaining": max(0, self.max_images_per_day - result["images_generated"])
                }
            else:
                return {
                    "user_id": user_id,
                    "date": str(today),
                    "images_generated": 0,
                    "max_images_per_day": self.max_images_per_day,
                    "remaining": self.max_images_per_day
                }
                
        except Exception as e:
            logger.error(f"Error getting usage for user {user_id}: {e}")
            raise
    
    async def get_generation_history(
        self,
        db: Database,
        user_id: str,
        limit: int = 20,
        offset: int = 0
    ) -> list:
        """Get user's image generation history."""
        try:
            query = image_generations.select().where(
                image_generations.c.user_id == user_id
            ).order_by(
                image_generations.c.created_at.desc()
            ).limit(limit).offset(offset)
            
            results = await db.fetch_all(query)
            
            return [
                {
                    "id": str(result["id"]),
                    "prompt": result["prompt"],
                    "image_url": result["image_url"],
                    "model": result["model"],
                    "size": result["size"],
                    "guidance_scale": result["guidance_scale"],
                    "seed": result["seed"],
                    "watermark": result["watermark"],
                    "response_format": result["response_format"],
                    "created_at": str(result["created_at"]),
                    "metadata": result["metadata"]
                }
                for result in results
            ]
            
        except Exception as e:
            logger.error(f"Error getting generation history for user {user_id}: {e}")
            raise


# Global service instance
image_generation_service = ImageGenerationService() 