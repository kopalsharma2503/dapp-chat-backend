#!/usr/bin/env python3
"""
Comprehensive test script for video generation API endpoints.
This script demonstrates the complete video generation workflow.
"""

import asyncio
import aiohttp
import json
import time
from typing import Dict, Any

# Configuration
BASE_URL = "http://localhost:8000"
API_BASE = f"{BASE_URL}/api/v1/videos"

# Test JWT token (replace with a valid token for testing)
TEST_JWT_TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIzMDE4ODk5Yy0wYTRlLTRjNjQtYTg3YS1mZjBiMGZiMDAzYTQiLCJpYXQiOjE1MTYyMzkwMjIsImV4cCI6MTc1MjEyNzg1NCwiaHR0cHM6Ly9oYXN1cmEuaW8vand0L2NsYWltcyI6eyJ4LWhhc3VyYS1hbGxvd2VkLXJvbGVzIjpbInVzZXIiXSwieC1oYXN1cmEtZGVmYXVsdC1yb2xlIjoidXNlciIsIngtaGFzdXJhLXVzZXItaWQiOiIzMDE4ODk5Yy0wYTRlLTRjNjQtYTg3YS1mZjBiMGZiMDAzYTQifX0.gQPSkm-6J_iV9WhU4SyPVDAfScvqubF7gSz1eIbk2T8"

# Test data
TEST_VIDEO_REQUEST = {
    "prompt": "A beautiful sunset over the ocean with gentle waves, cinematic style",
    "ratio": "16:9",
    "resolution": "720p",
    "duration": 5,
    "fps": 24,
    "watermark": False,
    "seed": None,
    "camerafixed": False
}


async def make_request(session: aiohttp.ClientSession, method: str, url: str, 
                      data: Dict[str, Any] = None, headers: Dict[str, str] = None) -> Dict[str, Any]:
    """Make HTTP request and return JSON response."""
    if headers is None:
        headers = {}
    
    if TEST_JWT_TOKEN != "your_jwt_token_here":
        headers["Authorization"] = f"Bearer {TEST_JWT_TOKEN}"
    
    headers["Content-Type"] = "application/json"
    
    try:
        if method.upper() == "GET":
            async with session.get(url, headers=headers) as response:
                return await response.json(), response.status
        elif method.upper() == "POST":
            async with session.post(url, json=data, headers=headers) as response:
                return await response.json(), response.status
        else:
            raise ValueError(f"Unsupported method: {method}")
    except Exception as e:
        return {"error": str(e)}, 500


async def test_available_options(session: aiohttp.ClientSession):
    """Test the available options endpoint."""
    print("🔍 Testing available options endpoint...")
    
    url = f"{API_BASE}/available-options"
    response, status = await make_request(session, "GET", url)
    
    if status == 200:
        print("✅ Available options retrieved successfully")
        print(f"   Ratios: {response.get('ratios', [])}")
        print(f"   Resolutions: {response.get('resolutions', [])}")
        print(f"   Durations: {response.get('durations', [])}")
        print(f"   FPS Options: {response.get('fps_options', [])}")
        print(f"   Daily Limit: {response.get('constraints', {}).get('daily_limit', 'N/A')}")
    else:
        print(f"❌ Failed to get available options: {status}")
        print(f"   Response: {response}")


async def test_usage_endpoint(session: aiohttp.ClientSession):
    """Test the usage endpoint."""
    print("\n📊 Testing usage endpoint...")
    
    url = f"{API_BASE}/usage"
    response, status = await make_request(session, "GET", url)
    
    if status == 200:
        print("✅ Usage information retrieved successfully")
        print(f"   Videos Generated: {response.get('videos_generated', 0)}")
        print(f"   Max Videos Per Day: {response.get('max_videos_per_day', 0)}")
        print(f"   Remaining: {response.get('remaining', 0)}")
    else:
        print(f"❌ Failed to get usage: {status}")
        print(f"   Response: {response}")


async def test_history_endpoint(session: aiohttp.ClientSession):
    """Test the history endpoint."""
    print("\n📜 Testing history endpoint...")
    
    url = f"{API_BASE}/history?limit=5&offset=0"
    response, status = await make_request(session, "GET", url)
    
    if status == 200:
        videos = response.get('videos', [])
        print(f"✅ History retrieved successfully - {len(videos)} videos found")
        for i, video in enumerate(videos[:3]):  # Show first 3
            print(f"   {i+1}. {video.get('prompt', 'N/A')[:50]}... ({video.get('status', 'N/A')})")
    else:
        print(f"❌ Failed to get history: {status}")
        print(f"   Response: {response}")


async def test_video_generation(session: aiohttp.ClientSession):
    """Test video generation endpoint."""
    print("\n🎬 Testing video generation endpoint...")
    
    if TEST_JWT_TOKEN == "your_jwt_token_here":
        print("⚠️  Skipping video generation test - no valid JWT token provided")
        print("   To test video generation, set TEST_JWT_TOKEN to a valid token")
        return None
    
    url = f"{API_BASE}/generate"
    response, status = await make_request(session, "POST", url, TEST_VIDEO_REQUEST)
    
    if status == 200:
        print("✅ Video generation request submitted successfully")
        print(f"   Task ID: {response.get('task_id', 'N/A')}")
        print(f"   Status: {response.get('status', 'N/A')}")
        print(f"   Model: {response.get('model', 'N/A')}")
        return response.get('task_id')
    else:
        print(f"❌ Failed to generate video: {status}")
        print(f"   Response: {response}")
        return None


async def test_status_endpoint(session: aiohttp.ClientSession, task_id: str):
    """Test the status endpoint."""
    if not task_id:
        print("\n⚠️  Skipping status test - no task ID available")
        return
    
    print(f"\n📋 Testing status endpoint for task: {task_id}")
    
    url = f"{API_BASE}/status/{task_id}"
    response, status = await make_request(session, "GET", url)
    
    if status == 200:
        print("✅ Status retrieved successfully")
        print(f"   Status: {response.get('status', 'N/A')}")
        print(f"   Model: {response.get('model', 'N/A')}")
        
        if response.get('video_url'):
            print(f"   Video URL: {response.get('video_url')}")
        
        if response.get('error'):
            print(f"   Error: {response.get('error')}")
            
        if response.get('usage'):
            usage = response.get('usage', {})
            print(f"   Tokens Used: {usage.get('total_tokens', 'N/A')}")
    else:
        print(f"❌ Failed to get status: {status}")
        print(f"   Response: {response}")


async def simulate_video_generation_workflow(session: aiohttp.ClientSession):
    """Simulate a complete video generation workflow."""
    print("\n🔄 Simulating complete video generation workflow...")
    
    if TEST_JWT_TOKEN == "your_jwt_token_here":
        print("⚠️  Skipping workflow simulation - no valid JWT token provided")
        return
    
    # Step 1: Generate video
    print("1️⃣  Submitting video generation request...")
    url = f"{API_BASE}/generate"
    response, status = await make_request(session, "POST", url, TEST_VIDEO_REQUEST)
    
    if status != 200:
        print(f"❌ Failed to submit generation request: {status}")
        return
    
    task_id = response.get('task_id')
    print(f"✅ Generation request submitted - Task ID: {task_id}")
    
    # Step 2: Poll for status (simulate)
    print("2️⃣  Polling for status updates...")
    max_attempts = 3
    for attempt in range(max_attempts):
        print(f"   Attempt {attempt + 1}/{max_attempts}")
        
        status_url = f"{API_BASE}/status/{task_id}"
        status_response, status_code = await make_request(session, "GET", status_url)
        
        if status_code == 200:
            current_status = status_response.get('status', 'unknown')
            print(f"   Current status: {current_status}")
            
            if current_status == 'succeeded':
                print("   🎉 Video generation completed!")
                if status_response.get('video_url'):
                    print(f"   Video URL: {status_response.get('video_url')}")
                break
            elif current_status == 'failed':
                print("   ❌ Video generation failed")
                if status_response.get('error'):
                    print(f"   Error: {status_response.get('error')}")
                break
            elif current_status in ['queued', 'running']:
                print("   ⏳ Video is still processing...")
                if attempt < max_attempts - 1:
                    print("   Waiting 5 seconds before next check...")
                    await asyncio.sleep(5)
            else:
                print(f"   Unknown status: {current_status}")
                break
        else:
            print(f"   ❌ Failed to get status: {status_code}")
            break


async def main():
    """Main test function."""
    print("🚀 Starting Video Generation API Tests")
    print("=" * 50)
    
    async with aiohttp.ClientSession() as session:
        # Test endpoints that don't require authentication
        await test_available_options(session)
        
        # Test endpoints that require authentication
        await test_usage_endpoint(session)
        await test_history_endpoint(session)
        
        # Test video generation (requires valid JWT)
        task_id = await test_video_generation(session)
        
        # Test status endpoint
        await test_status_endpoint(session, task_id)
        
        # Simulate complete workflow
        await simulate_video_generation_workflow(session)
    
    print("\n" + "=" * 50)
    print("✅ Video Generation API Tests Completed")
    print("\n📝 Notes:")
    print("   - Set TEST_JWT_TOKEN to a valid token to test authenticated endpoints")
    print("   - Video generation requires a valid ARK API key in your environment")
    print("   - Generated videos are available for 24 hours from ARK API")
    print("   - Daily limit is 2 videos per user (configurable)")


if __name__ == "__main__":
    asyncio.run(main()) 