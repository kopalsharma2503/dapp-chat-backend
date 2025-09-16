#!/usr/bin/env python3
"""
Test script to directly test the usage increment functionality.
"""

import asyncio
import logging
from datetime import date
from app.db.database import connect_db, disconnect_db, db
from app.services.image_generation import image_generation_service
from app.db.models import image_generation_usage

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def test_usage_increment():
    """Test the usage increment functionality directly."""
    try:
        await connect_db()
        logger.info("Connected to database")
        
        test_user_id = "3018899c-0a4e-4c64-a87a-ff0b0fb003a4"  # The user from your test
        
        # Check current usage
        logger.info(f"Checking current usage for user: {test_user_id}")
        current_usage = await image_generation_service.get_user_usage(db, test_user_id)
        logger.info(f"Current usage: {current_usage}")
        
        # Try to increment usage manually
        logger.info("Attempting to increment usage...")
        success = await image_generation_service.increment_usage(db, test_user_id)
        logger.info(f"Increment success: {success}")
        
        # Check usage again
        logger.info("Checking usage after increment...")
        new_usage = await image_generation_service.get_user_usage(db, test_user_id)
        logger.info(f"New usage: {new_usage}")
        
        # Check database directly
        logger.info("Checking database directly...")
        query = image_generation_usage.select().where(
            image_generation_usage.c.user_id == test_user_id
        )
        results = await db.fetch_all(query)
        logger.info(f"Direct database results: {results}")
        
    except Exception as e:
        logger.error(f"Error testing usage increment: {e}")
        raise
    finally:
        await disconnect_db()


if __name__ == "__main__":
    asyncio.run(test_usage_increment()) 