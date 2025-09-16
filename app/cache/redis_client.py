import redis.asyncio as redis
import json
import logging
from typing import Optional, Dict, List, Any
from app.config import settings
import time

logger = logging.getLogger(__name__)

# Global Redis instance
redis_client: Optional[redis.Redis] = None


async def get_redis() -> redis.Redis:
    """Get Redis connection instance."""
    global redis_client
    if not redis_client:
        redis_client = redis.from_url(
            settings.redis_url,
            encoding="utf-8",
            decode_responses=True
        )
    return redis_client


async def cache_session(session_id: str, data: Dict[str, Any]) -> bool:
    """Cache chat session data."""
    start_time = time.time()
    
    try:
        r = await get_redis()
        await r.set(
            f"chat_session:{session_id}",
            json.dumps(data),
            ex=settings.session_ttl_seconds
        )
        total_time = time.time() - start_time
        logger.info(f"Cached session {session_id} in {total_time:.3f}s")
        return True
    except Exception as e:
        total_time = time.time() - start_time
        logger.error(f"Failed to cache session {session_id} after {total_time:.3f}s: {e}")
        return False


async def fetch_session(session_id: str) -> Optional[Dict[str, Any]]:
    """Fetch cached chat session data."""
    try:
        r = await get_redis()
        raw = await r.get(f"chat_session:{session_id}")
        return json.loads(raw) if raw else None
    except Exception as e:
        logger.error(f"Failed to fetch session {session_id}: {e}")
        return None


async def cache_message(session_id: str, message: Dict[str, Any]) -> bool:
    """Cache a single message for a session."""
    start_time = time.time()
    
    try:
        r = await get_redis()
        await r.rpush(
            f"chat_messages:{session_id}",
            json.dumps(message)
        )
        # Set TTL on the messages list
        await r.expire(f"chat_messages:{session_id}", settings.session_ttl_seconds)
        total_time = time.time() - start_time
        logger.info(f"Cached message for session {session_id} in {total_time:.3f}s")
        return True
    except Exception as e:
        total_time = time.time() - start_time
        logger.error(f"Failed to cache message for session {session_id} after {total_time:.3f}s: {e}")
        return False


async def fetch_messages(session_id: str, start: int = 0, end: int = -1) -> List[Dict[str, Any]]:
    """Fetch cached messages for a session."""
    try:
        r = await get_redis()
        raw_messages = await r.lrange(f"chat_messages:{session_id}", start, end)
        return [json.loads(msg) for msg in raw_messages]
    except Exception as e:
        logger.error(f"Failed to fetch messages for session {session_id}: {e}")
        return []


async def delete_session_cache(session_id: str) -> bool:
    """Delete cached session and messages."""
    try:
        r = await get_redis()
        await r.delete(f"chat_session:{session_id}")
        await r.delete(f"chat_messages:{session_id}")
        return True
    except Exception as e:
        logger.error(f"Failed to delete session cache {session_id}: {e}")
        return False


async def get_session_message_count(session_id: str) -> int:
    """Get the number of cached messages for a session."""
    try:
        r = await get_redis()
        return await r.llen(f"chat_messages:{session_id}")
    except Exception as e:
        logger.error(f"Failed to get message count for session {session_id}: {e}")
        return 0


async def close_redis():
    """Close Redis connection."""
    global redis_client
    if redis_client:
        await redis_client.close()
        redis_client = None
        logger.info("Redis connection closed") 