from sqlalchemy import Table, Column, String, DateTime, JSON, ForeignKey, Text, Integer, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy import MetaData
import uuid

# Create metadata instance
metadata = MetaData()

# Chat Sessions Table
chat_sessions = Table(
    "chat_sessions",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
    Column("user_id", String(255), nullable=False, index=True),
    Column("created_at", DateTime(timezone=True), server_default=func.now()),
    Column("last_activity", DateTime(timezone=True), server_default=func.now(), onupdate=func.now()),
    Column("metadata", JSON, nullable=True),
    Column("title", String(500), nullable=True),
)

# Chat Messages Table
chat_messages = Table(
    "chat_messages",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
    Column("session_id", UUID(as_uuid=True), ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False, index=True),
    Column("sender", String(50), nullable=False),  # "user" or "bot"
    Column("message", Text, nullable=False),
    Column("timestamp", DateTime(timezone=True), server_default=func.now()),
    Column("tool_used", String(100), nullable=True),
    Column("metadata", JSON, nullable=True),
    Column("tokens_used", Integer, nullable=True),
    Column("response_time_ms", Integer, nullable=True),
)

# User Sessions Table (for session management)
user_sessions = Table(
    "user_sessions",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
    Column("user_id", String(255), nullable=False, index=True),
    Column("session_token", String(255), nullable=False, unique=True),
    Column("created_at", DateTime(timezone=True), server_default=func.now()),
    Column("expires_at", DateTime(timezone=True), nullable=False),
    Column("is_active", Boolean, default=True),
)

# Image Generation Usage Table
image_generation_usage = Table(
    "image_generation_usage",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
    Column("user_id", String(255), nullable=False, index=True),
    Column("date", DateTime(timezone=True), nullable=False, index=True),  # Date only (no time)
    Column("images_generated", Integer, default=0, nullable=False),
    Column("created_at", DateTime(timezone=True), server_default=func.now()),
    Column("updated_at", DateTime(timezone=True), server_default=func.now(), onupdate=func.now()),
)

# Image Generation History Table
image_generations = Table(
    "image_generations",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
    Column("user_id", String(255), nullable=False, index=True),
    Column("prompt", Text, nullable=False),
    Column("image_url", String(1000), nullable=True),
    Column("image_data", Text, nullable=True),  # Base64 data if response_format is b64_json
    Column("model", String(100), nullable=False),
    Column("size", String(50), nullable=True),
    Column("guidance_scale", Integer, nullable=True),
    Column("seed", Integer, nullable=True),
    Column("watermark", Boolean, default=True),
    Column("response_format", String(20), default="url"),
    Column("created_at", DateTime(timezone=True), server_default=func.now()),
    Column("metadata", JSON, nullable=True),
)

# Video Generation Usage Table
video_generation_usage = Table(
    "video_generation_usage",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
    Column("user_id", String(255), nullable=False, index=True),
    Column("date", DateTime(timezone=True), nullable=False, index=True),  # Date only (no time)
    Column("videos_generated", Integer, default=0, nullable=False),
    Column("created_at", DateTime(timezone=True), server_default=func.now()),
    Column("updated_at", DateTime(timezone=True), server_default=func.now(), onupdate=func.now()),
)

# Video Generation History Table
video_generations = Table(
    "video_generations",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
    Column("user_id", String(255), nullable=False, index=True),
    Column("prompt", Text, nullable=False),
    Column("task_id", String(255), nullable=True),  # ARK task ID
    Column("video_url", String(1000), nullable=True),
    Column("model", String(100), nullable=False),
    Column("ratio", String(20), nullable=True),  # 16:9, 4:3, 1:1, etc.
    Column("resolution", String(20), nullable=True),  # 480p, 720p
    Column("duration", Integer, nullable=True),  # Duration in seconds
    Column("fps", Integer, nullable=True),  # Frames per second
    Column("watermark", Boolean, default=False),
    Column("seed", Integer, nullable=True),
    Column("camerafixed", Boolean, default=False),
    Column("status", String(50), default="queued"),  # queued, running, succeeded, failed, cancelled
    Column("created_at", DateTime(timezone=True), server_default=func.now()),
    Column("updated_at", DateTime(timezone=True), server_default=func.now(), onupdate=func.now()),
    Column("metadata", JSON, nullable=True),
) 