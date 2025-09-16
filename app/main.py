import os
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env"))
import logging
from datetime import datetime
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager

from app.config import settings
from app.db.database import connect_db, disconnect_db
from app.cache.redis_client import close_redis
from app.api.chat import router as chat_router
from app.api.history import router as history_router
from app.api.tools import router as tools_router
from app.api.image import router as image_router
from app.api.video import router as video_router
from app.schemas.chat import HealthCheck, ErrorResponse

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifespan events."""
    # Startup
    logger.info("Starting up Chat Backend API...")
    try:
        await connect_db()
        logger.info("Database connected successfully")
    except Exception as e:
        logger.error(f"Failed to connect to database: {e}")
        raise
    
    yield
    
    # Shutdown
    logger.info("Shutting down Chat Backend API...")
    try:
        await disconnect_db()
        await close_redis()
        logger.info("Cleanup completed successfully")
    except Exception as e:
        logger.error(f"Error during cleanup: {e}")


# Create FastAPI app
app = FastAPI(
    title="Chat Backend API",
    description="Production-ready chat backend with DeepSeek LLM integration",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# Add middleware
def get_cors_origins():
    """Parse CORS origins from settings."""
    origins = settings.cors_origins.strip()
    if origins == "*":
        return ["*"]
    return [origin.strip() for origin in origins.split(",") if origin.strip()]

def get_cors_methods():
    """Parse CORS methods from settings."""
    methods = settings.cors_methods.strip()
    if methods == "*":
        return ["*"]
    return [method.strip() for method in methods.split(",") if method.strip()]

def get_cors_headers():
    """Parse CORS headers from settings."""
    headers = settings.cors_headers.strip()
    if headers == "*":
        return ["*"]
    return [header.strip() for header in headers.split(",") if header.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_cors_origins(),
    allow_credentials=settings.cors_credentials,
    allow_methods=get_cors_methods(),
    allow_headers=get_cors_headers(),
)

app.add_middleware(GZipMiddleware, minimum_size=1000)


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler for unhandled errors."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            error="Internal server error",
            detail="An unexpected error occurred",
            code="INTERNAL_ERROR"
        ).dict()
    )


# Health check endpoint
@app.get("/health", response_model=HealthCheck)
async def health_check():
    """Health check endpoint for monitoring."""
    try:
        # Check database connection
        from app.db.database import db
        await db.execute("SELECT 1")
        db_status = "healthy"
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        db_status = "unhealthy"
    
    try:
        # Check Redis connection
        from app.cache.redis_client import get_redis
        redis = await get_redis()
        await redis.ping()
        redis_status = "healthy"
    except Exception as e:
        logger.error(f"Redis health check failed: {e}")
        redis_status = "unhealthy"
    
    try:
        # Check LLM API
        from app.services.llm_client import llm_client
        llm_status = "healthy" if await llm_client.health_check() else "unhealthy"
    except Exception as e:
        logger.error(f"LLM health check failed: {e}")
        llm_status = "unhealthy"
    
    overall_status = "healthy" if all(
        status == "healthy" for status in [db_status, redis_status, llm_status]
    ) else "degraded"
    
    return HealthCheck(
        status=overall_status,
        timestamp=datetime.utcnow(),
        services={
            "database": db_status,
            "redis": redis_status,
            "llm": llm_status
        }
    )


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "message": "Chat Backend API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }


# Include routers
app.include_router(chat_router, prefix="/api/v1")
app.include_router(history_router, prefix="/api/v1")
app.include_router(tools_router, prefix="/api/v1")
app.include_router(image_router, prefix="/api/v1")
app.include_router(video_router, prefix="/api/v1")


# Add metrics endpoint (basic implementation)
@app.get("/metrics")
async def metrics():
    """Basic metrics endpoint for monitoring."""
    # In production, you'd want to use prometheus_client
    # to expose detailed metrics
    return {
        "timestamp": datetime.utcnow().isoformat(),
        "uptime": "TODO: Implement uptime tracking",
        "requests_total": "TODO: Implement request counting",
        "active_sessions": "TODO: Implement session counting"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.app_host,
        port=settings.app_port,
        workers=settings.app_workers if not os.getenv("DEBUG") else 1,  # Use 1 worker in debug mode
        reload=True,  # Set to False in production
        log_level=settings.log_level.lower()
    ) 