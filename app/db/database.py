from databases import Database
from app.config import settings
import logging

logger = logging.getLogger(__name__)

# Global database instance
db = Database(
    settings.database_url,
    min_size=settings.db_min_size,
    max_size=settings.db_max_size
)


async def connect_db():
    """Connect to the database."""
    try:
        await db.connect()
        logger.info("Connected to database successfully")
    except Exception as e:
        logger.error(f"Failed to connect to database: {e}")
        raise


async def disconnect_db():
    """Disconnect from the database."""
    try:
        await db.disconnect()
        logger.info("Disconnected from database successfully")
    except Exception as e:
        logger.error(f"Error disconnecting from database: {e}")


async def get_db() -> Database:
    """Get database instance."""
    return db 