#!/usr/bin/env python3
"""
Database initialization script for the chat backend.

This script creates all the necessary database tables for the chat backend application.
It should be run once to set up the database schema.

Usage:
    python init_db.py
"""

import asyncio
import logging
import sys
from pathlib import Path

# Add the app directory to the Python path
sys.path.insert(0, str(Path(__file__).parent / "app"))

from app.db.models import metadata
from app.db.database import connect_db, disconnect_db
from app.config import settings
from sqlalchemy import create_engine
from sqlalchemy_utils import database_exists, create_database

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def create_sync_engine():
    """Create a synchronous SQLAlchemy engine for database operations."""
    # Convert async URL to sync URL for database creation
    sync_url = settings.database_url.replace('+asyncpg', '+psycopg2')
    # Ensure we're using the correct PostgreSQL dialect
    if 'postgresql' in sync_url and '+psycopg2' not in sync_url:
        sync_url = sync_url.replace('postgresql://', 'postgresql+psycopg2://')
    return create_engine(sync_url)


async def init_database():
    """Initialize the database by creating all tables."""
    try:
        logger.info("Starting database initialization...")
        
        # Create sync engine for database operations
        engine = create_sync_engine()
        
        # Check if database exists, create if it doesn't
        if not database_exists(engine.url):
            logger.info(f"Database does not exist. Creating database: {engine.url}")
            create_database(engine.url)
            logger.info("Database created successfully")
        else:
            logger.info("Database already exists")
        
        # Create all tables
        logger.info("Creating database tables...")
        metadata.create_all(engine)
        logger.info("All tables created successfully")
        
        # List created tables
        table_names = metadata.tables.keys()
        logger.info(f"Created tables: {', '.join(table_names)}")
        
        # Close the engine
        engine.dispose()
        
        # Test async connection
        logger.info("Testing async database connection...")
        await connect_db()
        await disconnect_db()
        logger.info("Async connection test successful")
        
        logger.info("Database initialization completed successfully!")
        
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        raise


def main():
    """Main function to run the database initialization."""
    try:
        asyncio.run(init_database())
        print("✅ Database initialization completed successfully!")
        sys.exit(0)
    except Exception as e:
        print(f"❌ Database initialization failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main() 