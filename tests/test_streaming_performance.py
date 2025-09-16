#!/usr/bin/env python3
"""
Streaming Performance Test Script

This script tests the performance of different streaming endpoints to measure
the improvements in initial response times.
"""

import asyncio
import aiohttp
import time
import json
import logging
from typing import Dict, List, Tuple

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuration
API_BASE_URL = "http://localhost:8000/api/v1"
TEST_MESSAGE = "Tell me a short story about a robot learning to paint"
JWT_TOKEN = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiI4ODg5ODc0Ni1kZmJhLTQ3NjItYmRjMi1jOTE2Yjg3ZjJkODUiLCJpYXQiOjE3NTE1NzI4MTYsImV4cCI6MTc1MTU3NjQxNiwiaHR0cHM6Ly9oYXN1cmEuaW8vand0L2NsYWltcyI6eyJ4LWhhc3VyYS1hbGxvd2VkLXJvbGVzIjpbInVzZXIiXSwieC1oYXN1cmEtZGVmYXVsdC1yb2xlIjoidXNlciIsIngtaGFzdXJhLXVzZXItaWQiOiI4ODg5ODc0Ni1kZmJhLTQ3NjItYmRjMi1jOTE2Yjg3ZjJkODUifX0.lePMoDjoEOnU9mPq6O2qTbsI61D-ptJ2w1yLF5CUFXQ"  # Replace with actual token

class StreamingPerformanceTester:
    def __init__(self, api_base_url: str, jwt_token: str):
        self.api_base_url = api_base_url
        self.headers = {
            "Authorization": f"Bearer {jwt_token}",
            "Content-Type": "text/event-stream"
        }
        self.results = {}
    
    async def test_endpoint(self, endpoint: str, message: str) -> Dict:
        """Test a specific streaming endpoint and measure performance."""
        url = f"{self.api_base_url}{endpoint}"
        
        logger.info(f"Testing endpoint: {endpoint}")
        
        start_time = time.time()
        first_chunk_time = None
        full_response_time = None
        chunks_received = 0
        full_response = ""
        
        try:
            timeout = aiohttp.ClientTimeout(total=60, connect=10)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.post(
                    url,
                    headers=self.headers,
                    json={"message": message, "stream": True}
                ) as response:
                    response.raise_for_status()
                    
                    async for line in response.content:
                        line = line.decode('utf-8').strip()
                        if line:
                            try:
                                data = json.loads(line)
                                chunks_received += 1
                                
                                # Record first chunk time
                                if first_chunk_time is None:
                                    first_chunk_time = time.time() - start_time
                                
                                if data.get('text'):
                                    full_response += data['text']
                                
                                # Record completion time
                                if data.get('finish_reason') == 'stop':
                                    full_response_time = time.time() - start_time
                                    break
                                    
                            except json.JSONDecodeError:
                                continue
                    
                    # If we didn't get a stop signal, use current time
                    if full_response_time is None:
                        full_response_time = time.time() - start_time
        
        except Exception as e:
            logger.error(f"Error testing {endpoint}: {e}")
            return {
                "success": False,
                "error": str(e),
                "first_chunk_time": None,
                "full_response_time": None,
                "chunks_received": 0,
                "response_length": 0
            }
        
        return {
            "success": True,
            "first_chunk_time": first_chunk_time,
            "full_response_time": full_response_time,
            "chunks_received": chunks_received,
            "response_length": len(full_response),
            "response_preview": full_response[:100] + "..." if len(full_response) > 100 else full_response
        }
    
    async def run_performance_tests(self, message: str) -> Dict:
        """Run performance tests on all streaming endpoints."""
        endpoints = [
            "/chat/stream",
            "/chat/"  # Non-streaming for comparison
        ]
        
        logger.info("Starting streaming performance tests...")
        
        for endpoint in endpoints:
            result = await self.test_endpoint(endpoint, message)
            self.results[endpoint] = result
            
            if result["success"]:
                logger.info(f"✅ {endpoint}:")
                logger.info(f"   First chunk: {result['first_chunk_time']:.3f}s")
                logger.info(f"   Total time: {result['full_response_time']:.3f}s")
                logger.info(f"   Chunks: {result['chunks_received']}")
                logger.info(f"   Length: {result['response_length']} chars")
            else:
                logger.error(f"❌ {endpoint}: {result['error']}")
        
        return self.results
    
    def generate_report(self) -> str:
        """Generate a performance comparison report."""
        report = []
        report.append("# Streaming Performance Test Report")
        report.append("")
        
        # Summary table
        report.append("## Performance Summary")
        report.append("")
        report.append("| Endpoint | First Chunk | Total Time | Chunks | Length | Status |")
        report.append("|----------|-------------|------------|--------|--------|--------|")
        
        for endpoint, result in self.results.items():
            if result["success"]:
                first_chunk = f"{result['first_chunk_time']:.3f}s" if result['first_chunk_time'] else "N/A"
                total_time = f"{result['full_response_time']:.3f}s" if result['full_response_time'] else "N/A"
                status = "✅ Success"
            else:
                first_chunk = "N/A"
                total_time = "N/A"
                status = f"❌ {result['error']}"
            
            report.append(f"| {endpoint} | {first_chunk} | {total_time} | {result['chunks_received']} | {result['response_length']} | {status} |")
        
        report.append("")
        
        # Performance analysis
        report.append("## Performance Analysis")
        report.append("")
        
        successful_results = {k: v for k, v in self.results.items() if v["success"]}
        
        if len(successful_results) >= 2:
            # Compare streaming endpoints
            streaming_endpoints = [k for k in successful_results.keys() if "stream" in k]
            if len(streaming_endpoints) >= 2:
                fastest = min(streaming_endpoints, key=lambda x: successful_results[x]['first_chunk_time'] or float('inf'))
                fastest_time = successful_results[fastest]['first_chunk_time']
                
                report.append(f"### Fastest Initial Response")
                report.append(f"- **Endpoint**: {fastest}")
                report.append(f"- **Time**: {fastest_time:.3f}s")
                report.append("")
                
                # Improvement analysis
                for endpoint in streaming_endpoints:
                    if endpoint != fastest:
                        time_diff = (successful_results[endpoint]['first_chunk_time'] or 0) - fastest_time
                        improvement = (time_diff / (successful_results[endpoint]['first_chunk_time'] or 1)) * 100
                        report.append(f"- **{endpoint}**: {time_diff:.3f}s slower ({improvement:.1f}% improvement potential)")
        
        report.append("")
        report.append("## Recommendations")
        report.append("")
        
        if "/chat/stream" in successful_results:
            report.append("✅ **Use `/chat/stream` for optimized performance**")
            report.append("- Fast initial response with background processing")
            report.append("- Minimal initial delay")
            report.append("- Background processing for non-critical operations")
        else:
            report.append("⚠️ **Streaming endpoint not available**")
            report.append("- Check if endpoint is enabled in configuration")
            report.append("- Verify server is running with latest code")
        
        report.append("")
        report.append("## Response Previews")
        report.append("")
        
        for endpoint, result in successful_results.items():
            report.append(f"### {endpoint}")
            report.append(f"```")
            report.append(result['response_preview'])
            report.append(f"```")
            report.append("")
        
        return "\n".join(report)


async def main():
    """Main test function."""
    logger.info("🚀 Starting Streaming Performance Tests")
    
    # Initialize tester
    tester = StreamingPerformanceTester(API_BASE_URL, JWT_TOKEN)
    
    # Run tests
    results = await tester.run_performance_tests(TEST_MESSAGE)
    
    # Generate and display report
    report = tester.generate_report()
    print("\n" + "="*80)
    print(report)
    print("="*80)
    
    # Save report to file
    with open("streaming_performance_report.md", "w") as f:
        f.write(report)
    
    logger.info("📊 Performance report saved to 'streaming_performance_report.md'")


if __name__ == "__main__":
    # Check if JWT token is set
    if JWT_TOKEN == "your_jwt_token_here":
        print("⚠️  Please set your JWT token in the script before running tests")
        print("   You can get a token by running the authentication flow")
        exit(1)
    
    # Run tests
    asyncio.run(main()) 