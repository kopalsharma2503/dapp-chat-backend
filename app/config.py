from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Redis Configuration
    redis_url: str = Field(default="redis://redis:6379/0", description="Redis connection URL")
    
    # PostgreSQL Configuration
    database_url: str = Field(
        default="postgresql+asyncpg://user:password@postgres:5432/chatdb",
        description="PostgreSQL database URL"
    )
    
    # DeepSeek LLM API Configuration
    llm_api_url: str = Field(
        default="https://api.deepseek.com/v1/chat/completions",
        description="DeepSeek API endpoint"
    )
    llm_api_key: str = Field(description="DeepSeek API key")
    llm_model: str = Field(default="deepseek-r1-250528", description="DeepSeek model to use")
    
    # ARK Image Generation API Configuration
    ark_api_url: str = Field(
        default="https://ark.ap-southeast.bytepluses.com/api/v3/images/generations",
        description="ARK API endpoint for image generation"
    )
    ark_api_key: Optional[str] = Field(default=None, description="ARK API key for image generation")
    ark_model: str = Field(default="seedream-3-0-t2i-250415", description="ARK model for image generation")
    
    # ARK Video Generation API Configuration
    ark_video_api_url: str = Field(
        default="https://ark.ap-southeast.volces.com/api/v3/contents/generations/tasks",
        description="ARK API endpoint for video generation"
    )
    ark_video_model: str = Field(default="seedance-1-0-lite-t2v-250428", description="ARK model for video generation")
    
    # Image Generation Limits
    max_images_per_day: int = Field(default=3, description="Maximum free images per user per day", alias="MAX_IMAGES_PER_DAY")
    
    # Video Generation Limits
    max_videos_per_day: int = Field(default=2, description="Maximum free videos per user per day", alias="MAX_VIDEOS_PER_DAY")
    
    # Tavily Search API Configuration
    travily_api_key: Optional[str] = Field(
        default=None, 
        description="Tavily search API key",
        alias="TRAVILY_API_KEY"
    )
    
    # Application Configuration
    app_host: str = Field(default="0.0.0.0", description="Application host")
    app_port: int = Field(default=8000, description="Application port")
    app_workers: int = Field(default=1, description="Number of worker processes")
    session_ttl_seconds: int = Field(default=3600, description="Session TTL in seconds")
    
    # CORS Configuration
    cors_origins: str = Field(
        default="*", 
        description="Comma-separated list of allowed CORS origins (use * for all)",
        alias="CORS_ORIGINS"
    )
    cors_methods: str = Field(
        default="GET,POST,PUT,DELETE,OPTIONS",
        description="Comma-separated list of allowed CORS methods",
        alias="CORS_METHODS"
    )
    cors_headers: str = Field(
        default="*",
        description="Comma-separated list of allowed CORS headers (use * for all)",
        alias="CORS_HEADERS"
    )
    cors_credentials: bool = Field(
        default=True,
        description="Allow credentials in CORS requests",
        alias="CORS_CREDENTIALS"
    )
    
    # Sentry Configuration
    sentry_dsn: Optional[str] = Field(default=None, description="Sentry DSN for error tracking")
    
    # Logging
    log_level: str = Field(default="INFO", description="Logging level")
    
    # Database Pool Configuration
    db_min_size: int = Field(default=5, description="Minimum database pool size")
    db_max_size: int = Field(default=20, description="Maximum database pool size")
    
    # JWT Configuration
    jwt_secret_key: str = Field(
        default="51e2f945e45f5e41020f952a0047c3a917d73bb4efebdffd603424564b1ee553", 
        description="JWT secret key for token verification",
        alias="JWT_SECRET_KEY"
    )
    jwt_algorithm: str = Field(default="HS256", description="JWT algorithm")
    
    # Streaming Performance Configuration
    streaming_initial_timeout: float = Field(
        default=5.0, 
        description="Initial timeout for streaming responses in seconds",
        alias="STREAMING_INITIAL_TIMEOUT"
    )
    streaming_chunk_timeout: float = Field(
        default=30.0, 
        description="Timeout for individual streaming chunks in seconds",
        alias="STREAMING_CHUNK_TIMEOUT"
    )
    streaming_buffer_size: int = Field(
        default=1024, 
        description="Buffer size for streaming responses",
        alias="STREAMING_BUFFER_SIZE"
    )
    streaming_chunk_delay: float = Field(
        default=0.001, 
        description="Delay between streaming chunks in seconds for smoothness",
        alias="STREAMING_CHUNK_DELAY"
    )
    background_web_search: bool = Field(
        default=True, 
        description="Perform web search in background for streaming",
        alias="BACKGROUND_WEB_SEARCH"
    )
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings() 