#!/usr/bin/env python3
"""
Test script to identify background session setup timing issues.
"""

import asyncio
import time
import requests
import json
from datetime import datetime

# Configuration
API_BASE_URL = "http://localhost:8000/api/v1"
JWT_TOKEN = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJmMDBlMzA0OS05YjE3LTQzMzktOTlhNy04MWJhMTg3ZDNjODEiLCJpYXQiOjE3NTE1NzY5ODMsImV4cCI6MTc1MTU4MDU4MywiaHR0cHM6Ly9oYXN1cmEuaW8vand0L2NsYWltcyI6eyJ4LWhhc3VyYS1hbGxvd2VkLXJvbGVzIjpbInVzZXIiXSwieC1oYXN1cmEtZGVmYXVsdC1yb2xlIjoidXNlciIsIngtaGFzdXJhLXVzZXItaWQiOiJmMDBlMzA0OS05YjE3LTQzMzktOTlhNy04MWJhMTg3ZDNjODEifX0.hbDDix35SmevMFtZEZXMNzZw08Qoc2tTkKoD0Y8E76M"

def test_streaming_timing():
    """Test streaming with timing analysis."""
    print("🚀 Testing Streaming Performance")
    print("=" * 50)
    
    headers = {
        "Content-Type": "text/event-stream",
        "Authorization": f"Bearer {JWT_TOKEN}"
    }
    
    data = {
        "message": "Hello, how are you?",
        "session_id": None
    }
    
    print(f"📤 Sending request at: {datetime.now()}")
    start_time = time.time()
    
    try:
        # Make streaming request
        response = requests.post(
            f"{API_BASE_URL}/chat/stream",
            headers=headers,
            json=data,
            stream=True
        )
        
        if response.status_code == 200:
            print(f"✅ Response received in: {time.time() - start_time:.3f}s")
            
            chunk_count = 0
            first_chunk_time = None
            last_chunk_time = None
            full_response = ""
            
            # Process streaming response
            for line in response.iter_lines():
                if line:
                    try:
                        chunk_data = json.loads(line.decode('utf-8'))
                        chunk_count += 1
                        
                        # Extract timing information
                        chunk_start_time = chunk_data.get('metadata', {}).get('chunk_start_time', time.time())
                        chunk_delay = chunk_data.get('metadata', {}).get('chunk_delay', 0)
                        
                        if first_chunk_time is None:
                            first_chunk_time = chunk_start_time
                            print(f"🎯 First chunk received at: {time.time() - start_time:.3f}s")
                        
                        last_chunk_time = chunk_start_time
                        
                        # Add text to response
                        text = chunk_data.get('text', '')
                        full_response += text
                        
                        # Print progress every 50 chunks
                        if chunk_count % 50 == 0:
                            elapsed = time.time() - start_time
                            print(f"📊 Chunk {chunk_count}: {elapsed:.3f}s elapsed, {len(full_response)} chars")
                        
                        # Check if streaming is complete
                        if chunk_data.get('finish_reason') == 'stop':
                            break
                            
                    except json.JSONDecodeError:
                        continue
            
            # Final analysis
            total_time = time.time() - start_time
            print(f"\n📈 Final Results:")
            print(f"   Total chunks: {chunk_count}")
            print(f"   Total time: {total_time:.3f}s")
            print(f"   Response length: {len(full_response)} chars")
            print(f"   Chunks per second: {chunk_count/total_time:.1f}")
            print(f"   Chars per second: {len(full_response)/total_time:.1f}")
            
            if first_chunk_time:
                time_to_first_chunk = first_chunk_time - start_time
                print(f"   Time to first chunk: {time_to_first_chunk:.3f}s")
                
                if time_to_first_chunk > 1.0:
                    print(f"   ⚠️  WARNING: Slow first chunk ({time_to_first_chunk:.3f}s)")
                else:
                    print(f"   ✅ Good first chunk timing ({time_to_first_chunk:.3f}s)")
            
        else:
            print(f"❌ Error: {response.status_code} - {response.text}")
            
    except Exception as e:
        print(f"❌ Connection error: {str(e)}")

def test_multiple_requests():
    """Test multiple requests to see if timing improves."""
    print("\n🔄 Testing Multiple Requests")
    print("=" * 50)
    
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {JWT_TOKEN}"
    }
    
    data = {
        "message": "Hi there!",
        "session_id": None
    }
    
    for i in range(3):
        print(f"\n📤 Request {i+1}/3")
        start_time = time.time()
        
        try:
            response = requests.post(
                f"{API_BASE_URL}/chat/stream",
                headers=headers,
                json=data,
                stream=True
            )
            
            if response.status_code == 200:
                chunk_count = 0
                first_chunk_received = False
                
                for line in response.iter_lines():
                    if line:
                        try:
                            chunk_data = json.loads(line.decode('utf-8'))
                            chunk_count += 1
                            
                            if not first_chunk_received:
                                first_chunk_time = time.time() - start_time
                                print(f"   First chunk: {first_chunk_time:.3f}s")
                                first_chunk_received = True
                            
                            if chunk_data.get('finish_reason') == 'stop':
                                break
                                
                        except json.JSONDecodeError:
                            continue
                
                total_time = time.time() - start_time
                print(f"   Total time: {total_time:.3f}s")
                print(f"   Total chunks: {chunk_count}")
                
            else:
                print(f"   ❌ Error: {response.status_code}")
                
        except Exception as e:
            print(f"   ❌ Error: {str(e)}")
        
        # Wait between requests
        if i < 2:
            print("   ⏳ Waiting 2 seconds...")
            time.sleep(2)

def test_database_connection():
    """Test database connection speed."""
    print("\n🗄️  Testing Database Connection")
    print("=" * 50)
    
    headers = {
        "Authorization": f"Bearer {JWT_TOKEN}"
    }
    
    try:
        # Test health endpoint
        start_time = time.time()
        response = requests.get(f"{API_BASE_URL.replace('/chat', '')}/health", headers=headers)
        health_time = time.time() - start_time
        
        print(f"Health check: {health_time:.3f}s")
        
        # Test tools endpoint
        start_time = time.time()
        response = requests.get(f"{API_BASE_URL.replace('/chat', '')}/tools/", headers=headers)
        tools_time = time.time() - start_time
        
        print(f"Tools endpoint: {tools_time:.3f}s")
        
    except Exception as e:
        print(f"❌ Error testing endpoints: {str(e)}")

if __name__ == "__main__":
    print("🔍 Background Session Setup Timing Analysis")
    print("=" * 60)
    
    # Test database connection first
    test_database_connection()
    
    # Test streaming performance
    test_streaming_timing()
    
    # Test multiple requests
    test_multiple_requests()
    
    print("\n✅ Analysis complete!")
    print("\n💡 If you see slow first chunk times (>1s), the issue might be:")
    print("   - Database connection pool exhaustion")
    print("   - Redis connection issues")
    print("   - Background task queue congestion")
    print("   - Network latency to external services") 