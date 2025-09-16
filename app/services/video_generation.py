import aiohttp
import logging
from typing import Dict, Any, Optional
from datetime import datetime, date
from app.config import settings
from app.db.database import get_db
from app.db.models import video_generation_usage, video_generations
from databases import Database
import uuid
import asyncio

logger = logging.getLogger(__name__)


class VideoGenerationService:
    """Service for generating videos using ARK API with usage tracking."""
    
    def __init__(self):
        self.api_url = settings.ark_video_api_url
        self.api_key = settings.ark_api_key
        self.model = settings.ark_video_model
        self.max_videos_per_day = settings.max_videos_per_day
    
    async def check_daily_limit(self, db: Database, user_id: str) -> bool:
        """Check if user has exceeded daily video generation limit."""
        try:
            today = date.today()
            
            # Check if user has a record for today
            query = video_generation_usage.select().where(
                video_generation_usage.c.user_id == user_id,
                video_generation_usage.c.date == today
            )
            result = await db.fetch_one(query)
            
            if result:
                return result["videos_generated"] < self.max_videos_per_day
            else:
                # No record for today, user can generate videos
                return True
                
        except Exception as e:
            logger.error(f"Error checking daily limit for user {user_id}: {e}")
            return False
    
    async def increment_usage(self, db: Database, user_id: str) -> bool:
        """Increment the daily usage count for a user."""
        try:
            today = date.today()
            
            # First, check if a record exists for today
            check_query = video_generation_usage.select().where(
                video_generation_usage.c.user_id == user_id,
                video_generation_usage.c.date == today
            )
            existing_record = await db.fetch_one(check_query)
            
            if existing_record:
                # Update existing record
                update_query = video_generation_usage.update().where(
                    video_generation_usage.c.user_id == user_id,
                    video_generation_usage.c.date == today
                ).values(
                    videos_generated=video_generation_usage.c.videos_generated + 1,
                    updated_at=datetime.now()
                )
                await db.execute(update_query)
            else:
                # Create new record
                insert_query = video_generation_usage.insert().values(
                    id=str(uuid.uuid4()),
                    user_id=user_id,
                    date=today,
                    videos_generated=1
                )
                await db.execute(insert_query)
            
            return True
            
        except Exception as e:
            logger.error(f"Error incrementing usage for user {user_id}: {e}")
            return False
    
    def _build_prompt_with_params(self, prompt: str, ratio: str, resolution: str, duration: int, 
                                 fps: int, watermark: bool, seed: Optional[int], camerafixed: bool) -> str:
        """Build the complete prompt with parameters for ARK API."""
        # Start with the base prompt
        full_prompt = prompt
        
        # Add parameters
        full_prompt += f" --ratio {ratio}"
        full_prompt += f" --resolution {resolution}"
        full_prompt += f" --duration {duration}"
        full_prompt += f" --fps {fps}"
        
        if watermark:
            full_prompt += " --watermark true"
        else:
            full_prompt += " --watermark false"
        
        if seed is not None:
            full_prompt += f" --seed {seed}"
        
        if camerafixed:
            full_prompt += " --camerafixed true"
        else:
            full_prompt += " --camerafixed false"
        
        return full_prompt
    
    async def generate_video(
        self,
        db: Database,
        user_id: str,
        prompt: str,
        ratio: str = "16:9",
        resolution: str = "720p",
        duration: int = 5,
        fps: int = 24,
        watermark: bool = False,
        seed: Optional[int] = None,
        camerafixed: bool = False
    ) -> Dict[str, Any]:
        """Generate a video using ARK API with usage tracking."""
        
        # Check daily limit
        if not await self.check_daily_limit(db, user_id):
            raise ValueError(f"Daily limit of {self.max_videos_per_day} videos exceeded")
        
        # Build the complete prompt with parameters
        full_prompt = self._build_prompt_with_params(
            prompt, ratio, resolution, duration, fps, watermark, seed, camerafixed
        )
        
        # Prepare request payload
        payload = {
            "model": self.model,
            "content": [
                {
                    "type": "text",
                    "text": full_prompt
                }
            ]
        }
        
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
                        raise Exception(f"Video generation failed: {response.status} - {error_text}")
                    
                    result = await response.json()
                    task_id = result.get("id")
                    
                    if not task_id:
                        raise Exception("No task ID returned from ARK API")
                    
                    # Increment usage count
                    await self.increment_usage(db, user_id)
                    
                    # Store generation record
                    generation_id = str(uuid.uuid4())
                    
                    # Store in database
                    insert_query = video_generations.insert().values(
                        id=generation_id,
                        user_id=user_id,
                        prompt=prompt,
                        task_id=task_id,
                        model=self.model,
                        ratio=ratio,
                        resolution=resolution,
                        duration=duration,
                        fps=fps,
                        watermark=watermark,
                        seed=seed,
                        camerafixed=camerafixed,
                        status="queued",
                        metadata={
                            "ark_response": result,
                            "full_prompt": full_prompt
                        }
                    )
                    await db.execute(insert_query)
                    
                    return {
                        "id": generation_id,
                        "task_id": task_id,
                        "model": self.model,
                        "prompt": prompt,
                        "ratio": ratio,
                        "resolution": resolution,
                        "duration": duration,
                        "fps": fps,
                        "watermark": watermark,
                        "seed": seed,
                        "camerafixed": camerafixed,
                        "status": "queued",
                        "created_at": datetime.now().isoformat()
                    }
                    
        except aiohttp.ClientError as e:
            logger.error(f"Network error during video generation: {e}")
            raise Exception(f"Network error during video generation: {e}")
        except Exception as e:
            logger.error(f"Error generating video: {e}")
            raise
    
    async def get_task_status(self, db: Database, task_id: str) -> Dict[str, Any]:
        """Get the status of a video generation task from ARK API."""
        status_url = f"{self.api_url}/{task_id}"
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    status_url,
                    headers=headers,
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as response:
                    
                    if response.status != 200:
                        error_text = await response.text()
                        logger.error(f"ARK API error getting task status: {response.status} - {error_text}")
                        raise Exception(f"Failed to get task status: {response.status} - {error_text}")
                    
                    result = await response.json()
                    return result
                    
        except aiohttp.ClientError as e:
            logger.error(f"Network error getting task status: {e}")
            raise Exception(f"Network error getting task status: {e}")
        except Exception as e:
            logger.error(f"Error getting task status: {e}")
            raise
    
    async def update_task_status(self, db: Database, task_id: str) -> Dict[str, Any]:
        """Update the status of a video generation task and return updated info."""
        try:
            # Get status from ARK API
            ark_status = await self.get_task_status(db, task_id)
            
            # Find the task in our database
            query = video_generations.select().where(
                video_generations.c.task_id == task_id
            )
            task_record = await db.fetch_one(query)
            
            if not task_record:
                raise Exception(f"Task {task_id} not found in database")
            
            # Extract status and video URL
            status = ark_status.get("status", "unknown")
            video_url = None
            error_info = None
            usage_info = None
            
            if status == "succeeded":
                content = ark_status.get("content", {})
                video_url = content.get("video_url")
            elif status == "failed":
                error_info = ark_status.get("error")
            
            usage_info = ark_status.get("usage")
            
            # Update database record
            update_query = video_generations.update().where(
                video_generations.c.task_id == task_id
            ).values(
                status=status,
                video_url=video_url,
                updated_at=datetime.now(),
                metadata={
                    "ark_status": ark_status,
                    "error": error_info,
                    "usage": usage_info
                }
            )
            await db.execute(update_query)
            
            return {
                "id": str(task_record["id"]),
                "task_id": task_id,
                "model": task_record["model"],
                "status": status,
                "video_url": video_url,
                "error": error_info,
                "usage": usage_info,
                "created_at": task_record["created_at"].isoformat(),
                "updated_at": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error updating task status for {task_id}: {e}")
            raise
    
    async def get_user_usage(self, db: Database, user_id: str) -> Dict[str, Any]:
        """Get current user's video generation usage for today."""
        try:
            today = date.today()
            
            query = video_generation_usage.select().where(
                video_generation_usage.c.user_id == user_id,
                video_generation_usage.c.date == today
            )
            result = await db.fetch_one(query)
            
            if result:
                videos_generated = result["videos_generated"]
            else:
                videos_generated = 0
            
            return {
                "user_id": user_id,
                "date": today.isoformat(),
                "videos_generated": videos_generated,
                "max_videos_per_day": self.max_videos_per_day,
                "remaining": max(0, self.max_videos_per_day - videos_generated)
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
        """Get user's video generation history."""
        try:
            query = video_generations.select().where(
                video_generations.c.user_id == user_id
            ).order_by(
                video_generations.c.created_at.desc()
            ).limit(limit).offset(offset)
            
            results = await db.fetch_all(query)
            
            history = []
            for result in results:
                history.append({
                    "id": str(result["id"]),
                    "task_id": result["task_id"],
                    "prompt": result["prompt"],
                    "video_url": result["video_url"],
                    "model": result["model"],
                    "ratio": result["ratio"],
                    "resolution": result["resolution"],
                    "duration": result["duration"],
                    "fps": result["fps"],
                    "watermark": result["watermark"],
                    "seed": result["seed"],
                    "camerafixed": result["camerafixed"],
                    "status": result["status"],
                    "created_at": result["created_at"].isoformat(),
                    "updated_at": result["updated_at"].isoformat(),
                    "metadata": result["metadata"]
                })
            
            return history
            
        except Exception as e:
            logger.error(f"Error getting generation history for user {user_id}: {e}")
            raise


# Global service instance
video_generation_service = VideoGenerationService() 