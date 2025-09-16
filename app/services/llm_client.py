import httpx
import json
import logging
import time
import asyncio
from typing import Dict, Any, Optional, List, AsyncGenerator
from app.config import settings

logger = logging.getLogger(__name__)


class DeepSeekClient:
    """Client for interacting with DeepSeek LLM API with optimized connection handling."""
    
    def __init__(self):
        self.api_url = settings.llm_api_url
        self.api_key = settings.llm_api_key
        # Increased timeouts to allow up to 120 seconds for LLM responses
        self.timeout = httpx.Timeout(120.0, connect=10.0, read=120.0, write=10.0)
        self.max_retries = 2  # Reduced retries for faster failure
        self.retry_delay = 1.0  # Increased delay between retries
        # Connection pool for better performance
        self._client = None
        self._client_lock = asyncio.Lock()
    
    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client with connection pooling."""
        if self._client is None:
            async with self._client_lock:
                if self._client is None:
                    limits = httpx.Limits(max_keepalive_connections=20, max_connections=100)
                    
                    # Try to use HTTP/2 if available, fallback to HTTP/1.1
                    try:
                        self._client = httpx.AsyncClient(
                            timeout=self.timeout,
                            limits=limits,
                            http2=True  # Enable HTTP/2 for better performance
                        )
                        logger.info("HTTP client initialized with HTTP/2 support")
                    except Exception as e:
                        logger.warning(f"HTTP/2 not available, falling back to HTTP/1.1: {e}")
                        self._client = httpx.AsyncClient(
                            timeout=self.timeout,
                            limits=limits,
                            http2=False  # Fallback to HTTP/1.1
                        )
                        logger.info("HTTP client initialized with HTTP/1.1")
        return self._client
    
    async def _close_client(self):
        """Close the HTTP client."""
        if self._client:
            await self._client.aclose()
            self._client = None
    
    async def generate(
        self, 
        message: str, 
        context: Optional[List[Dict[str, str]]] = None,
        temperature: float = 0.3,
        max_tokens: int = 8000
    ) -> Dict[str, Any]:
        """
        Generate a response from DeepSeek API.
        
        Args:
            message: The user's message
            context: Previous conversation context
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            
        Returns:
            Dict containing response text and metadata
        """
        # Validate API configuration
        if not self.api_key or self.api_key == "dummy_key":
            logger.info("Using dummy API key - returning mock response for testing")
            return {
                "text": f"This is a mock response for testing. You said: '{message}'. Please set a real DeepSeek API key for actual functionality.",
                "tokens_used": 50,
                "response_time_ms": 100,
                "model": settings.llm_model,
                "finish_reason": "stop"
            }
            
        if not self.api_url:
            logger.error("LLM API URL not configured")
            return {
                "text": "Error: LLM API URL not configured",
                "tokens_used": None,
                "response_time_ms": 0,
                "model": settings.llm_model,
                "finish_reason": "error"
            }
            
        start_time = time.time()
        
        # Prepare messages for the API
        messages = []
        
        # Add default system prompt if no system message exists in context
        has_system_message = context and any(msg.get("role") == "system" for msg in context)
        if not has_system_message:
            messages.append({
                "role": "system",
                "content": """You are a helpful, knowledgeable, and friendly AI assistant. You provide accurate, informative, and engaging responses to user questions. You can:

- Answer questions on a wide range of topics
- Provide detailed explanations and examples
- Help with problem-solving and analysis
- Engage in casual conversation
- Admit when you don't know something
- Ask clarifying questions when needed

Always be helpful, respectful, and aim to provide value in your responses."""
            })
        
        if context:
            messages.extend(context)
        
        messages.append({"role": "user", "content": message})
        
        payload = {
            "model": settings.llm_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False
        }
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        for attempt in range(self.max_retries):
            try:
                client = await self._get_client()
                response = await client.post(
                    self.api_url,
                    json=payload,
                    headers=headers
                )
                
                response.raise_for_status()
                data = response.json()
                
                # Extract response content
                if "choices" in data and len(data["choices"]) > 0:
                    choice = data["choices"][0]
                    if "message" in choice and "content" in choice["message"]:
                        response_text = choice["message"]["content"]
                        
                        # Calculate response time
                        response_time_ms = int((time.time() - start_time) * 1000)
                        
                        # Extract token usage if available
                        tokens_used = None
                        if "usage" in data:
                            tokens_used = data["usage"].get("total_tokens")
                        
                        return {
                            "text": response_text,
                            "tokens_used": tokens_used,
                            "response_time_ms": response_time_ms,
                            "model": data.get("model"),
                            "finish_reason": choice.get("finish_reason")
                        }
                
                raise ValueError("Invalid response format from DeepSeek API")
                    
            except httpx.HTTPStatusError as e:
                logger.error(f"HTTP error on attempt {attempt + 1}: {e.response.status_code} - {e.response.text}")
                if e.response.status_code in [401, 403]:
                    raise ValueError("Invalid API key or insufficient permissions")
                elif e.response.status_code == 429:
                    # Rate limited, wait longer
                    await asyncio.sleep(self.retry_delay * (2 ** attempt))
                    continue
                elif attempt == self.max_retries - 1:
                    raise
                    
            except httpx.RequestError as e:
                logger.error(f"Request error on attempt {attempt + 1}: {e!r}")
                logger.error(f"Request error details: type={type(e).__name__}, args={e.args}")
                if hasattr(e, 'request'):
                    logger.error(f"Request URL: {getattr(e, 'request', None).url if getattr(e, 'request', None) else None}")
                # Add more specific error information
                if isinstance(e, httpx.ConnectError):
                    logger.error(f"Connection error: Unable to connect to {self.api_url}")
                elif isinstance(e, httpx.TimeoutException):
                    logger.error(f"Timeout error: Request timed out after {self.timeout}")
                elif isinstance(e, httpx.ConnectTimeout):
                    logger.error(f"Connection timeout: Unable to establish connection within {self.timeout.connect}")
                elif isinstance(e, httpx.ReadTimeout):
                    logger.error(f"Read timeout: Response took longer than {self.timeout.read}")
                else:
                    logger.error(f"Unknown request error type: {type(e).__name__}")
                
                # For title generation, we can be more lenient with timeouts
                if "title" in message.lower() or "generate" in message.lower():
                    logger.warning(f"Title generation request timed out, using fallback")
                    if attempt == self.max_retries - 1:
                        # Return a fallback response for title generation
                        return {
                            "text": "New Chat",
                            "tokens_used": 0,
                            "response_time_ms": 0,
                            "model": settings.llm_model,
                            "finish_reason": "timeout"
                        }
                
                if attempt == self.max_retries - 1:
                    raise
                    
            except Exception as e:
                logger.error(f"Unexpected error on attempt {attempt + 1}: {e}")
                if attempt == self.max_retries - 1:
                    raise
            
            # Wait before retry
            if attempt < self.max_retries - 1:
                await asyncio.sleep(self.retry_delay * (2 ** attempt))
        
        raise Exception("Failed to generate response after all retries")

    async def generate_stream(
        self, 
        message: str, 
        context: Optional[List[Dict[str, str]]] = None,
        temperature: float = 0.7,
        max_tokens: int = 8000
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Generate a streaming response from DeepSeek API with optimized performance.
        
        Args:
            message: The user's message
            context: Previous conversation context
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            
        Yields:
            Dict containing response chunks and metadata
        """
        # Validate API configuration
        if not self.api_key or self.api_key == "dummy_key":
            logger.info("Using dummy API key - returning mock streaming response for testing")
            mock_text = f"This is a mock streaming response for testing. You said: '{message}'. Please set a real DeepSeek API key for actual functionality."
            words = mock_text.split()
            chunk_count = 0
            for i, word in enumerate(words):
                chunk_count += 1
                chunk_start_time = time.time()
                
                yield {
                    "text": word + (" " if i < len(words) - 1 else ""),
                    "tokens_used": None,
                    "model": settings.llm_model,
                    "finish_reason": None if i < len(words) - 1 else "stop",
                    "chunk_number": chunk_count,
                    "chunk_start_time": chunk_start_time,
                    "chunk_delay": settings.streaming_chunk_delay  # Use configurable delay
                }
                
                # Add delay for smooth streaming
                await asyncio.sleep(settings.streaming_chunk_delay)
            return
            
        if not self.api_url:
            logger.error("LLM API URL not configured")
            yield {
                "text": "Error: LLM API URL not configured",
                "tokens_used": None,
                "model": settings.llm_model,
                "finish_reason": "error",
                "chunk_number": 1,
                "chunk_start_time": time.time(),
                "chunk_delay": settings.streaming_chunk_delay
            }
            return
            
        start_time = time.time()
        chunk_count = 0
        
        # Prepare messages for the API (optimized)
        messages = []
        
        # Add default system prompt if no system message exists in context
        has_system_message = context and any(msg.get("role") == "system" for msg in context)
        if not has_system_message:
            messages.append({
                "role": "system",
                "content": "You are a helpful, knowledgeable, and friendly AI assistant. Provide accurate, informative, and engaging responses."
            })
        
        if context:
            messages.extend(context)
        
        messages.append({"role": "user", "content": message})
        
        payload = {
            "model": settings.llm_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": True
        }
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        for attempt in range(self.max_retries):
            try:
                client = await self._get_client()
                response = await client.post(
                    self.api_url,
                    json=payload,
                    headers=headers
                )
                
                response.raise_for_status()
                
                async for line in response.aiter_lines():
                        if line.strip() == "":
                            continue
                        
                        # Remove "data: " prefix if present
                        if line.startswith("data: "):
                            line = line[6:]
                        
                        # Handle [DONE] message
                        if line.strip() == "[DONE]":
                            chunk_count += 1
                            yield {
                                "text": "",
                                "tokens_used": None,
                                "model": settings.llm_model,
                                "finish_reason": "stop",
                                "chunk_number": chunk_count,
                                "chunk_start_time": time.time(),
                                "chunk_delay": settings.streaming_chunk_delay
                            }
                            return
                        
                        try:
                            data = json.loads(line)
                            
                            # Validate data structure
                            if not isinstance(data, dict):
                                continue
                            
                            if "choices" in data and len(data["choices"]) > 0:
                                choice = data["choices"][0]
                                if choice is None:
                                    continue
                                    
                                delta = choice.get("delta", {})
                                if delta is None:
                                    delta = {}
                                
                                if "content" in delta and delta["content"] is not None:
                                    chunk_count += 1
                                    chunk_start_time = time.time()
                                    
                                    yield {
                                        "text": delta["content"],
                                        "tokens_used": None,
                                        "model": data.get("model"),
                                        "finish_reason": choice.get("finish_reason"),
                                        "chunk_number": chunk_count,
                                        "chunk_start_time": chunk_start_time,
                                        "chunk_delay": settings.streaming_chunk_delay
                                    }
                                    
                                    # Add delay for smooth streaming
                                    await asyncio.sleep(settings.streaming_chunk_delay)
                                
                                # If this is the final chunk, include token usage
                                if choice.get("finish_reason") == "stop":
                                    response_time_ms = int((time.time() - start_time) * 1000)
                                    tokens_used = None
                                    if "usage" in data and data["usage"] is not None:
                                        tokens_used = data["usage"].get("total_tokens")
                                    
                                    chunk_count += 1
                                    yield {
                                        "text": "",
                                        "tokens_used": tokens_used,
                                        "response_time_ms": response_time_ms,
                                        "model": data.get("model"),
                                        "finish_reason": "stop",
                                        "chunk_number": chunk_count,
                                        "chunk_start_time": time.time(),
                                        "chunk_delay": settings.streaming_chunk_delay
                                    }
                                    return
                                    
                        except json.JSONDecodeError:
                            continue
                        except Exception as e:
                            logger.error(f"Error processing stream chunk: {e}")
                            continue
                            
            except httpx.HTTPStatusError as e:
                logger.error(f"HTTP error on attempt {attempt + 1}: {e.response.status_code} - {e.response.text}")
                if e.response.status_code in [401, 403]:
                    raise ValueError("Invalid API key or insufficient permissions")
                elif e.response.status_code == 429:
                    # Rate limited, wait longer
                    await asyncio.sleep(self.retry_delay * (2 ** attempt))
                    continue
                elif attempt == self.max_retries - 1:
                    raise
                    
            except httpx.RequestError as e:
                logger.error(f"Request error on attempt {attempt + 1}: {e!r}")
                logger.error(f"Request error details: type={type(e).__name__}, args={e.args}")
                if hasattr(e, 'request'):
                    logger.error(f"Request URL: {getattr(e, 'request', None).url if getattr(e, 'request', None) else None}")
                # Add more specific error information
                if isinstance(e, httpx.ConnectError):
                    logger.error(f"Connection error: Unable to connect to {self.api_url}")
                elif isinstance(e, httpx.TimeoutException):
                    logger.error(f"Timeout error: Request timed out after {self.timeout}")
                elif isinstance(e, httpx.ConnectTimeout):
                    logger.error(f"Connection timeout: Unable to establish connection within {self.timeout.connect}")
                elif isinstance(e, httpx.ReadTimeout):
                    logger.error(f"Read timeout: Response took longer than {self.timeout.read}")
                else:
                    logger.error(f"Unknown request error type: {type(e).__name__}")
                
                # For title generation, we can be more lenient with timeouts
                if "title" in message.lower() or "generate" in message.lower():
                    logger.warning(f"Title generation request timed out, using fallback")
                    if attempt == self.max_retries - 1:
                        # Yield a fallback response for title generation
                        yield {
                            "text": "New Chat",
                            "tokens_used": 0,
                            "response_time_ms": 0,
                            "model": settings.llm_model,
                            "finish_reason": "timeout"
                        }
                        return
                
                if attempt == self.max_retries - 1:
                    raise
            
            # Wait before retry
            if attempt < self.max_retries - 1:
                await asyncio.sleep(self.retry_delay * (2 ** attempt))
        
        raise Exception("Failed to generate streaming response after all retries")
    
    async def health_check(self) -> bool:
        """Check if the DeepSeek API is accessible."""
        # If using dummy key for testing, return True
        if self.api_key == "dummy_key":
            logger.info("Using dummy API key for testing - health check passed")
            return True
            
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(5.0)) as client:
                response = await client.get(
                    self.api_url.replace("/chat/completions", "/models"),
                    headers={"Authorization": f"Bearer {self.api_key}"}
                )
                return response.status_code == 200
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return False


# Global client instance
llm_client = DeepSeekClient() 