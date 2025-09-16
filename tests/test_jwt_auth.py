#!/usr/bin/env python3
"""
Test script for JWT authentication in Chat Backend API.
"""

import asyncio
import httpx
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

API_BASE_URL = "http://localhost:8000"

# Your provided JWT token
JWT_TOKEN = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiI5ZjUxYTM0Ny1mYjY4LTQzMjQtYjhmMS1jNDI1NTE4NTYxM2IiLCJpYXQiOjE3NTE0ODE4MDAsImV4cCI6MTc1MTQ4NTQwMCwiaHR0cHM6Ly9oYXN1cmEuaW8vand0L2NsYWltcyI6eyJ4LWhhc3VyYS1hbGxvd2VkLXJvbGVzIjpbInVzZXIiXSwieC1oYXN1cmEtZGVmYXVsdC1yb2xlIjoidXNlciIsIngtaGFzdXJhLXVzZXItaWQiOiI5ZjUxYTM0Ny1mYjY4LTQzMjQtYjhmMS1jNDI1NTE4NTYxM2IifX0.s0sHF71F2GuToUCy3GZt-CUEOe8KVg7LOhtIUoSa7is"

def get_auth_headers():
    """Get authorization headers with JWT token."""
    return {
        "Authorization": f"Bearer {JWT_TOKEN}",
        "Content-Type": "application/json"
    }


async def test_jwt_auth():
    logger.info("🔐 Testing JWT Authentication...")
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        # Test 1: Test without JWT token (should fail)
        logger.info("Test 1: Request without JWT token")
        try:
            response = await client.post(
                f"{API_BASE_URL}/api/v1/chat/",
                json={
                    "message": "Hello, this should fail without auth",
                    "web_search": False
                }
            )
            if response.status_code == 401:
                logger.info("✅ Correctly rejected request without JWT token")
            else:
                logger.error(f"❌ Expected 401, got {response.status_code}")
        except Exception as e:
            logger.error(f"❌ Error in test 1: {e}")
        
        # Test 2: Test with valid JWT token (should succeed)
        logger.info("\nTest 2: Request with valid JWT token")
        try:
            response = await client.post(
                f"{API_BASE_URL}/api/v1/chat/",
                headers=get_auth_headers(),
                json={
                    "message": "Hello, this should work with JWT auth!",
                    "web_search": False
                }
            )
            if response.status_code == 200:
                data = response.json()
                logger.info("✅ Successfully authenticated and got response")
                logger.info(f"   Session ID: {data.get('session_id', 'N/A')}")
                logger.info(f"   Message: {data.get('message', 'N/A')[:100]}...")
                return data.get('session_id')  # Return session ID for further tests
            else:
                logger.error(f"❌ Expected 200, got {response.status_code}: {response.text}")
                return None
        except Exception as e:
            logger.error(f"❌ Error in test 2: {e}")
            return None
        
        # Test 3: Test session creation
        logger.info("\nTest 3: Create new session with JWT")
        try:
            response = await client.post(
                f"{API_BASE_URL}/api/v1/history/sessions",
                headers=get_auth_headers(),
                json={
                    "title": "Test Session with JWT",
                    "metadata": {"test": "jwt_auth"}
                }
            )
            if response.status_code == 200:
                session_data = response.json()
                logger.info("✅ Successfully created session with JWT")
                logger.info(f"   Session ID: {session_data.get('id', 'N/A')}")
                logger.info(f"   User ID: {session_data.get('user_id', 'N/A')}")
                logger.info(f"   Title: {session_data.get('title', 'N/A')}")
            else:
                logger.error(f"❌ Failed to create session: {response.status_code}: {response.text}")
        except Exception as e:
            logger.error(f"❌ Error in test 3: {e}")
        
        # Test 4: Test getting user sessions
        logger.info("\nTest 4: Get user sessions with JWT")
        try:
            response = await client.get(
                f"{API_BASE_URL}/api/v1/history/sessions",
                headers=get_auth_headers()
            )
            if response.status_code == 200:
                sessions = response.json()
                logger.info("✅ Successfully retrieved user sessions")
                logger.info(f"   Number of sessions: {len(sessions)}")
                if sessions:
                    logger.info(f"   First session: {sessions[0].get('title', 'N/A')}")
            else:
                logger.error(f"❌ Failed to get sessions: {response.status_code}: {response.text}")
        except Exception as e:
            logger.error(f"❌ Error in test 4: {e}")


async def test_invalid_token():
    logger.info("\n🔓 Testing with invalid JWT token...")
    
    invalid_token = "invalid.jwt.token"
    headers = {
        "Authorization": f"Bearer {invalid_token}",
        "Content-Type": "application/json"
    }
    
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            response = await client.post(
                f"{API_BASE_URL}/api/v1/chat/",
                headers=headers,
                json={
                    "message": "This should fail with invalid token",
                    "web_search": False
                }
            )
            if response.status_code == 401:
                logger.info("✅ Correctly rejected invalid JWT token")
            else:
                logger.error(f"❌ Expected 401 for invalid token, got {response.status_code}")
        except Exception as e:
            logger.error(f"❌ Error testing invalid token: {e}")


async def main():
    logger.info("🚀 Starting JWT Authentication Tests...")
    logger.info("=" * 60)
    
    # Check if API is running
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{API_BASE_URL}/health")
            if response.status_code != 200:
                logger.error("❌ API is not responding properly")
                return
    except Exception as e:
        logger.error(f"❌ Cannot connect to API: {e}")
        return
    
    logger.info("✅ API is running and accessible")
    logger.info("=" * 60)
    
    # Run authentication tests
    await test_jwt_auth()
    await test_invalid_token()
    
    logger.info("\n" + "=" * 60)
    logger.info("🎯 JWT Authentication Testing Complete!")
    logger.info("=" * 60)


if __name__ == "__main__":
    asyncio.run(main()) 