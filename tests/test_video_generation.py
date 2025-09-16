#!/usr/bin/env python3
"""
Test script for video generation functionality.
"""

import asyncio
import logging
from app.services.video_generation import video_generation_service
from app.db.database import connect_db, disconnect_db
from app.config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def test_video_generation():
    """Test video generation functionality."""
    try:
        # Connect to database
        await connect_db()
        logger.info("Connected to database")
        
        # Test user ID
        test_user_id = "test_user_123"
        
        # Test daily limit check
        logger.info("Testing daily limit check...")
        from app.db.database import db
        can_generate = await video_generation_service.check_daily_limit(
            db, test_user_id
        )
        logger.info(f"Can generate video: {can_generate}")
        
        # Test usage tracking
        logger.info("Testing usage tracking...")
        usage = await video_generation_service.get_user_usage(
            db, test_user_id
        )
        logger.info(f"Current usage: {usage}")
        
        # Test prompt building
        logger.info("Testing prompt building...")
        full_prompt = video_generation_service._build_prompt_with_params(
            prompt="A beautiful sunset over the ocean",
            ratio="16:9",
            resolution="720p",
            duration=5,
            fps=24,
            watermark=False,
            seed=42,
            camerafixed=False
        )
        logger.info(f"Built prompt: {full_prompt}")
        
        # Test history retrieval
        logger.info("Testing history retrieval...")
        history = await video_generation_service.get_generation_history(
            db, test_user_id, limit=5, offset=0
        )
        logger.info(f"History items: {len(history)}")
        
        logger.info("All tests completed successfully!")
        
    except Exception as e:
        logger.error(f"Test failed: {e}")
        raise
    finally:
        await disconnect_db()


if __name__ == "__main__":
    asyncio.run(test_video_generation()) 