#!/usr/bin/env python3
"""
Test script for image generation functionality.
This script tests the image generation API endpoints.
"""

import asyncio
import aiohttp
import json
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configuration
BASE_URL = "http://localhost:8000"
API_BASE = f"{BASE_URL}/api/v1"

# Test user token (you'll need to generate this from your auth system)
TEST_USER_TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIzMDE4ODk5Yy0wYTRlLTRjNjQtYTg3YS1mZjBiMGZiMDAzYTQiLCJpYXQiOjE1MTYyMzkwMjIsImV4cCI6MTc1MjEyNzg1NCwiaHR0cHM6Ly9oYXN1cmEuaW8vand0L2NsYWltcyI6eyJ4LWhhc3VyYS1hbGxvd2VkLXJvbGVzIjpbInVzZXIiXSwieC1oYXN1cmEtZGVmYXVsdC1yb2xlIjoidXNlciIsIngtaGFzdXJhLXVzZXItaWQiOiIzMDE4ODk5Yy0wYTRlLTRjNjQtYTg3YS1mZjBiMGZiMDAzYTQifX0.gQPSkm-6J_iV9WhU4SyPVDAfScvqubF7gSz1eIbk2T8"


async def test_image_generation():
    """Test image generation endpoints."""
    
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {TEST_USER_TOKEN}"
    }
    
    async with aiohttp.ClientSession() as session:
        
        print("🧪 Testing Image Generation API")
        print("=" * 50)
        
        # Test 1: Get available sizes
        print("\n1. Testing available sizes endpoint...")
        try:
            async with session.get(f"{API_BASE}/images/available-sizes") as response:
                if response.status == 200:
                    data = await response.json()
                    print(f"✅ Available sizes: {data['sizes']}")
                else:
                    print(f"❌ Failed to get available sizes: {response.status}")
        except Exception as e:
            print(f"❌ Error getting available sizes: {e}")
        
        # Test 2: Get usage (should work without auth for testing)
        print("\n2. Testing usage endpoint...")
        try:
            async with session.get(f"{API_BASE}/images/usage", headers=headers) as response:
                if response.status == 200:
                    data = await response.json()
                    print(f"✅ Usage info: {data}")
                else:
                    print(f"❌ Failed to get usage: {response.status}")
                    if response.status == 401:
                        print("   (This is expected if no valid JWT token is provided)")
        except Exception as e:
            print(f"❌ Error getting usage: {e}")
        
        # Test 3: Generate image
        print("\n3. Testing image generation...")
        test_prompt = "A beautiful sunset over mountains, digital art style"
        
        payload = {
            "prompt": test_prompt,
            "size": "1024x1024",
            "guidance_scale": 2.5,
            "watermark": True,
            "response_format": "url"
        }
        
        try:
            async with session.post(
                f"{API_BASE}/images/generate",
                json=payload,
                headers=headers
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    print(f"✅ Image generated successfully!")
                    print(f"   Model: {data.get('model')}")
                    print(f"   Prompt: {data.get('prompt')}")
                    print(f"   Size: {data.get('size')}")
                    if data.get('data') and len(data['data']) > 0:
                        print(f"   Image URL: {data['data'][0].get('url', 'N/A')}")
                elif response.status == 429:
                    print("❌ Daily limit exceeded (expected if user has already generated 3 images today)")
                elif response.status == 401:
                    print("❌ Unauthorized - need valid JWT token")
                else:
                    error_text = await response.text()
                    print(f"❌ Failed to generate image: {response.status} - {error_text}")
        except Exception as e:
            print(f"❌ Error generating image: {e}")
        
        # Test 4: Get generation history
        print("\n4. Testing generation history...")
        try:
            async with session.get(f"{API_BASE}/images/history?limit=5", headers=headers) as response:
                if response.status == 200:
                    data = await response.json()
                    print(f"✅ History retrieved: {len(data.get('images', []))} images")
                    for img in data.get('images', [])[:3]:  # Show first 3
                        print(f"   - {img.get('prompt', 'N/A')[:50]}... ({img.get('created_at', 'N/A')})")
                else:
                    print(f"❌ Failed to get history: {response.status}")
        except Exception as e:
            print(f"❌ Error getting history: {e}")
        
        print("\n" + "=" * 50)
        print("🎯 Image Generation API Test Complete!")


async def test_invalid_requests():
    """Test invalid requests to ensure proper error handling."""
    
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {TEST_USER_TOKEN}"
    }
    
    async with aiohttp.ClientSession() as session:
        
        print("\n🧪 Testing Error Handling")
        print("=" * 50)
        
        # Test invalid size
        print("\n1. Testing invalid size...")
        payload = {
            "prompt": "Test image",
            "size": "invalid_size",
            "response_format": "url"
        }
        
        try:
            async with session.post(
                f"{API_BASE}/images/generate",
                json=payload,
                headers=headers
            ) as response:
                if response.status == 400:
                    print("✅ Properly rejected invalid size")
                else:
                    print(f"❌ Should have rejected invalid size: {response.status}")
        except Exception as e:
            print(f"❌ Error testing invalid size: {e}")
        
        # Test invalid response format
        print("\n2. Testing invalid response format...")
        payload = {
            "prompt": "Test image",
            "size": "1024x1024",
            "response_format": "invalid_format"
        }
        
        try:
            async with session.post(
                f"{API_BASE}/images/generate",
                json=payload,
                headers=headers
            ) as response:
                if response.status == 400:
                    print("✅ Properly rejected invalid response format")
                else:
                    print(f"❌ Should have rejected invalid response format: {response.status}")
        except Exception as e:
            print(f"❌ Error testing invalid response format: {e}")
        
        # Test empty prompt
        print("\n3. Testing empty prompt...")
        payload = {
            "prompt": "",
            "size": "1024x1024"
        }
        
        try:
            async with session.post(
                f"{API_BASE}/images/generate",
                json=payload,
                headers=headers
            ) as response:
                if response.status == 422:  # Validation error
                    print("✅ Properly rejected empty prompt")
                else:
                    print(f"❌ Should have rejected empty prompt: {response.status}")
        except Exception as e:
            print(f"❌ Error testing empty prompt: {e}")


if __name__ == "__main__":
    print("🚀 Starting Image Generation API Tests")
    print("Note: Make sure the server is running on localhost:8000")
    print("Note: Update TEST_USER_TOKEN with a valid JWT token for full testing")
    
    # Run tests
    asyncio.run(test_image_generation())
    asyncio.run(test_invalid_requests())
    
    print("\n✨ All tests completed!") 