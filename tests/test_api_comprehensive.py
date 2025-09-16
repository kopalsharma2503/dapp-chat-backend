#!/usr/bin/env python3
"""
Comprehensive API Test Script for Chat Backend
Tests all available endpoints and features using JWT authentication
"""

import asyncio
import httpx
import json
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Configuration
API_BASE_URL = "http://localhost:8000"  # Change this to your API URL
JWT_TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIzMDE4ODk5Yy0wYTRlLTRjNjQtYTg3YS1mZjBiMGZiMDAzYTQiLCJpYXQiOjE1MTYyMzkwMjIsImV4cCI6MTc1MjEyNzg1NCwiaHR0cHM6Ly9oYXN1cmEuaW8vand0L2NsYWltcyI6eyJ4LWhhc3VyYS1hbGxvd2VkLXJvbGVzIjpbInVzZXIiXSwieC1oYXN1cmEtZGVmYXVsdC1yb2xlIjoidXNlciIsIngtaGFzdXJhLXVzZXItaWQiOiIzMDE4ODk5Yy0wYTRlLTRjNjQtYTg3YS1mZjBiMGZiMDAzYTQifX0.gQPSkm-6J_iV9WhU4SyPVDAfScvqubF7gSz1eIbk2T8"

# Headers for authenticated requests
AUTH_HEADERS = {
    "Authorization": f"Bearer {JWT_TOKEN}",
    "Content-Type": "application/json"
}


class APITester:
    def __init__(self):
        self.session_id: Optional[str] = None
        self.test_results: Dict[str, bool] = {}
        
    async def test_core_endpoints(self) -> None:
        """Test core API endpoints (no auth required)"""
        logger.info("🔧 Testing Core Endpoints")
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            # Test root endpoint
            try:
                response = await client.get(f"{API_BASE_URL}/")
                if response.status_code == 200:
                    data = response.json()
                    logger.info(f"✅ Root endpoint: {data.get('message', 'N/A')}")
                    self.test_results["root_endpoint"] = True
                else:
                    logger.error(f"❌ Root endpoint failed: {response.status_code}")
                    self.test_results["root_endpoint"] = False
            except Exception as e:
                logger.error(f"❌ Root endpoint error: {e}")
                self.test_results["root_endpoint"] = False
            
            # Test health endpoint
            try:
                response = await client.get(f"{API_BASE_URL}/health")
                if response.status_code == 200:
                    data = response.json()
                    logger.info(f"✅ Health check: {data.get('status', 'N/A')}")
                    logger.info(f"   Services: {data.get('services', {})}")
                    self.test_results["health_endpoint"] = True
                else:
                    logger.error(f"❌ Health endpoint failed: {response.status_code}")
                    self.test_results["health_endpoint"] = False
            except Exception as e:
                logger.error(f"❌ Health endpoint error: {e}")
                self.test_results["health_endpoint"] = False
            
            # Test metrics endpoint
            try:
                response = await client.get(f"{API_BASE_URL}/metrics")
                if response.status_code == 200:
                    data = response.json()
                    logger.info(f"✅ Metrics endpoint: {data.get('timestamp', 'N/A')}")
                    self.test_results["metrics_endpoint"] = True
                else:
                    logger.error(f"❌ Metrics endpoint failed: {response.status_code}")
                    self.test_results["metrics_endpoint"] = False
            except Exception as e:
                logger.error(f"❌ Metrics endpoint error: {e}")
                self.test_results["metrics_endpoint"] = False
    
    async def test_tools_endpoints(self) -> None:
        """Test tools endpoints"""
        logger.info("🛠️ Testing Tools Endpoints")
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            # Test get available tools
            try:
                response = await client.get(f"{API_BASE_URL}/api/v1/tools/", headers=AUTH_HEADERS)
                if response.status_code == 200:
                    data = response.json()
                    tools = data.get("tools", [])
                    logger.info(f"✅ Available tools: {len(tools)} tools found")
                    for tool in tools[:5]:  # Show first 5 tools
                        logger.info(f"   - {tool.get('name', 'N/A')}: {tool.get('description', 'N/A')}")
                    self.test_results["get_tools"] = True
                    
                    # Test tool help for first tool
                    if tools:
                        first_tool = tools[0]["name"]
                        await self.test_tool_help(client, first_tool)
                        
                else:
                    logger.error(f"❌ Get tools failed: {response.status_code} - {response.text}")
                    self.test_results["get_tools"] = False
            except Exception as e:
                logger.error(f"❌ Get tools error: {e}")
                self.test_results["get_tools"] = False
    
    async def test_tool_help(self, client: httpx.AsyncClient, tool_name: str) -> None:
        """Test tool help endpoint"""
        try:
            response = await client.get(f"{API_BASE_URL}/api/v1/tools/{tool_name}/help", headers=AUTH_HEADERS)
            if response.status_code == 200:
                data = response.json()
                logger.info(f"✅ Tool help for {tool_name}: {data.get('help', {}).get('description', 'N/A')}")
                self.test_results[f"tool_help_{tool_name}"] = True
            else:
                logger.error(f"❌ Tool help failed for {tool_name}: {response.status_code}")
                self.test_results[f"tool_help_{tool_name}"] = False
        except Exception as e:
            logger.error(f"❌ Tool help error for {tool_name}: {e}")
            self.test_results[f"tool_help_{tool_name}"] = False
    
    async def test_history_endpoints(self) -> None:
        """Test history management endpoints"""
        logger.info("📚 Testing History Endpoints")
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            # Test get user sessions
            try:
                response = await client.get(f"{API_BASE_URL}/api/v1/history/sessions", headers=AUTH_HEADERS)
                if response.status_code == 200:
                    sessions = response.json()
                    logger.info(f"✅ User sessions: {len(sessions)} sessions found")
                    for session in sessions[:3]:  # Show first 3 sessions
                        logger.info(f"   - {session.get('title', 'N/A')} ({session.get('message_count', 0)} messages)")
                    self.test_results["get_sessions"] = True
                else:
                    logger.error(f"❌ Get sessions failed: {response.status_code} - {response.text}")
                    self.test_results["get_sessions"] = False
            except Exception as e:
                logger.error(f"❌ Get sessions error: {e}")
                self.test_results["get_sessions"] = False
            
            # Test create new session
            try:
                session_data = {
                    "title": f"Test Session {datetime.now().strftime('%Y%m%d_%H%M%S')}",
                    "metadata": {"test": True}
                }
                response = await client.post(
                    f"{API_BASE_URL}/api/v1/history/sessions",
                    headers=AUTH_HEADERS,
                    json=session_data
                )
                if response.status_code == 200:
                    session = response.json()
                    self.session_id = session["id"]
                    logger.info(f"✅ Created session: {session.get('title', 'N/A')} (ID: {self.session_id})")
                    self.test_results["create_session"] = True
                else:
                    logger.error(f"❌ Create session failed: {response.status_code} - {response.text}")
                    self.test_results["create_session"] = False
            except Exception as e:
                logger.error(f"❌ Create session error: {e}")
                self.test_results["create_session"] = False
            
            # Test get specific session
            if self.session_id:
                try:
                    response = await client.get(f"{API_BASE_URL}/api/v1/history/sessions/{self.session_id}", headers=AUTH_HEADERS)
                    if response.status_code == 200:
                        session = response.json()
                        logger.info(f"✅ Get session: {session.get('title', 'N/A')}")
                        self.test_results["get_session"] = True
                    else:
                        logger.error(f"❌ Get session failed: {response.status_code}")
                        self.test_results["get_session"] = False
                except Exception as e:
                    logger.error(f"❌ Get session error: {e}")
                    self.test_results["get_session"] = False
    
    async def test_chat_endpoints(self) -> None:
        """Test chat endpoints"""
        logger.info("💬 Testing Chat Endpoints")
        
        async with httpx.AsyncClient(timeout=60.0) as client:
            # Test basic chat
            try:
                chat_data = {
                    "message": "Hello! This is a test message. Can you tell me a short joke?",
                    "session_id": self.session_id
                }
                response = await client.post(
                    f"{API_BASE_URL}/api/v1/chat/",
                    headers=AUTH_HEADERS,
                    json=chat_data
                )
                if response.status_code == 200:
                    data = response.json()
                    logger.info(f"✅ Basic chat: {len(data.get('message', ''))} chars")
                    logger.info(f"   Session ID: {data.get('session_id', 'N/A')}")
                    logger.info(f"   Tokens used: {data.get('tokens_used', 'N/A')}")
                    logger.info(f"   Response time: {data.get('response_time_ms', 'N/A')}ms")
                    self.test_results["basic_chat"] = True
                else:
                    logger.error(f"❌ Basic chat failed: {response.status_code} - {response.text}")
                    self.test_results["basic_chat"] = False
            except Exception as e:
                logger.error(f"❌ Basic chat error: {e}")
                self.test_results["basic_chat"] = False
            
            # Test chat with web search
            try:
                chat_data = {
                    "message": "What are the latest developments in artificial intelligence?",
                    "session_id": self.session_id,
                    "web_search": True
                }
                response = await client.post(
                    f"{API_BASE_URL}/api/v1/chat/",
                    headers=AUTH_HEADERS,
                    json=chat_data
                )
                if response.status_code == 200:
                    data = response.json()
                    logger.info(f"✅ Web search chat: {len(data.get('message', ''))} chars")
                    logger.info(f"   Tool used: {data.get('tool_used', 'N/A')}")
                    logger.info(f"   Metadata: {data.get('metadata', {})}")
                    self.test_results["web_search_chat"] = True
                else:
                    logger.error(f"❌ Web search chat failed: {response.status_code} - {response.text}")
                    self.test_results["web_search_chat"] = False
            except Exception as e:
                logger.error(f"❌ Web search chat error: {e}")
                self.test_results["web_search_chat"] = False
            
            # Test streaming chat
            await self.test_streaming_chat(client)
            
            # Test chat history
            if self.session_id:
                await self.test_chat_history(client)
    
    async def test_streaming_chat(self, client: httpx.AsyncClient) -> None:
        """Test streaming chat endpoint"""
        try:
            chat_data = {
                "message": "Tell me a very short story about a robot learning to paint",
                "session_id": self.session_id,
                "stream": True
            }
            
            logger.info("🔄 Testing streaming chat...")
            response = await client.post(
                f"{API_BASE_URL}/api/v1/chat/stream",
                headers=AUTH_HEADERS,
                json=chat_data
            )
            
            if response.status_code == 200:
                # Read streaming response
                full_text = ""
                async for line in response.aiter_lines():
                    if line.strip():
                        try:
                            data = json.loads(line)
                            if data.get("text"):
                                full_text += data["text"]
                                print(data["text"], end="", flush=True)
                            
                            if data.get("finish_reason") == "stop":
                                print()  # New line after completion
                                logger.info(f"✅ Streaming chat completed: {len(full_text)} chars")
                                logger.info(f"   Tokens used: {data.get('tokens_used', 'N/A')}")
                                logger.info(f"   Response time: {data.get('response_time_ms', 'N/A')}ms")
                                self.test_results["streaming_chat"] = True
                                break
                        except json.JSONDecodeError:
                            continue
            else:
                logger.error(f"❌ Streaming chat failed: {response.status_code} - {response.text}")
                self.test_results["streaming_chat"] = False
        except Exception as e:
            logger.error(f"❌ Streaming chat error: {e}")
            self.test_results["streaming_chat"] = False
    
    async def test_chat_history(self, client: httpx.AsyncClient) -> None:
        """Test chat history endpoint"""
        try:
            response = await client.get(
                f"{API_BASE_URL}/api/v1/chat/history/{self.session_id}",
                headers=AUTH_HEADERS
            )
            if response.status_code == 200:
                messages = response.json()
                logger.info(f"✅ Chat history: {len(messages)} messages")
                for msg in messages[-3:]:  # Show last 3 messages
                    logger.info(f"   - {msg.get('sender', 'N/A')}: {len(msg.get('message', ''))} chars")
                self.test_results["chat_history"] = True
            else:
                logger.error(f"❌ Chat history failed: {response.status_code} - {response.text}")
                self.test_results["chat_history"] = False
        except Exception as e:
            logger.error(f"❌ Chat history error: {e}")
            self.test_results["chat_history"] = False
    
    async def test_cleanup(self) -> None:
        """Test cleanup operations"""
        logger.info("🧹 Testing Cleanup Operations")
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            if self.session_id:
                # Test delete chat history
                try:
                    response = await client.delete(
                        f"{API_BASE_URL}/api/v1/chat/history/{self.session_id}",
                        headers=AUTH_HEADERS
                    )
                    if response.status_code == 200:
                        logger.info("✅ Chat history deleted")
                        self.test_results["delete_chat_history"] = True
                    else:
                        logger.error(f"❌ Delete chat history failed: {response.status_code}")
                        self.test_results["delete_chat_history"] = False
                except Exception as e:
                    logger.error(f"❌ Delete chat history error: {e}")
                    self.test_results["delete_chat_history"] = False
                
                # Test delete session
                try:
                    response = await client.delete(
                        f"{API_BASE_URL}/api/v1/history/sessions/{self.session_id}",
                        headers=AUTH_HEADERS
                    )
                    if response.status_code == 200:
                        logger.info("✅ Session deleted")
                        self.test_results["delete_session"] = True
                    else:
                        logger.error(f"❌ Delete session failed: {response.status_code}")
                        self.test_results["delete_session"] = False
                except Exception as e:
                    logger.error(f"❌ Delete session error: {e}")
                    self.test_results["delete_session"] = False
    
    def print_summary(self) -> None:
        """Print test summary"""
        logger.info("\n" + "="*60)
        logger.info("📊 TEST SUMMARY")
        logger.info("="*60)
        
        total_tests = len(self.test_results)
        passed_tests = sum(1 for result in self.test_results.values() if result)
        failed_tests = total_tests - passed_tests
        
        logger.info(f"Total tests: {total_tests}")
        logger.info(f"Passed: {passed_tests}")
        logger.info(f"Failed: {failed_tests}")
        logger.info(f"Success rate: {(passed_tests/total_tests)*100:.1f}%")
        
        if failed_tests > 0:
            logger.info("\n❌ Failed tests:")
            for test_name, result in self.test_results.items():
                if not result:
                    logger.info(f"   - {test_name}")
        
        logger.info("\n✅ All tests completed!")
    
    async def run_all_tests(self) -> None:
        """Run all API tests"""
        logger.info("🚀 Starting Comprehensive API Tests")
        logger.info(f"API Base URL: {API_BASE_URL}")
        logger.info(f"JWT Token: {JWT_TOKEN[:20]}...")
        
        try:
            # Test core endpoints (no auth required)
            await self.test_core_endpoints()
            
            # Test tools endpoints
            await self.test_tools_endpoints()
            
            # Test history endpoints
            await self.test_history_endpoints()
            
            # Test chat endpoints
            await self.test_chat_endpoints()
            
            # Test cleanup operations
            await self.test_cleanup()
            
        except Exception as e:
            logger.error(f"❌ Test execution error: {e}")
        
        # Print summary
        self.print_summary()


async def main():
    """Main function"""
    tester = APITester()
    await tester.run_all_tests()


if __name__ == "__main__":
    asyncio.run(main()) 