# Chat Backend API

A production-ready, high-performance chat backend built with FastAPI, Redis, PostgreSQL, and DeepSeek LLM integration. Features advanced web search capabilities powered by Tavily's search and extract APIs, session management, and a comprehensive tool system.

## 🚀 Features

- **FastAPI** - Modern, fast web framework with automatic API documentation
- **PostgreSQL** - Robust relational database with async support
- **Redis** - High-performance caching layer for sessions and messages
- **DeepSeek LLM** - Advanced language model integration with retry logic
- **Tavily Web Search** - Advanced web search and content extraction using Tavily's Python SDK
- **ARK Image Generation** - Advanced text-to-image generation with daily rate limiting
- **ARK Video Generation** - Advanced text-to-video generation with daily rate limiting
- **Real-time Streaming** - Live chat responses with word-by-word streaming support
- **Pluggable Tools** - Extensible tool system for enhanced capabilities
- **Session Management** - Complete chat session lifecycle management with automatic title generation
- **Health Monitoring** - Built-in health checks and metrics
- **Docker Ready** - Complete containerization setup
- **CORS Support** - Cross-origin resource sharing enabled
- **Background Tasks** - Asynchronous message persistence and title updates

## 📋 Table of Contents

- [Quick Start](#quick-start)
- [API Endpoints](#api-endpoints)
- [Streaming Chat](#streaming-chat)
- [Configuration](#configuration)
- [Architecture](#architecture)
- [Development](#development)
- [Deployment](#deployment)
- [Troubleshooting](#troubleshooting)

## 🏃‍♂️ Quick Start

### Prerequisites

- Docker and Docker Compose
- DeepSeek API key
- Tavily API key
- ARK API key (for image and video generation)
- Python 3.11+ (for local development)

### 1. Environment Setup

Copy the example environment file and configure your settings:

```bash
cp env.example .env
```

Edit `.env` with your actual values:

```env
# DeepSeek LLM API Configuration
LLM_API_KEY=your_actual_deepseek_api_key_here

# Tavily Web Search API Configuration
TRAVILY_API_KEY=your_actual_tavily_api_key_here

# ARK Image Generation API Configuration
ARK_API_KEY=your_actual_ark_api_key_here

# ARK Video Generation API Configuration
ARK_VIDEO_API_URL=https://ark.ap-southeast.volces.com/api/v3/contents/generations/tasks
ARK_VIDEO_MODEL=seedance-1-0-lite-t2v-250428

# Image Generation Limits
MAX_IMAGES_PER_DAY=3

# Video Generation Limits
MAX_VIDEOS_PER_DAY=2

# Database Configuration
DATABASE_URL=postgresql+asyncpg://user:password@postgres:5432/chatdb

# Redis Configuration
REDIS_URL=redis://redis:6379/0

# Application Configuration
APP_HOST=0.0.0.0
APP_PORT=8000
SESSION_TTL_SECONDS=3600
LOG_LEVEL=INFO
```

### 2. Start with Docker Compose

```bash
docker-compose up -d
```

This will start:
- **Redis** (port 6379) - Caching layer
- **PostgreSQL** (port 5432) - Database
- **API Server** (port 8000) - FastAPI application

### 3. Initialize Database

```bash
python init_db.py
```

### 4. Verify Installation

Check the health endpoint:

```bash
curl http://localhost:8000/health
```

Access the API documentation:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 🔐 Authentication

The Chat Backend API uses JWT (JSON Web Token) authentication. All protected endpoints require a valid JWT token in the Authorization header.

### JWT Token Requirements

The API expects JWT tokens with the following structure:

```json
{
  "sub": "user-id",
  "iat": 1751481800,
  "exp": 1751485400,
  "https://hasura.io/jwt/claims": {
    "x-hasura-allowed-roles": ["user"],
    "x-hasura-default-role": "user",
    "x-hasura-user-id": "user-id"
  }
}
```

### Configuration

The application uses environment variables for configuration. Here are the key settings:

```env
# DeepSeek LLM API Configuration
LLM_API_KEY=your_deepseek_api_key_here
LLM_MODEL=deepseek-r1-250528

# Tavily Web Search API Configuration
TRAVILY_API_KEY=your_tavily_api_key_here

# ARK Image Generation API Configuration
ARK_API_KEY=your_ark_api_key_here
ARK_MODEL=seedream-3-0-t2i-250415

# ARK Video Generation API Configuration
ARK_VIDEO_API_URL=https://ark.ap-southeast.volces.com/api/v3/contents/generations/tasks
ARK_VIDEO_MODEL=seedance-1-0-lite-t2v-250428

# Image Generation Limits
MAX_IMAGES_PER_DAY=3

# Video Generation Limits
MAX_VIDEOS_PER_DAY=2

# Database Configuration
DATABASE_URL=postgresql+asyncpg://user:password@postgres:5432/chatdb

# Redis Configuration
REDIS_URL=redis://redis:6379/0

# JWT Configuration
JWT_SECRET_KEY=your_jwt_secret_key_here

# Application Configuration
APP_HOST=0.0.0.0
APP_PORT=8000
SESSION_TTL_SECONDS=3600
LOG_LEVEL=INFO
```

### Usage

Include the JWT token in the Authorization header for all API requests:

```bash
curl -X POST "http://localhost:8000/api/v1/chat/" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Hello, this is authenticated!",
    "web_search": false
  }'
```

**Note:** The `user_id` is automatically extracted from the JWT token's Hasura claims (`x-hasura-user-id`) or falls back to the standard `sub` claim. You no longer need to include `user_id` in request bodies.

### Protected Endpoints

The following endpoints require JWT authentication:
- `POST /api/v1/chat/` - Send chat messages
- `POST /api/v1/chat/stream` - Streaming chat
- `GET /api/v1/history/sessions` - Get user sessions
- `POST /api/v1/history/sessions` - Create new session
- `PUT /api/v1/history/sessions/{session_id}` - Update session
- `DELETE /api/v1/history/sessions/{session_id}` - Delete session

### Development Mode

For development, if JWT signature verification fails, the API will decode tokens without verification and log a warning. In production, ensure you use the correct JWT secret key.

## 📡 API Endpoints

### Core Endpoints

#### `GET /`
Root endpoint with API information.

**Response:**
```json
{
  "message": "Chat Backend API",
  "version": "1.0.0",
  "docs": "/docs",
  "health": "/health"
}
```

#### `GET /health`
Health check for all services.

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:00Z",
  "version": "1.0.0",
  "services": {
    "database": "healthy",
    "redis": "healthy",
    "llm": "healthy"
  }
}
```

#### `GET /metrics`
Basic metrics endpoint for monitoring.

**Response:**
```json
{
  "timestamp": "2024-01-15T10:30:00Z",
  "uptime": "TODO: Implement uptime tracking",
  "requests_total": "TODO: Implement request counting",
  "active_sessions": "TODO: Implement session counting"
}
```

### Chat Endpoints

#### `POST /api/v1/chat/`
Send a message and get AI response with enhanced web search capabilities powered by Tavily's search and extract APIs.

**Two Web Search Modes:**

1. **Limited Mode** (`web_search: false`): Up to 5 web searches with basic search depth and AI-generated answers
2. **Deep Research Mode** (`web_search: true`): Up to 10 web searches with advanced search depth, content extraction, and comprehensive AI analysis

**Advanced Tavily Features Used:**
- **Search Depth**: "basic" for quick results, "advanced" for deep research
- **Content Extraction**: Extract full content from top search results
- **AI Answers**: LLM-generated summaries and insights
- **Time Filtering**: Focus on recent information (day/week/month/year)
- **Domain Control**: Include/exclude specific websites
- **Enhanced Metadata**: Publication dates, relevance scores, and search depth information

**Request Body:**
```json
{
  "message": "What are the latest developments in AI?",
  "session_id": null,
  "web_search": true,
  "max_web_searches": 10,
  "stream": false,
  "context": {}
}
```

**Parameters:**
- `message` (required): User message (1-10000 characters)
- `session_id` (optional): Existing session ID, creates new if not provided
- `web_search` (optional): Enable deep research mode (default: false)
- `max_web_searches` (optional): Maximum number of web searches
- `stream` (optional): Enable streaming response (default: false)
- `context` (optional): Additional context data

**Note:** User ID is automatically extracted from the JWT token and does not need to be included in the request body.

**Response:**
```json
{
  "session_id": "uuid-string",
  "message": "Comprehensive AI response...",
  "tool_used": "deep_research",
  "tokens_used": 1500,
  "response_time_ms": 2500,
  "metadata": {
    "web_search_performed": true,
    "web_search_results_count": 8,
    "research_mode": true,
    "search_queries_count": 5
  }
}
```

**Usage Examples:**

```bash
# Basic chat without web search
curl -X POST "http://localhost:8000/api/v1/chat/" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Hello, how are you?",
    "session_id": null,
    "web_search": false
  }'

# Limited web search mode (up to 5 searches with AI answers)
curl -X POST "http://localhost:8000/api/v1/chat/" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "What is the current weather in New York?",
    "session_id": null,
    "web_search": false,
    "max_web_searches": 5
  }'

# Deep research mode (up to 10 searches with advanced features)
curl -X POST "http://localhost:8000/api/v1/chat/" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Provide a comprehensive analysis of the latest developments in artificial intelligence",
    "session_id": null,
    "web_search": true
  }'

# Regular endpoint with streaming enabled
curl -X POST "http://localhost:8000/api/v1/chat/" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Tell me a story",
    "stream": true
  }'
```

#### `POST /api/v1/chat/stream`
**Dedicated streaming endpoint** that returns AI responses as they are generated. Supports the same web search modes as the regular chat endpoint.

**Request Body:**
```json
{
  "message": "Tell me a story about space exploration",
  "session_id": null,
  "stream": true,
  "web_search": false
}
```

**Parameters:**
- `message` (required): User message (1-10000 characters)
- `session_id` (optional): Existing session ID, creates new if not provided
- `stream` (optional): Enable streaming response (default: false)
- `web_search` (optional): Enable deep research mode (default: false)
- `max_web_searches` (optional): Maximum number of web searches
- `context` (optional): Additional context data

**Note:** User ID is automatically extracted from the JWT token.

**Response Format:**
The response is a stream of JSON objects, one per line (newline-delimited JSON):

```json
{"text": "Once", "session_id": "uuid-string", "tool_used": null, "tokens_used": null, "response_time_ms": null, "model": "deepseek-chat", "finish_reason": null, "metadata": null}
{"text": " upon", "session_id": "uuid-string", "tool_used": null, "tokens_used": null, "response_time_ms": null, "model": "deepseek-chat", "finish_reason": null, "metadata": null}
{"text": " a", "session_id": "uuid-string", "tool_used": null, "tokens_used": null, "response_time_ms": null, "model": "deepseek-chat", "finish_reason": null, "metadata": null}
{"text": " time", "session_id": "uuid-string", "tool_used": null, "tokens_used": null, "response_time_ms": null, "model": "deepseek-chat", "finish_reason": null, "metadata": null}
{"text": "...", "session_id": "uuid-string", "tool_used": null, "tokens_used": null, "response_time_ms": null, "model": "deepseek-chat", "finish_reason": null, "metadata": null}
{"text": "", "session_id": "uuid-string", "tool_used": null, "tokens_used": 150, "response_time_ms": 2500, "model": "deepseek-chat", "finish_reason": "stop", "metadata": null}
```

**Streaming Response Fields:**
- `text`: The text chunk (empty for final chunk)
- `session_id`: Session identifier
- `tool_used`: Tool used for the response (if any)
- `tokens_used`: Total tokens used (only in final chunk)
- `response_time_ms`: Total response time in milliseconds (only in final chunk)
- `model`: LLM model used
- `finish_reason`: Reason for completion ("stop", "error", or null for ongoing)
- `metadata`: Additional metadata (web search info, etc.)

**Usage Examples:**

```bash
# Basic streaming chat
curl -X POST "http://localhost:8000/api/v1/chat/stream" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Tell me a short story",
    "stream": true
  }'

# Streaming with web search
curl -X POST "http://localhost:8000/api/v1/chat/stream" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "What are the latest AI developments?",
    "stream": true,
    "web_search": true
  }'

# Using regular endpoint with streaming enabled
curl -X POST "http://localhost:8000/api/v1/chat/" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Explain quantum computing",
    "stream": true
  }'
```

**JavaScript Example:**
```javascript
const response = await fetch('/api/v1/chat/stream', {
  method: 'POST',
  headers: {
    'Authorization': 'Bearer YOUR_JWT_TOKEN',
    'Content-Type': 'application/json',
  },
  body: JSON.stringify({
    message: 'Tell me a story',
    stream: true
  })
});

const reader = response.body.getReader();
const decoder = new TextDecoder();

while (true) {
  const { done, value } = await reader.read();
  if (done) break;
  
  const chunk = decoder.decode(value);
  const lines = chunk.split('\n');
  
  for (const line of lines) {
    if (line.trim()) {
      const data = JSON.parse(line);
      console.log('Received:', data.text);
      
      if (data.finish_reason === 'stop') {
        console.log('Complete! Tokens used:', data.tokens_used);
        break;
      }
    }
  }
}
```

#### `GET /api/v1/chat/history/{session_id}`
Get chat history for a session.

**Parameters:**
- `session_id` (path): Session identifier
- `limit` (query): Maximum number of messages (default: 50, max: 100)

**Response:**
```json
[
  {
    "id": "uuid-string",
    "session_id": "uuid-string",
    "sender": "user",
    "message": "Hello",
    "timestamp": "2024-01-15T10:30:00Z",
    "tool_used": null,
    "metadata": null
  },
  {
    "id": "uuid-string",
    "session_id": "uuid-string",
    "sender": "bot",
    "message": "Hello! How can I help you today?",
    "timestamp": "2024-01-15T10:30:05Z",
    "tool_used": null,
    "metadata": {
      "tokens_used": 15,
      "response_time_ms": 1200
    }
  }
]
```

#### `DELETE /api/v1/chat/history/{session_id}`
Delete chat history for a session.

**Response:**
```json
{
  "message": "Chat history deleted successfully"
}
```

### Session Management Endpoints

#### `GET /api/v1/history/sessions/{user_id}`
Get all sessions for a user.

**Parameters:**
- `user_id` (path): User identifier
- `limit` (query): Maximum number of sessions (default: 20, max: 100)
- `offset` (query): Number of sessions to skip (default: 0)

**Response:**
```json
[
  {
    "id": "uuid-string",
    "user_id": "user123",
    "title": "AI Discussion",
    "created_at": "2024-01-15T10:30:00Z",
    "last_activity": "2024-01-15T11:45:00Z",
    "message_count": 15
  }
]
```

#### `POST /api/v1/history/sessions`
Create a new chat session.

**Request Body:**
```json
{
  "title": "New Chat Session",
  "metadata": {}
}
```

**Note:** The `user_id` is automatically extracted from the JWT token and does not need to be included in the request body.

**Response:**
```json
{
  "id": "uuid-string",
  "user_id": "user123",
  "title": "New Chat Session",
  "created_at": "2024-01-15T10:30:00Z",
  "last_activity": "2024-01-15T10:30:00Z",
  "message_count": 0
}
```

**Automatic Title Generation:**
- New sessions are created with the title "New Chat" by default
- After 2-3 messages in a session, the title is automatically updated using LLM to reflect the conversation topic
- Title generation runs in the background and doesn't block the main response
- Generated titles are limited to 50 characters and are descriptive of the conversation content

#### `GET /api/v1/history/sessions/{session_id}`
Get a specific chat session.

**Response:**
```json
{
  "id": "uuid-string",
  "user_id": "user123",
  "title": "AI Discussion",
  "created_at": "2024-01-15T10:30:00Z",
  "last_activity": "2024-01-15T11:45:00Z",
  "message_count": 15
}
```

#### `PUT /api/v1/history/sessions/{session_id}`
Update a chat session.

**Parameters:**
- `title` (query): New session title
- `metadata` (query): New session metadata

**Response:**
```json
{
  "message": "Session updated successfully"
}
```

#### `DELETE /api/v1/history/sessions/{session_id}`
Delete a chat session and all its messages.

**Response:**
```json
{
  "message": "Session deleted successfully"
}
```

### Tools Endpoints

#### `GET /api/v1/tools/`
Get list of available tools.

**Response:**
```json
{
  "tools": [
    {
      "name": "current_time",
      "description": "Get current time in specified timezone"
    },
    {
      "name": "date_converter",
      "description": "Convert dates between different formats"
    },
    {
      "name": "text_analyzer",
      "description": "Analyze text and provide statistics"
    },
    {
      "name": "json_validator",
      "description": "Validate and format JSON strings"
    },
    {
      "name": "url_extractor",
      "description": "Extract URLs from text"
    },
    {
      "name": "deep_web_search",
      "description": "Perform deep web research with advanced Tavily features"
    },
    {
      "name": "academic_search",
      "description": "Search academic sources and research papers"
    },
    {
      "name": "technical_search",
      "description": "Search technical documentation and guides"
    },
    {
      "name": "news_search",
      "description": "Search recent news articles with time filtering"
    },
    {
      "name": "current_events_search",
      "description": "Search for current events and recent developments"
    },
    {
      "name": "extract_content",
      "description": "Extract content from a specific URL using Tavily Extract API"
    }
  ],
  "total": 11
}
```

#### `POST /api/v1/tools/{tool_name}`
Execute a specific tool with given parameters.

**Request Body:**
```json
{
  "timezone_name": "UTC"
}
```

**Response:**
```json
{
  "success": true,
  "tool_used": "current_time",
  "result": {
    "current_time": "2024-01-15T10:30:00Z",
    "timezone": "UTC",
    "timestamp": 1705312200.0
  }
}
```

#### `GET /api/v1/tools/{tool_name}/help`
Get help information for a specific tool.

**Response:**
```json
{
  "tool": {
    "name": "current_time",
    "description": "Get current time in specified timezone"
  },
  "help": {
    "description": "Get current time in specified timezone",
    "parameters": {
      "timezone_name": "Optional timezone (e.g., 'UTC', 'America/New_York')"
    },
    "example": {
      "timezone_name": "UTC"
    }
  }
}
```

### Image Generation Endpoints

> **Authentication Note:**
> - All image generation endpoints except `/api/v1/images/available-sizes` require a valid JWT token in the `Authorization` header.
> - If you receive a 401 error, ensure your JWT is valid and not expired.

The Chat Backend API includes advanced image generation capabilities powered by ARK API. Users are limited to 3 free images per day.

#### `POST /api/v1/images/generate`
Generate an image using ARK API with advanced text-to-image capabilities.

**Request Body:**
```json
{
  "prompt": "A beautiful sunset over mountains, digital art style",
  "size": "1024x1024",
  "guidance_scale": 2.5,
  "seed": null,
  "watermark": true,
  "response_format": "url"
}
```

**Parameters:**
- `prompt` (required): Text prompt for image generation (1-1000 characters)
- `size` (optional): Image size in format "widthxheight" (default: "1024x1024")
- `guidance_scale` (optional): Controls prompt adherence (1.0-10.0, default: 2.5)
- `seed` (optional): Random seed for reproducible results (-1 to 2147483647)
- `watermark` (optional): Add AI watermark (default: true)
- `response_format` (optional): "url" or "b64_json" (default: "url")

**Supported Sizes:**
- `1024x1024` (1:1) - Square
- `864x1152` (3:4) - Portrait
- `1152x864` (4:3) - Landscape
- `1280x720` (16:9) - Widescreen
- `720x1280` (9:16) - Mobile portrait
- `832x1248` (2:3) - Tall portrait
- `1248x832` (3:2) - Wide landscape
- `1512x648` (21:9) - Ultra-wide

**Response:**
```json
{
  "id": "uuid-string",
  "model": "seedream-3-0-t2i-250415",
  "created": 1705312200,
  "data": [
    {
      "url": "https://example.com/generated-image.jpg"
    }
  ],
  "usage": {
    "generated_images": 1
  },
  "prompt": "A beautiful sunset over mountains, digital art style",
  "size": "1024x1024",
  "guidance_scale": 2.5,
  "seed": null,
  "watermark": true
}
```

**Usage Examples:**

```bash
# Basic image generation
curl -X POST "http://localhost:8000/api/v1/images/generate" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "A futuristic city skyline at night",
    "size": "1280x720"
  }'

# High-quality image with specific settings
curl -X POST "http://localhost:8000/api/v1/images/generate" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "A majestic dragon flying over a medieval castle, fantasy art style",
    "size": "1024x1024",
    "guidance_scale": 3.5,
    "seed": 12345,
    "watermark": false
  }'

# Portrait image
curl -X POST "http://localhost:8000/api/v1/images/generate" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "A professional headshot of a confident businesswoman",
    "size": "864x1152",
    "guidance_scale": 2.0
  }'
```

#### `GET /api/v1/images/usage`
Get current user's image generation usage for today.

**Response:**
```json
{
  "user_id": "user123",
  "date": "2024-01-15",
  "images_generated": 2,
  "max_images_per_day": 3,
  "remaining": 1
}
```

#### `GET /api/v1/images/history`
Get user's image generation history.

**Parameters:**
- `limit` (query): Number of images to return (1-100, default: 20)
- `offset` (query): Number of images to skip (default: 0)

**Response:**
```json
{
  "images": [
    {
      "id": "uuid-string",
      "prompt": "A beautiful sunset over mountains",
      "image_url": "https://example.com/image1.jpg",
      "model": "seedream-3-0-t2i-250415",
      "size": "1024x1024",
      "guidance_scale": 2.5,
      "seed": null,
      "watermark": true,
      "response_format": "url",
      "created_at": "2024-01-15T10:30:00Z",
      "metadata": {
        "ark_response": {...},
        "usage": {...},
        "created": 1705312200
      }
    }
  ],
  "total": 1,
  "limit": 20,
  "offset": 0
}
```

#### `GET /api/v1/images/available-sizes`
Get list of available image sizes and constraints.

**Response:**
```json
{
  "sizes": [
    "1024x1024",
    "864x1152",
    "1152x864",
    "1280x720",
    "720x1280",
    "832x1248",
    "1248x832",
    "1512x648"
  ],
  "description": "Supported image sizes (width x height in pixels)",
  "constraints": {
    "min_size": "512x512",
    "max_size": "2048x2048",
    "guidance_scale_range": [1.0, 10.0],
    "seed_range": [-1, 2147483647]
  }
}
```

### Rate Limiting

Image generation is limited to **3 free images per user per day** (configurable via `MAX_IMAGES_PER_DAY` environment variable). When the limit is exceeded, the API returns a 429 status code with an error message.

**Error Response (429):**
```json
{
  "detail": "Daily limit of 3 images exceeded"
}
```

### Video Generation Endpoints

> **Authentication Note:**
> - All video generation endpoints except `/api/v1/videos/available-options` require a valid JWT token in the `Authorization` header.
> - If you receive a 401 error, ensure your JWT is valid and not expired.

The Chat Backend API includes advanced video generation capabilities powered by ARK API. Users are limited to 2 free videos per day.

#### `POST /api/v1/videos/generate`
Generate a video using ARK API with advanced text-to-video capabilities.

**Request Body:**
```json
{
  "prompt": "A beautiful sunset over the ocean with gentle waves",
  "ratio": "16:9",
  "resolution": "720p",
  "duration": 5,
  "fps": 24,
  "watermark": false,
  "seed": null,
  "camerafixed": false
}
```

**Parameters:**
- `prompt` (required): Text prompt for video generation (1-1000 characters)
- `ratio` (optional): Video aspect ratio (default: "16:9")
- `resolution` (optional): Video resolution (default: "720p")
- `duration` (optional): Video duration in seconds (5 or 10, default: 5)
- `fps` (optional): Frames per second (16 or 24, default: 24)
- `watermark` (optional): Add watermark (default: false)
- `seed` (optional): Random seed for reproducible results (-1 to 2147483647)
- `camerafixed` (optional): Fix camera position (default: false)

**Supported Options:**
- **Ratios**: `16:9`, `4:3`, `1:1`, `3:4`, `9:16`, `21:9`, `9:21`
- **Resolutions**: `480p`, `720p`
- **Durations**: `5`, `10` seconds
- **FPS**: `16`, `24` frames per second

**Response:**
```json
{
  "id": "uuid-string",
  "task_id": "cgt-2024****-**",
  "model": "seedance-1-0-lite-t2v-250428",
  "prompt": "A beautiful sunset over the ocean with gentle waves",
  "ratio": "16:9",
  "resolution": "720p",
  "duration": 5,
  "fps": 24,
  "watermark": false,
  "seed": null,
  "camerafixed": false,
  "status": "queued",
  "created_at": "2024-01-15T10:30:00Z"
}
```

**Usage Examples:**

```bash
# Basic video generation
curl -X POST "http://localhost:8000/api/v1/videos/generate" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "A majestic eagle soaring through mountain peaks",
    "ratio": "16:9",
    "duration": 10
  }'

# High-quality video with specific settings
curl -X POST "http://localhost:8000/api/v1/videos/generate" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "A futuristic city with flying cars and neon lights",
    "ratio": "21:9",
    "resolution": "720p",
    "duration": 10,
    "fps": 24,
    "seed": 12345,
    "camerafixed": true
  }'

# Portrait video for mobile
curl -X POST "http://localhost:8000/api/v1/videos/generate" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "A dancer performing contemporary moves",
    "ratio": "9:16",
    "resolution": "720p",
    "duration": 5,
    "fps": 24
  }'
```

#### `GET /api/v1/videos/status/{task_id}`
Get the status of a video generation task and download URL when complete.

**Parameters:**
- `task_id` (path): ARK task ID returned from the generate endpoint

**Response:**
```json
{
  "id": "uuid-string",
  "task_id": "cgt-2024****-**",
  "model": "seedance-1-0-lite-t2v-250428",
  "status": "succeeded",
  "video_url": "https://example.com/generated-video.mp4",
  "error": null,
  "usage": {
    "completion_tokens": 35800,
    "total_tokens": 35800
  },
  "created_at": "2024-01-15T10:30:00Z",
  "updated_at": "2024-01-15T10:35:00Z"
}
```

**Status Values:**
- `queued`: Task is in the queue
- `running`: Task is currently processing
- `succeeded`: Task completed successfully
- `failed`: Task failed (check error field)
- `cancelled`: Task was cancelled

#### `GET /api/v1/videos/usage`
Get current user's video generation usage for today.

**Response:**
```json
{
  "user_id": "user123",
  "date": "2024-01-15",
  "videos_generated": 1,
  "max_videos_per_day": 2,
  "remaining": 1
}
```

#### `GET /api/v1/videos/history`
Get user's video generation history.

**Parameters:**
- `limit` (query): Number of videos to return (1-100, default: 20)
- `offset` (query): Number of videos to skip (default: 0)

**Response:**
```json
{
  "videos": [
    {
      "id": "uuid-string",
      "task_id": "cgt-2024****-**",
      "prompt": "A beautiful sunset over the ocean",
      "video_url": "https://example.com/video1.mp4",
      "model": "seedance-1-0-lite-t2v-250428",
      "ratio": "16:9",
      "resolution": "720p",
      "duration": 5,
      "fps": 24,
      "watermark": false,
      "seed": null,
      "camerafixed": false,
      "status": "succeeded",
      "created_at": "2024-01-15T10:30:00Z",
      "updated_at": "2024-01-15T10:35:00Z",
      "metadata": {
        "ark_status": {...},
        "usage": {...}
      }
    }
  ],
  "total": 1,
  "limit": 20,
  "offset": 0
}
```

#### `GET /api/v1/videos/available-options`
Get list of available video generation options and constraints.

**Response:**
```json
{
  "ratios": [
    "16:9",   "4:3",    "1:1",    "3:4",    "9:16",    "21:9",    "9:21"
  ],
  "resolutions": [
    "480p",   "720p"
  ],
  "durations": [
    5,        10
  ],
  "fps_options": [
    16,        24
  ],
  "description": "Supported video generation options",
  "constraints": {
    "max_prompt_length": 1000,
    "seed_range": [-1, 2147483647],
    "daily_limit": 2
  }
}
```

### Video Generation Rate Limiting

Video generation is limited to **2 free videos per user per day** (configurable via `MAX_VIDEOS_PER_DAY` environment variable). When the limit is exceeded, the API returns a 429 status code with an error message.

**Error Response (429):**
```json
{
  "detail": "Daily limit of 2 videos exceeded"
}
```

### Video Generation Workflow

1. **Submit Generation Request**: Call `POST /api/v1/videos/generate` with your prompt and settings
2. **Get Task ID**: The response includes a `task_id` for tracking
3. **Poll for Status**: Use `GET /api/v1/videos/status/{task_id}` to check progress
4. **Download Video**: When status is "succeeded", use the `video_url` to download the video

**Example Workflow:**
```bash
# 1. Generate video
response=$(curl -X POST "http://localhost:8000/api/v1/videos/generate" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"prompt": "A beautiful sunset"}')

task_id=$(echo $response | jq -r '.task_id')

# 2. Check status (poll until complete)
while true; do
  status_response=$(curl -X GET "http://localhost:8000/api/v1/videos/status/$task_id" \
    -H "Authorization: Bearer YOUR_JWT_TOKEN")
  
  status=$(echo $status_response | jq -r '.status')
  echo "Status: $status"
  
  if [ "$status" = "succeeded" ]; then
    video_url=$(echo $status_response | jq -r '.video_url')
    echo "Video ready: $video_url"
    break
  elif [ "$status" = "failed" ]; then
    echo "Generation failed"
    break
  fi
  
  sleep 10  # Wait 10 seconds before checking again
done
```

## 🚀 Streaming Performance Optimizations

The chat backend now includes **optimized streaming** capabilities to address slow initial response times. Here are the key improvements:

### 🏎️ Optimized Streaming Endpoint

**Endpoint**: `/api/v1/chat/stream`

- **Initial response**: ~100-300ms (vs 2-5s before)
- **Background processing**: All heavy operations moved to background
- **No blocking**: Starts streaming immediately
- **Optimized performance**: Connection pooling, reduced timeouts, HTTP/2 support

### 📊 Performance Comparison

| Endpoint | Initial Response | Features | Use Case |
|----------|------------------|----------|----------|
| `/chat/stream` | ~100-300ms | Optimized streaming | All streaming use cases |
| `/chat/` | ~2-5s | Full features | Complete functionality |

### 🔧 Configuration

Add these to your `.env` file for optimal performance:

```env
# Streaming Performance
STREAMING_INITIAL_TIMEOUT=5.0
STREAMING_CHUNK_TIMEOUT=30.0
BACKGROUND_WEB_SEARCH=true

# LLM API Optimizations
LLM_CONNECT_TIMEOUT=10.0
LLM_READ_TIMEOUT=30.0
LLM_MAX_RETRIES=2
```

### 🧪 Testing Performance

Run the performance test script to measure improvements:

```bash
# Update JWT token in the script first
python test_streaming_performance.py
```

### 📈 Key Optimizations

1. **Connection Pooling**: Reusable HTTP clients with HTTP/2 support
2. **Background Processing**: Web search and database operations in background
3. **Reduced Timeouts**: Faster connection and response timeouts
4. **Optimized Prompts**: Shorter system prompts for faster processing
5. **Immediate Streaming**: Start streaming without waiting for heavy operations

### 🔄 Usage

**JavaScript:**
```javascript
fetch('/api/v1/chat/stream', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message: 'Hello', stream: true })
});
```

**Python:**
```python
response = requests.post(
    'http://localhost:8000/api/v1/chat/stream',
    json={'message': 'Hello', 'stream': True},
    stream=True,
    timeout=(5, 30)  # 5s connect, 30s read
)
```

For detailed optimization information, see [STREAMING_OPTIMIZATION.md](STREAMING_OPTIMIZATION.md).

## 📋 Streaming Chat

Streaming chat allows you to receive AI responses as they are generated, word-by-word. This provides a more engaging and responsive user experience, especially for longer responses or when you want to see the AI's thought process in real-time.

### 🎯 Streaming Chat Features

- **Real-time Streaming** - Receive AI responses as they are generated
- **Word-by-Word Delivery** - Stream responses word-by-word for a more natural conversation experience
- **Web Search Integration** - Stream responses for both limited and deep research modes
- **Session Management** - Maintain context across multiple streaming sessions
- **Error Handling** - Graceful error handling with streaming error responses
- **Backward Compatibility** - Regular chat endpoints support streaming via `stream: true` parameter

### 🚀 Getting Started with Streaming

#### Basic Streaming Example

```bash
curl -X POST "http://localhost:8000/api/v1/chat/stream" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user123",
    "message": "Tell me a short story about a robot learning to paint",
    "stream": true
  }'
```

#### Streaming with Web Search

```bash
curl -X POST "http://localhost:8000/api/v1/chat/stream" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user123",
    "message": "What are the latest developments in AI?",
    "stream": true,
    "web_search": true
  }'
```

#### Using Regular Endpoint with Streaming

```bash
curl -X POST "http://localhost:8000/api/v1/chat/" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user123",
    "message": "Explain quantum computing",
    "stream": true
  }'
```

### 📡 Streaming Response Format

The response is a stream of JSON objects, one per line (newline-delimited JSON):

```json
{"text": "Once", "session_id": "uuid-string", "tool_used": null, "tokens_used": null, "response_time_ms": null, "model": "deepseek-chat", "finish_reason": null, "metadata": null}
{"text": " upon", "session_id": "uuid-string", "tool_used": null, "tokens_used": null, "response_time_ms": null, "model": "deepseek-chat", "finish_reason": null, "metadata": null}
{"text": " a", "session_id": "uuid-string", "tool_used": null, "tokens_used": null, "response_time_ms": null, "model": "deepseek-chat", "finish_reason": null, "metadata": null}
{"text": " time", "session_id": "uuid-string", "tool_used": null, "tokens_used": null, "response_time_ms": null, "model": "deepseek-chat", "finish_reason": null, "metadata": null}
{"text": "...", "session_id": "uuid-string", "tool_used": null, "tokens_used": null, "response_time_ms": null, "model": "deepseek-chat", "finish_reason": null, "metadata": null}
{"text": "", "session_id": "uuid-string", "tool_used": null, "tokens_used": 150, "response_time_ms": 2500, "model": "deepseek-chat", "finish_reason": "stop", "metadata": null}
```

### 📊 Streaming Response Fields

| Field | Type | Description |
|-------|------|-------------|
| `text` | string | The text chunk (empty for final chunk) |
| `session_id` | string | Session identifier |
| `tool_used` | string | Tool used for the response (if any) |
| `tokens_used` | integer | Total tokens used (only in final chunk) |
| `response_time_ms` | integer | Total response time in milliseconds (only in final chunk) |
| `model` | string | LLM model used |
| `finish_reason` | string | Reason for completion ("stop", "error", or null for ongoing) |
| `metadata` | object | Additional metadata (web search info, etc.) |

### 💻 Client Implementation Examples

#### JavaScript/TypeScript

```javascript
async function streamChat(message, userId) {
  const response = await fetch('/api/v1/chat/stream', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      user_id: userId,
      message: message,
      stream: true
    })
  });

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let fullResponse = '';

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    
    const chunk = decoder.decode(value);
    const lines = chunk.split('\n');
    
    for (const line of lines) {
      if (line.trim()) {
        const data = JSON.parse(line);
        
        if (data.text) {
          fullResponse += data.text;
          // Update UI with new text
          console.log('Received:', data.text);
        }
        
        if (data.finish_reason === 'stop') {
          console.log('Complete! Tokens used:', data.tokens_used);
          return fullResponse;
        }
        
        if (data.finish_reason === 'error') {
          throw new Error(data.metadata?.error || 'Streaming error');
        }
      }
    }
  }
}

// Usage
streamChat('Tell me a story', 'user123')
  .then(response => console.log('Full response:', response))
  .catch(error => console.error('Error:', error));
```

#### Python

```python
import asyncio
import aiohttp
import json

async def stream_chat(message, user_id):
    async with aiohttp.ClientSession() as session:
        async with session.post(
            'http://localhost:8000/api/v1/chat/stream',
            json={
                'user_id': user_id,
                'message': message,
                'stream': True
            }
        ) as response:
            full_response = ''
            
            async for line in response.content:
                line = line.decode('utf-8').strip()
                if line:
                    data = json.loads(line)
                    
                    if data.get('text'):
                        full_response += data['text']
                        print(data['text'], end='', flush=True)
                    
                    if data.get('finish_reason') == 'stop':
                        print(f"\nComplete! Tokens used: {data.get('tokens_used')}")
                        break
            
            return full_response

# Usage
asyncio.run(stream_chat('Tell me a story', 'user123'))
```

#### React Hook Example

```javascript
import { useState, useCallback } from 'react';

function useStreamingChat() {
  const [isStreaming, setIsStreaming] = useState(false);
  const [currentResponse, setCurrentResponse] = useState('');
  const [error, setError] = useState(null);

  const streamChat = useCallback(async (message, userId) => {
    setIsStreaming(true);
    setCurrentResponse('');
    setError(null);

    try {
      const response = await fetch('/api/v1/chat/stream', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_id: userId,
          message: message,
          stream: true
        })
      });

      const reader = response.body.getReader();
      const decoder = new TextDecoder();

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value);
        const lines = chunk.split('\n');

        for (const line of lines) {
          if (line.trim()) {
            const data = JSON.parse(line);
            
            if (data.text) {
              setCurrentResponse(prev => prev + data.text);
            }
            
            if (data.finish_reason === 'stop') {
              setIsStreaming(false);
              return data;
            }
            
            if (data.finish_reason === 'error') {
              throw new Error(data.metadata?.error || 'Streaming error');
            }
          }
        }
      }
    } catch (err) {
      setError(err.message);
      setIsStreaming(false);
    }
  }, []);

  return { streamChat, isStreaming, currentResponse, error };
}

// Usage in component
function ChatComponent() {
  const { streamChat, isStreaming, currentResponse, error } = useStreamingChat();

  const handleSend = async () => {
    await streamChat('Tell me a story', 'user123');
  };

  return (
    <div>
      <button onClick={handleSend} disabled={isStreaming}>
        {isStreaming ? 'Streaming...' : 'Send Message'}
      </button>
      {currentResponse && <div>{currentResponse}</div>}
      {error && <div style={{color: 'red'}}>{error}</div>}
    </div>
  );
}
```

### 🔧 Best Practices

#### 1. Error Handling
Always handle streaming errors gracefully:

```javascript
if (data.finish_reason === 'error') {
  console.error('Streaming error:', data.metadata?.error);
  // Handle error appropriately
  break;
}
```

#### 2. Connection Management
Implement proper connection cleanup:

```javascript
let abortController = new AbortController();

// Cancel streaming
abortController.abort();

// Use in fetch
fetch('/api/v1/chat/stream', {
  signal: abortController.signal,
  // ... other options
});
```

#### 3. UI Updates
Update UI incrementally for better user experience:

```javascript
// Update UI with each chunk
if (data.text) {
  setResponse(prev => prev + data.text);
  // Or use a more sophisticated approach for better performance
}
```

#### 4. Session Management
Maintain session context across streaming requests:

```javascript
const sessionId = 'existing-session-id';

fetch('/api/v1/chat/stream', {
  method: 'POST',
  body: JSON.stringify({
    user_id: 'user123',
    message: 'Continue the story',
    session_id: sessionId,
    stream: true
  })
});
```

### 🚨 Troubleshooting

#### Common Issues

1. **Connection Timeout**
   - Increase timeout settings in your client
   - Implement retry logic for failed connections

2. **Incomplete Responses**
   - Always check for `finish_reason: 'stop'` before ending
   - Handle partial responses gracefully

3. **Memory Issues**
   - Don't accumulate all chunks in memory for very long responses
   - Implement streaming to UI or file for large responses

4. **CORS Issues**
   - Ensure your server has proper CORS headers
   - Use appropriate headers for streaming responses

#### Debug Mode

Enable debug logging to troubleshoot streaming issues:

```bash
LOG_LEVEL=DEBUG python -m uvicorn app.main:app --reload
```

### 📈 Performance Considerations

- **Chunk Size**: Responses are streamed word-by-word for optimal user experience
- **Memory Usage**: Streaming reduces memory usage compared to buffering entire responses
- **Network Efficiency**: Uses HTTP/1.1 chunked transfer encoding
- **Concurrent Requests**: Supports multiple concurrent streaming requests
- **Session Persistence**: Streaming responses are cached and persisted after completion

### 🔄 Migration from Non-Streaming

If you're migrating from non-streaming to streaming:

1. **Add `stream: true`** to your request payload
2. **Update response handling** to process chunks instead of waiting for complete response
3. **Implement UI updates** to show streaming text
4. **Add error handling** for streaming-specific errors
5. **Test thoroughly** with various response lengths and network conditions

## ⚙️ Configuration

### Environment Variables

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `LLM_API_KEY` | DeepSeek API key | - | Yes |
| `LLM_API_URL` | DeepSeek API URL | `https://api.deepseek.com/v1/chat/completions` | No |
| `TRAVILY_API_KEY` | Tavily API key for web search | - | Yes |
| `DATABASE_URL` | PostgreSQL connection string | - | Yes |
| `REDIS_URL` | Redis connection string | `redis://redis:6379/0` | No |
| `APP_HOST` | Application host | `0.0.0.0` | No |
| `APP_PORT` | Application port | `8000` | No |
| `SESSION_TTL_SECONDS` | Session TTL in seconds | `3600` | No |
| `LOG_LEVEL` | Logging level | `INFO` | No |
| `SENTRY_DSN` | Sentry DSN for error tracking | - | No |

### Web Search Modes Comparison

| Mode | Searches | Search Depth | Features | Response Quality | Use Case |
|------|----------|-------------|----------|------------------|----------|
| **Limited** | Up to 5 | Basic | AI answers, basic metadata | Concise, accurate | General questions, current events |
| **Deep Research** | Up to 10 | Advanced | Content extraction, AI answers, time filtering, domain control, enhanced metadata | Detailed, well-structured | Research topics, analysis requests |

## 🏗️ Architecture

### Core Components

```
app/
├── main.py              # FastAPI application entry point
├── config.py            # Configuration management
├── api/                 # API endpoints
│   ├── chat.py         # Chat functionality
│   ├── history.py      # Session management
│   └── tools.py        # Tool system
├── services/           # Business logic
│   ├── llm_client.py   # DeepSeek LLM integration
│   ├── tool_executor.py # Tool execution system
│   └── web_search.py   # Tavily web search and extract functionality
├── db/                 # Database layer
│   ├── database.py     # Database connection
│   └── models.py       # SQLAlchemy models
├── cache/              # Caching layer
│   └── redis_client.py # Redis client
└── schemas/            # Pydantic schemas
    └── chat.py         # Request/response models
```

### Data Flow

1. **Request Reception** → FastAPI Router
2. **Authentication/Validation** → Pydantic schemas
3. **Cache Check** → Redis for recent messages
4. **Context Building** → Previous conversation context
5. **Web Search** → Tavily search and extract based on mode
6. **LLM Processing** → DeepSeek API with retry logic
7. **Response Processing** → Cache and background persistence
8. **Database Write** → Async background task

### Database Schema

#### `chat_sessions`
- `id` (UUID, Primary Key)
- `user_id` (String)
- `title` (String, Optional)
- `created_at` (Timestamp)
- `last_activity` (Timestamp)
- `metadata` (JSON, Optional)

#### `chat_messages`
- `id` (UUID, Primary Key)
- `session_id` (UUID, Foreign Key)
- `sender` (String: "user" or "bot")
- `message` (Text)
- `tool_used` (String, Optional)
- `metadata` (JSON, Optional)
- `created_at` (Timestamp)

## 🛠️ Development

### Local Development Setup

1. **Clone and setup:**
```bash
git clone <repository-url>
cd chat_backend
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

2. **Start dependencies:**
```bash
docker-compose up redis postgres -d
```

3. **Set environment:**
```bash
cp env.example .env
# Edit .env with your DeepSeek and Tavily API keys
```

4. **Initialize database:**
```bash
python init_db.py
```

5. **Run development server:**
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Available Tools

The system includes several built-in tools:

- **current_time**: Get current time in specified timezone
- **date_converter**: Convert dates between different formats
- **text_analyzer**: Analyze text and provide statistics
- **json_validator**: Validate and format JSON strings
- **url_extractor**: Extract URLs from text

#### Tavily Web Search Tools

The system includes specialized web search tools powered by Tavily's search and extract APIs:

- **deep_web_search**: Perform deep web research with advanced Tavily features including content extraction
- **academic_search**: Search academic sources and research papers from scholarly databases
- **technical_search**: Search technical documentation and guides from developer resources
- **news_search**: Search recent news articles with time filtering from major news sources
- **current_events_search**: Search for current events and recent developments with time filtering
- **extract_content**: Extract content from a specific URL using Tavily Extract API

**Example Usage:**

```bash
# Deep web research with advanced features
curl -X POST "http://localhost:8000/api/v1/tools/deep_web_search" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "artificial intelligence trends 2024",
    "max_results": 10,
    "time_range": "month"
  }'

# Academic research
curl -X POST "http://localhost:8000/api/v1/tools/academic_search" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "machine learning neural networks"
  }'

# Technical documentation search
curl -X POST "http://localhost:8000/api/v1/tools/technical_search" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Python async programming"
  }'

# News search with time filtering
curl -X POST "http://localhost:8000/api/v1/tools/news_search" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "climate change policy",
    "time_range": "week"
  }'

# Extract content from a specific URL
curl -X POST "http://localhost:8000/api/v1/tools/extract_content" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://example.com/article"
  }'
```

**Advanced Search Parameters:**

| Parameter | Description | Values | Example |
|-----------|-------------|--------|---------|
| `query` | Search query | String | "AI trends 2024" |
| `max_results` | Maximum results | 1-20 | 10 |
| `time_range` | Time filter | "day", "week", "month", "year" | "month" |
| `include_domains` | Domains to include | Array of strings | ["github.com", "stackoverflow.com"] |
| `exclude_domains` | Domains to exclude | Array of strings | ["spam-site.com"] |

### Testing

The application includes comprehensive health checks:

```bash
# Test health endpoint
curl http://localhost:8000/health

# Test basic chat
curl -X POST "http://localhost:8000/api/v1/chat/" \
  -H "Content-Type: application/json" \
  -d '{"user_id": "test", "message": "Hello"}'
```

## 🚀 Deployment

### Docker Deployment

1. **Build and run:**
```bash
docker-compose up -d
```

2. **Scale services:**
```bash
docker-compose up -d --scale api=3
```

### Production Considerations

- Set `LOG_LEVEL=WARNING` in production
- Configure proper CORS origins
- Use environment-specific database URLs
- Set up monitoring and logging
- Configure SSL/TLS termination
- Set up proper backup strategies

## 🔧 Troubleshooting

### Common Issues

1. **Database Connection Failed**
   - Check PostgreSQL is running
   - Verify DATABASE_URL format
   - Ensure database exists

2. **Redis Connection Failed**
   - Check Redis is running
   - Verify REDIS_URL format
   - Check network connectivity

3. **LLM API Errors**
   - Verify LLM_API_KEY is set
   - Check API quota and limits
   - Ensure network connectivity

4. **Tavily Web Search Not Working**
   - Verify TRAVILY_API_KEY is set
   - Check internet connectivity
   - Verify search service configuration
   - Check rate limits

### Logs

Check application logs:
```bash
docker-compose logs api
docker-compose logs redis
docker-compose logs postgres
```

### Health Check

Monitor service health:
```bash
curl http://localhost:8000/health
```