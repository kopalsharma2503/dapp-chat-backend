from pydantic import BaseModel, Field
from typing import Literal, Optional, List, Dict, Any
from uuid import UUID
from datetime import datetime


class ChatMessage(BaseModel):
    """Schema for a single chat message."""
    id: Optional[UUID] = None
    session_id: Optional[UUID] = None
    sender: Literal["user", "bot"]
    message: str
    timestamp: Optional[datetime] = None
    tool_used: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    tokens_used: Optional[int] = None
    response_time_ms: Optional[int] = None


class ChatRequest(BaseModel):
    """Schema for chat request."""
    session_id: Optional[UUID] = None
    message: str = Field(..., min_length=1, max_length=10000, description="User message")
    context: Optional[Dict[str, Any]] = Field(default=None, description="Additional context")
    web_search: Optional[bool] = Field(default=False, description="Enable deep research mode with extensive web search")
    max_web_searches: Optional[int] = Field(default=None, description="Maximum number of web searches (auto-set based on web_search mode)")
    stream: Optional[bool] = Field(default=False, description="Enable streaming response")


class ChatResponse(BaseModel):
    """Schema for chat response."""
    session_id: UUID
    message: str
    tool_used: Optional[str] = None
    tokens_used: Optional[int] = None
    response_time_ms: Optional[int] = None
    metadata: Optional[Dict[str, Any]] = None


class ChatStreamChunk(BaseModel):
    """Schema for streaming chat response chunk."""
    text: str
    session_id: Optional[UUID] = None
    tool_used: Optional[str] = None
    tokens_used: Optional[int] = None
    response_time_ms: Optional[int] = None
    model: Optional[str] = None
    finish_reason: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class ChatSession(BaseModel):
    """Schema for chat session."""
    id: UUID
    user_id: str
    created_at: datetime
    last_activity: datetime
    title: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class ChatHistory(BaseModel):
    """Schema for chat history response."""
    session_id: UUID
    messages: List[ChatMessage]
    total_messages: int


class CreateSessionRequest(BaseModel):
    """Schema for creating a new chat session."""
    title: Optional[str] = Field(None, max_length=500, description="Session title")
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="Session metadata")


class SessionResponse(BaseModel):
    """Schema for session response."""
    id: UUID
    user_id: str
    title: Optional[str] = None
    created_at: datetime
    last_activity: datetime
    message_count: int


class ErrorResponse(BaseModel):
    """Schema for error responses."""
    error: str
    detail: Optional[str] = None
    code: Optional[str] = None


class HealthCheck(BaseModel):
    """Schema for health check response."""
    status: str
    timestamp: datetime
    version: str = "1.0.0"
    services: Dict[str, str] 