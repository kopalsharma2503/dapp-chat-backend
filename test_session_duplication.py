#!/usr/bin/env python3
"""
Test script to check for duplicate session creation
"""

import asyncio
import httpx
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Configuration
API_BASE_URL = "http://localhost:8000"
JWT_TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIzMDE4ODk5Yy0wYTRlLTRjNjQtYTg3YS1mZjBiMGZiMDAzYTQiLCJpYXQiOjE1MTYyMzkwMjIsImV4cCI6MTc1MjEyNzg1NCwiaHR0cHM6Ly9oYXN1cmEuaW8vand0L2NsYWltcyI6eyJ4LWhhc3VyYS1hbGxvd2VkLXJvbGVzIjpbInVzZXIiXSwieC1oYXN1cmEtZGVmYXVsdC1yb2xlIjoidXNlciIsIngtaGFzdXJhLXVzZXItaWQiOiIzMDE4ODk5Yy0wYTRlLTRjNjQtYTg3YS1mZjBiMGZiMDAzYTQifX0.gQPSkm-6J_iV9WhU4SyPVDAfScvqubF7gSz1eIbk2T8"

AUTH_HEADERS = {
    "Authorization": f"Bearer {JWT_TOKEN}",
    "Content-Type": "application/json"
}

async def get_all_sessions(client: httpx.AsyncClient):
    """Get all sessions by paginating through results"""
    all_sessions = []
    offset = 0
    limit = 100  # Use max limit
    
    while True:
        try:
            response = await client.get(
                f"{API_BASE_URL}/api/v1/history/sessions?limit={limit}&offset={offset}",
                headers=AUTH_HEADERS
            )
            if response.status_code == 200:
                sessions = response.json()
                if not sessions:
                    break
                all_sessions.extend(sessions)
                offset += limit
                if len(sessions) < limit:
                    break
            else:
                logger.error(f"❌ Failed to get sessions: {response.status_code}")
                break
        except Exception as e:
            logger.error(f"❌ Error getting sessions: {e}")
            break
    
    return all_sessions

async def test_session_creation():
    """Test session creation and check for duplicates"""
    logger.info("🔍 Testing session creation for duplicates...")
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        # Get initial session count (all sessions)
        try:
            initial_sessions = await get_all_sessions(client)
            logger.info(f"📊 Initial session count: {len(initial_sessions)}")
            
            # Show some recent sessions
            logger.info("📋 Recent sessions before test:")
            for session in initial_sessions[:5]:
                logger.info(f"   - {session['id'][:8]}... - {session['title']} ({session['message_count']} messages)")
                
        except Exception as e:
            logger.error(f"❌ Error getting initial sessions: {e}")
            return
        
        # Create multiple sessions
        created_sessions = []
        for i in range(3):
            try:
                session_data = {
                    "title": f"Duplicate Test Session {i+1} - {datetime.now().strftime('%H:%M:%S')}",
                    "metadata": {"test": True, "iteration": i+1}
                }
                response = await client.post(
                    f"{API_BASE_URL}/api/v1/history/sessions",
                    headers=AUTH_HEADERS,
                    json=session_data
                )
                if response.status_code == 200:
                    session = response.json()
                    created_sessions.append(session)
                    logger.info(f"✅ Created session {i+1}: {session['id']} - {session['title']}")
                else:
                    logger.error(f"❌ Failed to create session {i+1}: {response.status_code} - {response.text}")
            except Exception as e:
                logger.error(f"❌ Error creating session {i+1}: {e}")
        
        # Wait a moment for any background operations
        await asyncio.sleep(2)
        
        # Get final session count (all sessions)
        try:
            final_sessions = await get_all_sessions(client)
            logger.info(f"📊 Final session count: {len(final_sessions)}")
            
            # Check for duplicates
            session_ids = [session['id'] for session in final_sessions]
            unique_ids = set(session_ids)
            
            if len(session_ids) != len(unique_ids):
                logger.error(f"❌ DUPLICATE SESSIONS DETECTED!")
                logger.error(f"   Total sessions: {len(session_ids)}")
                logger.error(f"   Unique sessions: {len(unique_ids)}")
                
                # Find duplicates
                from collections import Counter
                duplicates = [id for id, count in Counter(session_ids).items() if count > 1]
                logger.error(f"   Duplicate IDs: {duplicates}")
            else:
                logger.info("✅ No duplicate sessions detected")
            
            # Check if we created the expected number of new sessions
            expected_new = len(initial_sessions) + len(created_sessions)
            if len(final_sessions) == expected_new:
                logger.info(f"✅ Expected session count: {expected_new}, Actual: {len(final_sessions)}")
            else:
                logger.warning(f"⚠️  Unexpected session count: Expected {expected_new}, Actual {len(final_sessions)}")
            
            # Show recent sessions
            logger.info("📋 Recent sessions after test:")
            for session in final_sessions[:5]:
                logger.info(f"   - {session['id'][:8]}... - {session['title']} ({session['message_count']} messages)")
            
            # Check if our created sessions are in the list
            created_ids = [session['id'] for session in created_sessions]
            found_created = [session for session in final_sessions if session['id'] in created_ids]
            logger.info(f"📋 Found {len(found_created)} of {len(created_sessions)} created sessions in final list")
            
            # Check for any sessions with our test titles
            test_sessions = [session for session in final_sessions if "Duplicate Test Session" in session['title']]
            logger.info(f"📋 Found {len(test_sessions)} sessions with test titles")
            for session in test_sessions:
                logger.info(f"   - {session['id'][:8]}... - {session['title']}")
                
        except Exception as e:
            logger.error(f"❌ Error getting final sessions: {e}")

async def test_chat_session_creation():
    """Test session creation through chat endpoint"""
    logger.info("💬 Testing session creation through chat endpoint...")
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        # Get initial session count (all sessions)
        try:
            initial_sessions = await get_all_sessions(client)
            logger.info(f"📊 Initial session count: {len(initial_sessions)}")
        except Exception as e:
            logger.error(f"❌ Error getting initial sessions: {e}")
            return
        
        # Send chat messages (should create sessions)
        chat_session_ids = []
        for i in range(2):
            try:
                chat_data = {
                    "message": f"Test message {i+1} - {datetime.now().strftime('%H:%M:%S')}",
                    "web_search": False
                }
                response = await client.post(
                    f"{API_BASE_URL}/api/v1/chat/",
                    headers=AUTH_HEADERS,
                    json=chat_data
                )
                if response.status_code == 200:
                    chat_response = response.json()
                    chat_session_ids.append(chat_response['session_id'])
                    logger.info(f"✅ Chat {i+1} response: Session {chat_response['session_id']}")
                else:
                    logger.error(f"❌ Chat {i+1} failed: {response.status_code} - {response.text}")
            except Exception as e:
                logger.error(f"❌ Error in chat {i+1}: {e}")
        
        # Wait a moment for background operations
        await asyncio.sleep(2)
        
        # Get final session count (all sessions)
        try:
            final_sessions = await get_all_sessions(client)
            logger.info(f"📊 Final session count: {len(final_sessions)}")
            
            # Check for duplicates
            session_ids = [session['id'] for session in final_sessions]
            unique_ids = set(session_ids)
            
            if len(session_ids) != len(unique_ids):
                logger.error(f"❌ DUPLICATE SESSIONS DETECTED in chat test!")
                logger.error(f"   Total sessions: {len(session_ids)}")
                logger.error(f"   Unique sessions: {len(unique_ids)}")
            else:
                logger.info("✅ No duplicate sessions detected in chat test")
            
            # Check if our chat sessions are in the list
            found_chat_sessions = [session for session in final_sessions if session['id'] in chat_session_ids]
            logger.info(f"📋 Found {len(found_chat_sessions)} of {len(chat_session_ids)} chat sessions in final list")
            
            # Show recent sessions
            logger.info("📋 Recent sessions from chat test:")
            for session in final_sessions[:5]:
                logger.info(f"   - {session['id'][:8]}... - {session['title']} ({session['message_count']} messages)")
                
        except Exception as e:
            logger.error(f"❌ Error getting final sessions: {e}")

async def main():
    """Run all tests"""
    logger.info("🚀 Starting session duplication tests...")
    
    await test_session_creation()
    logger.info("\n" + "="*50 + "\n")
    await test_chat_session_creation()
    
    logger.info("🏁 Session duplication tests completed!")

if __name__ == "__main__":
    asyncio.run(main()) 