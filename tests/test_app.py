#!/usr/bin/env python3
"""
Comprehensive test script for Chat Backend API.
Tests all endpoints and core functionality.
"""

import asyncio
import httpx
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

API_BASE_URL = "http://localhost:8000"
TEST_USER_ID = "test_user_123"


async def test_health_endpoint():
    logger.info("🏥 Testing health endpoint...")
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            response = await client.get(f"{API_BASE_URL}/health")
            if response.status_code == 200:
                data = response.json()
                logger.info("✅ Health check successful")
                logger.info(f"   Status: {data['status']}")
                logger.info(f"   Services: {data['services']}")
                return True
            else:
                logger.error(f"❌ Health check failed: {response.status_code}")
                return False
        except Exception as e:
            logger.error(f"❌ Health check error: {e}")
            return False


async def test_root_endpoint():
    logger.info("🏠 Testing root endpoint...")
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            response = await client.get(f"{API_BASE_URL}/")
            if response.status_code == 200:
                data = response.json()
                logger.info("✅ Root endpoint successful")
                logger.info(f"   Message: {data['message']}")
                logger.info(f"   Version: {data['version']}")
                return True
            else:
                logger.error(f"❌ Root endpoint failed: {response.status_code}")
                return False
        except Exception as e:
            logger.error(f"❌ Root endpoint error: {e}")
            return False


async def test_metrics_endpoint():
    logger.info("📊 Testing metrics endpoint...")
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            response = await client.get(f"{API_BASE_URL}/metrics")
            if response.status_code == 200:
                data = response.json()
                logger.info("✅ Metrics endpoint successful")
                logger.info(f"   Timestamp: {data['timestamp']}")
                return True
            else:
                logger.error(f"❌ Metrics endpoint failed: {response.status_code}")
                return False
        except Exception as e:
            logger.error(f"❌ Metrics endpoint error: {e}")
            return False


async def test_tools_endpoint():
    logger.info("🔧 Testing tools endpoint...")
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            response = await client.get(f"{API_BASE_URL}/api/v1/tools/")
            if response.status_code == 200:
                data = response.json()
                logger.info("✅ Tools endpoint successful")
                logger.info(f"   Available tools: {data['total']}")
                for tool in data['tools']:
                    logger.info(f"   - {tool['name']}: {tool['description']}")
                return True
            else:
                logger.error(f"❌ Tools endpoint failed: {response.status_code}")
                return False
        except Exception as e:
            logger.error(f"❌ Tools endpoint error: {e}")
            return False


async def test_session_creation():
    logger.info("📝 Testing session creation...")
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            payload = {
                "user_id": TEST_USER_ID,
                "title": "Test Chat Session",
                "metadata": {"test": True}
            }
            response = await client.post(
                f"{API_BASE_URL}/api/v1/history/sessions",
                json=payload
            )
            if response.status_code == 200:
                data = response.json()
                logger.info("✅ Session creation successful")
                logger.info(f"   Session ID: {data['id']}")
                logger.info(f"   Title: {data['title']}")
                return data['id']
            else:
                logger.error(f"❌ Session creation failed: {response.status_code} - {response.text}")
                return None
        except Exception as e:
            logger.error(f"❌ Session creation error: {e}")
            return None


async def test_basic_chat():
    logger.info("💬 Testing basic chat...")
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            payload = {
                "user_id": TEST_USER_ID,
                "message": "Hello, this is a test message.",
                "session_id": None,
                "web_search": False
            }
            response = await client.post(
                f"{API_BASE_URL}/api/v1/chat/",
                json=payload
            )
            if response.status_code == 200:
                data = response.json()
                logger.info("✅ Basic chat successful")
                logger.info(f"   Session ID: {data['session_id']}")
                logger.info(f"   Response length: {len(data['message'])} characters")
                logger.info(f"   Tool used: {data.get('tool_used', 'None')}")
                return data['session_id']
            else:
                logger.error(f"❌ Basic chat failed: {response.status_code} - {response.text}")
                return None
        except Exception as e:
            logger.error(f"❌ Basic chat error: {e}")
            return None


async def test_chat_with_web_search():
    logger.info("🔍 Testing chat with web search...")
    async with httpx.AsyncClient(timeout=60.0) as client:
        try:
            payload = {
                "user_id": TEST_USER_ID,
                "message": "What are the latest developments in artificial intelligence?",
                "session_id": None,
                "web_search": True
            }
            response = await client.post(
                f"{API_BASE_URL}/api/v1/chat/",
                json=payload
            )
            if response.status_code == 200:
                data = response.json()
                logger.info("✅ Chat with web search successful")
                logger.info(f"   Session ID: {data['session_id']}")
                logger.info(f"   Response length: {len(data['message'])} characters")
                logger.info(f"   Tool used: {data.get('tool_used', 'None')}")
                logger.info(f"   Metadata: {data.get('metadata', 'None')}")
                return data['session_id']
            else:
                logger.error(f"❌ Chat with web search failed: {response.status_code} - {response.text}")
                return None
        except Exception as e:
            logger.error(f"❌ Chat with web search error: {e}")
            return None


async def test_chat_history(session_id: str):
    logger.info(f"📜 Testing chat history for session: {session_id}")
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            response = await client.get(
                f"{API_BASE_URL}/api/v1/chat/history/{session_id}"
            )
            if response.status_code == 200:
                messages = response.json()
                logger.info("✅ Chat history successful")
                logger.info(f"   Total messages: {len(messages)}")
                for i, msg in enumerate(messages):
                    logger.info(f"   Message {i+1}: {msg['sender']} - {len(msg['message'])} chars")
                return True
            else:
                logger.error(f"❌ Chat history failed: {response.status_code} - {response.text}")
                return False
        except Exception as e:
            logger.error(f"❌ Chat history error: {e}")
            return False


async def test_user_sessions():
    logger.info(f"👤 Testing user sessions for: {TEST_USER_ID}")
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            response = await client.get(
                f"{API_BASE_URL}/api/v1/history/sessions/{TEST_USER_ID}"
            )
            if response.status_code == 200:
                sessions = response.json()
                logger.info("✅ User sessions successful")
                logger.info(f"   Total sessions: {len(sessions)}")
                for session in sessions:
                    logger.info(f"   Session: {session['id'][:8]}... - {session['title']}")
                return True
            else:
                logger.error(f"❌ User sessions failed: {response.status_code} - {response.text}")
                return False
        except Exception as e:
            logger.error(f"❌ User sessions error: {e}")
            return False


async def test_tool_execution():
    logger.info("🔧 Testing tool execution...")
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            payload = {"timezone_name": "UTC"}
            response = await client.post(
                f"{API_BASE_URL}/api/v1/tools/current_time",
                json=payload
            )
            if response.status_code == 200:
                data = response.json()
                logger.info("✅ Tool execution successful")
                logger.info(f"   Tool used: {data['tool_used']}")
                logger.info(f"   Result: {data['result']}")
                return True
            else:
                logger.error(f"❌ Tool execution failed: {response.status_code} - {response.text}")
                return False
        except Exception as e:
            logger.error(f"❌ Tool execution error: {e}")
            return False


async def main():
    logger.info("🚀 Starting comprehensive API tests...")
    logger.info("=" * 60)
    health_ok = await test_health_endpoint()
    root_ok = await test_root_endpoint()
    metrics_ok = await test_metrics_endpoint()
    tools_ok = await test_tools_endpoint()
    logger.info("\n" + "=" * 60)
    session_id = await test_session_creation()
    sessions_ok = await test_user_sessions()
    logger.info("\n" + "=" * 60)
    chat_session1 = await test_basic_chat()
    chat_session2 = await test_chat_with_web_search()
    logger.info("\n" + "=" * 60)
    history_ok = False
    if chat_session1:
        history_ok = await test_chat_history(chat_session1)
    logger.info("\n" + "=" * 60)
    tool_ok = await test_tool_execution()
    logger.info("\n" + "=" * 60)
    logger.info("📊 Test Results Summary:")
    logger.info("=" * 60)
    results = [
        ("Health Endpoint", health_ok),
        ("Root Endpoint", root_ok),
        ("Metrics Endpoint", metrics_ok),
        ("Tools Endpoint", tools_ok),
        ("Session Creation", session_id is not None),
        ("User Sessions", sessions_ok),
        ("Basic Chat", chat_session1 is not None),
        ("Chat with Web Search", chat_session2 is not None),
        ("Chat History", history_ok),
        ("Tool Execution", tool_ok),
    ]
    passed = 0
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        logger.info(f"{test_name:25} {status}")
        if result:
            passed += 1
    logger.info(f"\nTotal: {passed}/{len(results)} tests passed")
    if passed == len(results):
        logger.info("🎉 All tests passed! Your Chat Backend is working perfectly.")
    else:
        logger.warning("⚠️  Some tests failed. Please check the configuration and services.")
    return passed == len(results)


if __name__ == "__main__":
    success = asyncio.run(main())
    exit(0 if success else 1) 