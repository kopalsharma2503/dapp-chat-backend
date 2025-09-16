import logging
from typing import List
from fastapi import APIRouter, HTTPException, Depends, Query
from app.schemas.chat import SessionResponse, CreateSessionRequest
from app.db.database import get_db
from app.db.models import chat_sessions, chat_messages
from app.auth.jwt_auth import get_current_user_id
from databases import Database

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/history", tags=["history"])


@router.get("/sessions", response_model=List[SessionResponse])
async def get_user_sessions(
    limit: int = Query(default=20, le=100),
    offset: int = Query(default=0, ge=0),
    db: Database = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """Get all chat sessions for a user."""
    try:
        # Get sessions with message count
        query = """
        SELECT 
            cs.id,
            cs.user_id,
            cs.title,
            cs.created_at,
            cs.last_activity,
            COUNT(cm.id) as message_count
        FROM chat_sessions cs
        LEFT JOIN chat_messages cm ON cs.id = cm.session_id
        WHERE cs.user_id = :user_id
        GROUP BY cs.id, cs.user_id, cs.title, cs.created_at, cs.last_activity
        ORDER BY cs.last_activity DESC
        LIMIT :limit OFFSET :offset
        """
        
        sessions = await db.fetch_all(
            query,
            {"user_id": user_id, "limit": limit, "offset": offset}
        )
        
        return [
            SessionResponse(
                id=str(session["id"]),
                user_id=session["user_id"],
                title=session["title"],
                created_at=session["created_at"],
                last_activity=session["last_activity"],
                message_count=session["message_count"]
            )
            for session in sessions
        ]
        
    except Exception as e:
        logger.error(f"Error getting user sessions: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/sessions", response_model=SessionResponse)
async def create_session(
    request: CreateSessionRequest,
    db: Database = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """Create a new chat session."""
    try:
        import uuid
        session_id = str(uuid.uuid4())
        
        query = chat_sessions.insert().values(
            id=session_id,
            user_id=user_id,
            title=request.title or "New Chat",
            metadata=request.metadata
        )
        await db.execute(query)
        # Fetch the created session to get correct timestamps
        fetch_query = chat_sessions.select().where(chat_sessions.c.id == session_id)
        session = await db.fetch_one(fetch_query)
        return SessionResponse(
            id=session_id,
            user_id=user_id,
            title=session["title"],
            created_at=session["created_at"],
            last_activity=session["last_activity"],
            message_count=0
        )
    except Exception as e:
        logger.error(f"Error creating session: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions/{session_id}", response_model=SessionResponse)
async def get_session(
    session_id: str,
    db: Database = Depends(get_db)
):
    """Get a specific chat session."""
    try:
        query = """
        SELECT 
            cs.id,
            cs.user_id,
            cs.title,
            cs.created_at,
            cs.last_activity,
            COUNT(cm.id) as message_count
        FROM chat_sessions cs
        LEFT JOIN chat_messages cm ON cs.id = cm.session_id
        WHERE cs.id = :session_id
        GROUP BY cs.id, cs.user_id, cs.title, cs.created_at, cs.last_activity
        """
        
        session = await db.fetch_one(query, {"session_id": session_id})
        
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        return SessionResponse(
            id=str(session["id"]),
            user_id=session["user_id"],
            title=session["title"],
            created_at=session["created_at"],
            last_activity=session["last_activity"],
            message_count=session["message_count"]
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting session: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/sessions/{session_id}")
async def update_session(
    session_id: str,
    title: str = None,
    metadata: dict = None,
    db: Database = Depends(get_db)
):
    """Update a chat session."""
    try:
        # Check if session exists
        query = chat_sessions.select().where(chat_sessions.c.id == session_id)
        session = await db.fetch_one(query)
        
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Update session
        update_data = {}
        if title is not None:
            update_data["title"] = title
        if metadata is not None:
            update_data["metadata"] = metadata
        
        if update_data:
            query = chat_sessions.update().where(
                chat_sessions.c.id == session_id
            ).values(**update_data)
            await db.execute(query)
        
        return {"message": "Session updated successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating session: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/sessions/{session_id}")
async def delete_session(
    session_id: str,
    db: Database = Depends(get_db)
):
    """Delete a chat session and all its messages."""
    try:
        # Check if session exists
        query = chat_sessions.select().where(chat_sessions.c.id == session_id)
        session = await db.fetch_one(query)
        
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Delete messages first (due to foreign key constraint)
        await db.execute(
            chat_messages.delete().where(chat_messages.c.session_id == session_id)
        )
        
        # Delete session
        await db.execute(
            chat_sessions.delete().where(chat_sessions.c.id == session_id)
        )
        
        # Clear cache
        from app.cache.redis_client import delete_session_cache
        await delete_session_cache(session_id)
        
        return {"message": "Session deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting session: {e}")
        raise HTTPException(status_code=500, detail=str(e)) 