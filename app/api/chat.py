import uuid
import logging
import json
import asyncio
from typing import List, Dict, Any, Optional
from datetime import datetime
from fastapi import APIRouter, HTTPException, BackgroundTasks, Depends
from fastapi.responses import StreamingResponse
from app.schemas.chat import ChatRequest, ChatResponse, ChatMessage, ChatStreamChunk
from app.services.llm_client import llm_client
from app.services.tool_executor import tool_executor
from app.services.web_search import web_search_service
from app.cache.redis_client import cache_message, fetch_messages, cache_session, fetch_session
from app.db.database import get_db
from app.db.models import chat_sessions, chat_messages
from app.auth.jwt_auth import get_current_user_id
from databases import Database
import time

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/chat", tags=["chat"])


async def persist_message(
    db: Database,
    session_id: str,
    sender: str,
    message: str,
    tool_used: str = None,
    tokens_used: int = None,
    response_time_ms: int = None
):
    """Persist message to database in background."""
    start_time = time.time()
    
    try:
        query = chat_messages.insert().values(
            id=str(uuid.uuid4()),
            session_id=session_id,
            sender=sender,
            message=message,
            tool_used=tool_used,
            metadata={
                "tokens_used": tokens_used,
                "response_time_ms": response_time_ms
            }
        )
        await db.execute(query)
        total_time = time.time() - start_time
        logger.info(f"Persisted {sender} message for session {session_id} in {total_time:.3f}s")
    except Exception as e:
        total_time = time.time() - start_time
        logger.error(f"Failed to persist message after {total_time:.3f}s: {e}")


async def create_or_get_session(
    db: Database,
    user_id: str,
    session_id: str = None,
    title: str = None
) -> str:
    """Create a new session or get existing one."""
    start_time = time.time()
    
    try:
        if session_id:
            # Check if session exists
            query_start = time.time()
            query = chat_sessions.select().where(chat_sessions.c.id == session_id)
            result = await db.fetch_one(query)
            query_time = time.time() - query_start
            logger.info(f"Session lookup took {query_time:.3f}s")
            if result:
                return str(result["id"])
        
        # Create new session
        create_start = time.time()
        new_session_id = str(uuid.uuid4())
        default_title = title or "New Chat"
        query = chat_sessions.insert().values(
            id=new_session_id,
            user_id=user_id,
            title=default_title
        )
        await db.execute(query)
        create_time = time.time() - create_start
        logger.info(f"Session creation DB operation took {create_time:.3f}s")
        
        # Cache session data
        cache_start = time.time()
        session_data = {
            "id": new_session_id,
            "user_id": user_id,
            "title": default_title,
            "created_at": str(datetime.now())
        }
        await cache_session(new_session_id, session_data)
        cache_time = time.time() - cache_start
        logger.info(f"Session caching took {cache_time:.3f}s")
        
        total_time = time.time() - start_time
        logger.info(f"Total create_or_get_session took {total_time:.3f}s")
        return new_session_id
        
    except Exception as e:
        total_time = time.time() - start_time
        logger.error(f"create_or_get_session failed after {total_time:.3f}s: {e}")
        raise


async def perform_web_search(query: str, research_mode: bool = False) -> List[Dict[str, Any]]:
    """Perform web search using Tavily SDK for both limited and deep research modes."""
    try:
        if research_mode:
            # Deep research: advanced search + extraction
            return await web_search_service.deep_research(query, max_results=10)
        else:
            # Limited mode: basic search
            return await web_search_service.search(query, max_results=5, search_depth="basic", include_answer=True)
    except Exception as e:
        logger.error(f"Web search failed: {e}")
        return []


async def generate_enhanced_prompt(user_message: str, web_search_results: List[Dict[str, Any]], research_mode: bool = False) -> str:
    """
    Generate an enhanced prompt for the LLM based on Tavily web search results.
    """
    if not web_search_results:
        return user_message

    search_context = "Based on Tavily web research:\n\n"
    ai_answers = [r for r in web_search_results if r.get("is_ai_answer")]
    regular_results = [r for r in web_search_results if not r.get("is_ai_answer")]

    if ai_answers:
        search_context += "**AI-Generated Summary:**\n"
        for answer in ai_answers:
            search_context += f"{answer.get('snippet', 'No answer')}\n\n"

    if regular_results:
        search_context += "**Detailed Research Results:**\n"
        for i, result in enumerate(regular_results, 1):
            search_context += f"{i}. {result.get('title', 'No title')}\n"
            search_context += f"   {result.get('snippet', result.get('content', 'No snippet'))}\n"
            search_context += f"   Source: {result.get('url', 'No URL')}\n"
            if result.get("text"):
                preview = result["text"][:500] + "..." if len(result["text"]) > 500 else result["text"]
                search_context += f"   Extracted Content Preview: {preview}\n"
            search_context += "\n"

    if research_mode:
        enhanced_prompt = f"""
{search_context}

Please provide a comprehensive, well-structured analysis of the following question/topic:

**Question:** {user_message}

**Instructions for Response:**
- Use the research information above to provide current, accurate information
- Structure your response with clear sections and headings
- Include multiple perspectives and viewpoints
- Provide specific examples and evidence from the research
- Consider implications, challenges, and future outlook
- Format your response professionally with bullet points, numbered lists, and clear organization
- Be thorough and detailed in your analysis
- Include relevant statistics, expert opinions, and recent developments
- If AI-generated summaries are provided, use them as a starting point but expand with detailed analysis
- Cross-reference information from multiple sources when possible
"""
    else:
        enhanced_prompt = f"""
{search_context}

Please answer the following question using the current information provided above:

**Question:** {user_message}

Provide a clear, accurate response based on the research information. If an AI-generated summary is available, use it as a foundation for your response.
"""
    return enhanced_prompt


async def stream_chat_response(
    request: ChatRequest,
    session_id: str,
    enhanced_context: List[Dict[str, str]],
    tool_used: str,
    research_mode: bool,
    web_search_results: List[Dict[str, Any]]
):
    """Stream chat response chunks."""
    full_response = ""
    tokens_used = None
    response_time_ms = None
    model = None
    
    try:
        async for chunk in llm_client.generate_stream(
            message=request.message,
            context=enhanced_context if enhanced_context else None
        ):
            # Handle case where chunk might be None
            if chunk is None:
                logger.warning("Received None chunk from LLM client, skipping")
                continue
                
            # Ensure chunk is a dictionary
            if not isinstance(chunk, dict):
                logger.warning(f"Received non-dict chunk from LLM client: {type(chunk)}, skipping")
                continue
                
            full_response += chunk.get("text", "")
            
            # Update metadata from final chunk
            if chunk.get("finish_reason") == "stop":
                tokens_used = chunk.get("tokens_used")
                response_time_ms = chunk.get("response_time_ms")
                model = chunk.get("model")
            
            # Yield chunk for streaming
            yield ChatStreamChunk(
                text=chunk.get("text", ""),
                session_id=session_id,
                tool_used=tool_used,
                tokens_used=tokens_used,
                response_time_ms=response_time_ms,
                model=model,
                finish_reason=chunk.get("finish_reason"),
                metadata={
                    "web_search_performed": bool(web_search_results),
                    "web_search_results_count": len(web_search_results),
                    "research_mode": research_mode,
                    "search_queries_count": len(web_search_results) // 3 if research_mode else len(web_search_results)
                } if (research_mode or request.max_web_searches) else None
            ).model_dump_json() + "\n"
            
    except Exception as e:
        logger.error(f"Streaming error: {e}")
        # Yield error chunk
        error_chunk = ChatStreamChunk(
            text="",
            session_id=session_id,
            finish_reason="error",
            metadata={"error": str(e)}
        )
        yield error_chunk.model_dump_json() + "\n"
        return
    
    # Cache and persist the complete response in background
    if full_response:
        bot_message = {
            "id": str(uuid.uuid4()),
            "session_id": session_id,
            "sender": "bot",
            "message": full_response,
            "timestamp": str(datetime.now()),
            "tokens_used": tokens_used,
            "response_time_ms": response_time_ms,
            "tool_used": tool_used
        }
        await cache_message(session_id, bot_message)


@router.post("/", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    background_tasks: BackgroundTasks,
    db: Database = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """
    Main chat endpoint that handles user messages and returns AI responses.
    Supports two web search modes:
    - Limited mode (web_search: false): Up to 3 searches for basic information
    - Deep research mode (web_search: true): Up to 10 searches with extended thinking
    
    If stream=true, redirects to streaming endpoint.
    """
    # If streaming is requested, redirect to streaming endpoint
    if request.stream:
        return await chat_stream(request, background_tasks, db, user_id)
    
    try:
        # Create or get session
        session_id = await create_or_get_session(
            db, user_id, request.session_id
        )
        
        # Cache user message
        user_message = {
            "id": str(uuid.uuid4()),
            "session_id": session_id,
            "sender": "user",
            "message": request.message,
            "timestamp": str(datetime.now())
        }
        await cache_message(session_id, user_message)
        
        # Persist user message in background
        background_tasks.add_task(
            persist_message, db, session_id, "user", request.message
        )
        
        # Get conversation context from cache
        cached_messages = await fetch_messages(session_id)
        context = []
        for msg in cached_messages[-10:]:  # Last 10 messages for context
            if msg["sender"] in ["user", "bot"]:
                # Map "bot" to "assistant" for LLM API compatibility
                role = "assistant" if msg["sender"] == "bot" else msg["sender"]
                context.append({
                    "role": role,
                    "content": msg["message"]
                })
        
        # Perform web search based on mode
        web_search_results = []
        tool_used = None
        research_mode = request.web_search
        
        if research_mode or request.max_web_searches:
            # Determine search mode and limits
            if research_mode:
                # Deep research mode: comprehensive research
                logger.info("Deep research mode enabled - performing comprehensive web search")
                try:
                    web_search_results = await perform_web_search(request.message, research_mode=True)
                    logger.info(f"Web search completed with {len(web_search_results)} results")
                    tool_used = "deep_research" if web_search_results else None
                except Exception as e:
                    logger.error(f"Web search failed: {e}", exc_info=True)
                    web_search_results = []
                    tool_used = None
            else:
                # Limited mode: basic search (up to 3)
                max_searches = min(request.max_web_searches or 3, 3)
                logger.info(f"Limited web search mode - up to {max_searches} searches")
                try:
                    web_search_results = await perform_web_search(request.message, research_mode=False)
                    logger.info(f"Web search completed with {len(web_search_results)} results")
                    tool_used = "web_search" if web_search_results else None
                except Exception as e:
                    logger.error(f"Web search failed: {e}", exc_info=True)
                    web_search_results = []
                    tool_used = None
        
        # Prepare enhanced context with web search results
        enhanced_context = context.copy()
        
        if web_search_results:
            # Generate enhanced prompt based on research mode
            enhanced_prompt = await generate_enhanced_prompt(
                request.message, 
                web_search_results, 
                research_mode
            )
            
            # Add enhanced prompt as system context
            enhanced_context.append({
                "role": "system",
                "content": enhanced_prompt
            })
        
        # Generate AI response
        llm_response = await llm_client.generate(
            message=request.message,
            context=enhanced_context if enhanced_context else None
        )
        
        # Cache bot response
        bot_message = {
            "id": str(uuid.uuid4()),
            "session_id": session_id,
            "sender": "bot",
            "message": llm_response["text"],
            "timestamp": str(datetime.now()),
            "tokens_used": llm_response.get("tokens_used"),
            "response_time_ms": llm_response.get("response_time_ms"),
            "tool_used": tool_used
        }
        await cache_message(session_id, bot_message)
        
        # Persist bot message in background
        background_tasks.add_task(
            persist_message,
            db,
            session_id,
            "bot",
            llm_response["text"],
            tool_used,
            llm_response.get("tokens_used"),
            llm_response.get("response_time_ms")
        )
        
        # Check and update session title in background
        background_tasks.add_task(
            check_and_update_session_title,
            db,
            session_id
        )
        
        return ChatResponse(
            session_id=session_id,
            message=llm_response["text"],
            tool_used=tool_used,
            tokens_used=llm_response.get("tokens_used"),
            response_time_ms=llm_response.get("response_time_ms"),
            metadata={
                "web_search_performed": bool(web_search_results),
                "web_search_results_count": len(web_search_results),
                "research_mode": research_mode,
                "search_queries_count": len(web_search_results) // 3 if research_mode else len(web_search_results)
            } if (research_mode or request.max_web_searches) else None
        )
        
    except Exception as e:
        logger.error(f"Chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/stream")
async def chat_stream(
    request: ChatRequest,
    background_tasks: BackgroundTasks,
    db: Database = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """
    Optimized streaming chat endpoint that starts streaming immediately and performs web search in background if needed.
    """
    try:
        # Start streaming immediately with minimal setup
        session_id = str(uuid.uuid4())  # Generate temporary session ID
        
        # Perform all heavy operations in background
        background_tasks.add_task(
            _setup_session_and_context,
            db, user_id, request.session_id, session_id, request.message
        )
        
        # Add background task to handle bot response after streaming
        background_tasks.add_task(
            _handle_streaming_completion,
            db, session_id
        )
        
        # Return streaming response immediately with basic context
        return StreamingResponse(
            _stream_fast_response(request, session_id),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no"
            }
        )
        
    except Exception as e:
        logger.error(f"Streaming chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def _setup_session_and_context(
    db: Database,
    user_id: str,
    original_session_id: Optional[str],
    temp_session_id: str,
    message: str,
    bot_response: str = None,
    tokens_used: int = None,
    response_time_ms: int = None
):
    """Background task to setup session and context."""
    start_time = time.time()
    
    try:
        logger.info(f"Starting background session setup for temp_session_id {temp_session_id}")
        
        # Create or get session
        session_start = time.time()
        session_id = await create_or_get_session(db, user_id, original_session_id)
        session_time = time.time() - session_start
        logger.info(f"Session creation took {session_time:.3f}s for session {session_id}")
        
        # Cache user message
        cache_start = time.time()
        user_message = {
            "id": str(uuid.uuid4()),
            "session_id": session_id,
            "sender": "user",
            "message": message,
            "timestamp": str(datetime.now())
        }
        await cache_message(session_id, user_message)
        cache_time = time.time() - cache_start
        logger.info(f"Message caching took {cache_time:.3f}s")
        
        # Persist user message
        persist_start = time.time()
        await persist_message(db, session_id, "user", message)
        persist_time = time.time() - persist_start
        logger.info(f"Message persistence took {persist_time:.3f}s")
        
        # Persist bot message if provided
        if bot_response:
            persist_bot_start = time.time()
            await persist_message(
                db, session_id, "bot", bot_response, 
                None, tokens_used, response_time_ms
            )
            persist_bot_time = time.time() - persist_bot_start
            logger.info(f"Bot message persistence took {persist_bot_time:.3f}s")
        
        # Check and update session title in background
        title_start = time.time()
        await check_and_update_session_title(db, session_id)
        title_time = time.time() - title_start
        logger.info(f"Title check took {title_time:.3f}s")
        
        total_time = time.time() - start_time
        logger.info(f"Background session setup completed for session {session_id} in {total_time:.3f}s total")
        
    except Exception as e:
        total_time = time.time() - start_time
        logger.error(f"Background session setup failed after {total_time:.3f}s: {e}")


async def _handle_streaming_completion(
    db: Database,
    session_id: str
):
    """Background task to handle streaming completion and title updates."""
    try:
        # Wait a moment for streaming to complete and cache to be populated
        await asyncio.sleep(1)
        
        # Get cached messages to find the bot response
        cached_messages = await fetch_messages(session_id)
        bot_messages = [msg for msg in cached_messages if msg["sender"] == "bot"]
        
        if bot_messages:
            latest_bot = bot_messages[-1]
            
            # Persist the bot message
            await persist_message(
                db, session_id, "bot", latest_bot["message"],
                latest_bot.get("tool_used"), latest_bot.get("tokens_used"), 
                latest_bot.get("response_time_ms")
            )
            
            # Check and update session title
            await check_and_update_session_title(db, session_id)
            
            logger.info(f"Streaming completion handled for session {session_id}")
        
    except Exception as e:
        logger.error(f"Failed to handle streaming completion for session {session_id}: {e}")


async def _stream_fast_response(request: ChatRequest, session_id: str):
    """Stream response with minimal processing for maximum speed."""
    full_response = ""
    tokens_used = None
    response_time_ms = None
    model = None
    
    try:
        # Start streaming immediately with no context
        async for chunk in llm_client.generate_stream(
            message=request.message,
            context=None  # No context for maximum speed
        ):
            if chunk is None or not isinstance(chunk, dict):
                continue
                
            # Accumulate full response
            full_response += chunk.get("text", "")
            
            # Update metadata from final chunk
            if chunk.get("finish_reason") == "stop":
                tokens_used = chunk.get("tokens_used")
                response_time_ms = chunk.get("response_time_ms")
                model = chunk.get("model")
                
            # Yield chunk immediately with timing information in SSE format
            chunk_data = ChatStreamChunk(
                text=chunk.get("text", ""),
                session_id=session_id,
                tool_used=None,
                tokens_used=tokens_used,
                response_time_ms=response_time_ms,
                model=model,
                finish_reason=chunk.get("finish_reason"),
                metadata={
                    "chunk_number": chunk.get("chunk_number"),
                    "chunk_start_time": chunk.get("chunk_start_time"),
                    "chunk_delay": chunk.get("chunk_delay"),
                    "smoothness_optimized": True
                }
            ).model_dump_json()
            yield f"data: {chunk_data}\n\n"
            
        # Cache the complete response
        if full_response:
            bot_message = {
                "id": str(uuid.uuid4()),
                "session_id": session_id,
                "sender": "bot",
                "message": full_response,
                "timestamp": str(datetime.now()),
                "tokens_used": tokens_used,
                "response_time_ms": response_time_ms,
                "tool_used": None
            }
            await cache_message(session_id, bot_message)
            
    except Exception as e:
        logger.error(f"Fast streaming error: {e}")
        error_chunk = ChatStreamChunk(
            text="",
            session_id=session_id,
            finish_reason="error",
            metadata={"error": str(e)}
        )
        yield f"data: {error_chunk.model_dump_json()}\n\n"


@router.get("/history/{session_id}", response_model=List[ChatMessage])
async def get_chat_history(
    session_id: str,
    limit: int = 50,
    db: Database = Depends(get_db)
):
    """Get chat history for a session."""
    try:
        # First try to get from cache
        cached_messages = await fetch_messages(session_id, 0, limit - 1)
        
        if cached_messages:
            return [
                ChatMessage(
                    id=msg.get("id"),
                    session_id=msg.get("session_id"),
                    sender=msg["sender"],
                    message=msg["message"],
                    timestamp=msg.get("timestamp"),
                    tool_used=msg.get("tool_used"),
                    tokens_used=msg.get("tokens_used"),
                    response_time_ms=msg.get("response_time_ms")
                )
                for msg in cached_messages
            ]
        
        # If not in cache, get from database
        query = chat_messages.select().where(
            chat_messages.c.session_id == session_id
        ).order_by(chat_messages.c.timestamp).limit(limit)
        
        db_messages = await db.fetch_all(query)
        
        return [
            ChatMessage(
                id=str(msg["id"]),
                session_id=str(msg["session_id"]),
                sender=msg["sender"],
                message=msg["message"],
                timestamp=msg["timestamp"],
                tool_used=msg["tool_used"],
                tokens_used=msg["metadata"].get("tokens_used") if msg["metadata"] else None,
                response_time_ms=msg["metadata"].get("response_time_ms") if msg["metadata"] else None
            )
            for msg in db_messages
        ]
        
    except Exception as e:
        logger.error(f"Error getting chat history: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/history/{session_id}")
async def delete_chat_history(
    session_id: str,
    background_tasks: BackgroundTasks,
    db: Database = Depends(get_db)
):
    """Delete chat history for a session."""
    try:
        # Delete from cache
        from app.cache.redis_client import delete_session_cache
        await delete_session_cache(session_id)
        
        # Delete from database in background
        async def delete_from_db():
            try:
                await db.execute(
                    chat_messages.delete().where(chat_messages.c.session_id == session_id)
                )
                await db.execute(
                    chat_sessions.delete().where(chat_sessions.c.id == session_id)
                )
                logger.info(f"Deleted session {session_id} from database")
            except Exception as e:
                logger.error(f"Failed to delete session from database: {e}")
        
        background_tasks.add_task(delete_from_db)
        
        return {"message": "Chat history deleted successfully"}
        
    except Exception as e:
        logger.error(f"Error deleting chat history: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def generate_session_title(
    db: Database,
    session_id: str,
    messages: List[Dict[str, Any]]
) -> str:
    """
    Generate a suitable title for a chat session based on the conversation.
    This is optimized to use minimal tokens and run in background.
    """
    try:
        # Extract user messages (first 3 messages for context)
        user_messages = [msg["message"] for msg in messages if msg["sender"] == "user"][:3]
        
        if not user_messages:
            return "New Chat"
        
        # Create a more specific prompt to avoid LLM echoing
        first_message = user_messages[0]
        if len(user_messages) > 1:
            second_message = user_messages[1]
            context = f"First message: {first_message[:100]}\nSecond message: {second_message[:100]}"
        else:
            context = f"Message: {first_message[:150]}"
        
        title_prompt = f"""Based on this conversation, create a short descriptive title (max 40 characters):

{context}

Respond with ONLY the title, no quotes or explanations."""
        
        # Use LLM to generate title with minimal tokens and timeout handling
        try:
            response = await asyncio.wait_for(
                llm_client.generate(
                    message=title_prompt,
                    temperature=0.1,  # Lower temperature for more consistent titles
                    max_tokens=15  # Very short response for title
                ),
                timeout=10.0  # 10 second timeout for title generation
            )
            
            title = response.get("text", "").strip()
            
        except asyncio.TimeoutError:
            logger.warning(f"Title generation timed out for session {session_id}, using fallback")
            title = ""
        except Exception as e:
            logger.error(f"Title generation failed for session {session_id}: {e}")
            title = ""
        
        # Enhanced title cleaning
        if title:
            # Remove quotes if present
            title = title.strip('"\'')
            # Remove common prefixes that LLM might add
            prefixes_to_remove = [
                "title:", "title", "conversation:", "conversation", 
                "chat:", "chat", "based on", "generate", "here's",
                "the title is:", "the title:", "title is:"
            ]
            for prefix in prefixes_to_remove:
                if title.lower().startswith(prefix.lower()):
                    title = title[len(prefix):].strip()
            
            # Remove any remaining prompt-like text
            if ":" in title:
                parts = title.split(":")
                if len(parts) > 1:
                    title = parts[-1].strip()
            
            # Limit to 40 characters and clean up
            title = title[:40].strip()
            
            # Ensure it's not empty and not generic
            if title and len(title) > 3:
                title_lower = title.lower()
                generic_terms = ["new chat", "title", "conversation", "chat", "message", "user", "first", "second"]
                if not any(term in title_lower for term in generic_terms):
                    # Check if it looks like a proper title (not just the prompt)
                    if not any(title_lower.startswith(p) for p in ["based on", "generate", "here's", "the title"]):
                        return title
        
        # Fallback: create a simple title from the first message
        if user_messages:
            first_msg = user_messages[0][:30].strip()
            if first_msg:
                return f"{first_msg}..."
        
        return "New Chat"
        
    except Exception as e:
        logger.error(f"Failed to generate title for session {session_id}: {e}")
        return "New Chat"


async def check_and_update_session_title(
    db: Database,
    session_id: str
):
    """
    Check if session has 2-3 messages and update title if needed.
    This runs in background to avoid blocking the main response.
    """
    try:
        logger.info(f"Checking title update for session {session_id}")
        
        # Get message count for this session
        count_query = chat_messages.select().where(chat_messages.c.session_id == session_id)
        messages = await db.fetch_all(count_query)
        
        logger.info(f"Session {session_id} has {len(messages)} messages")
        
        # Only generate title if we have 2-3 messages and title is still "New Chat"
        if 2 <= len(messages) <= 3:
            # Check current title
            session_query = chat_sessions.select().where(chat_sessions.c.id == session_id)
            session = await db.fetch_one(session_query)
            
            if session:
                current_title = session["title"]
                logger.info(f"Session {session_id} current title: '{current_title}'")
                
                if not current_title or current_title == "New Chat":
                    logger.info(f"Generating new title for session {session_id}")
                    
                    # Generate new title
                    new_title = await generate_session_title(db, session_id, messages)
                    
                    logger.info(f"Generated title for session {session_id}: '{new_title}'")
                    
                    # Only update if we got a meaningful title
                    if new_title and new_title != "New Chat":
                        # Update session title
                        update_query = chat_sessions.update().where(
                            chat_sessions.c.id == session_id
                        ).values(title=new_title)
                        await db.execute(update_query)
                        
                        logger.info(f"Updated session {session_id} title to: '{new_title}'")
                    else:
                        logger.info(f"Generated title '{new_title}' is not meaningful, keeping current title")
                else:
                    logger.info(f"Session {session_id} already has a meaningful title: '{current_title}'")
            else:
                logger.warning(f"Session {session_id} not found in database")
        else:
            logger.info(f"Session {session_id} has {len(messages)} messages, not in title generation range (2-3)")
                
    except Exception as e:
        logger.error(f"Failed to check/update session title for {session_id}: {e}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}") 