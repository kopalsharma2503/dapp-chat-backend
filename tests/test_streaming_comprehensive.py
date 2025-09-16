#!/usr/bin/env python3
"""
Comprehensive Streaming Test Script

This script tests streaming responses across all configurations and endpoints
to verify the optimizations are working correctly.
"""

import asyncio
import aiohttp
import time
import json
import logging
import statistics
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Configuration
API_BASE_URL = "http://localhost:8000/api/v1"
JWT_TOKEN = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiI4ODg5ODc0Ni1kZmJhLTQ3NjItYmRjMi1jOTE2Yjg3ZjJkODUiLCJpYXQiOjE3NTE1NzI4MTYsImV4cCI6MTc1MTU3NjQxNiwiaHR0cHM6Ly9oYXN1cmEuaW8vand0L2NsYWltcyI6eyJ4LWhhc3VyYS1hbGxvd2VkLXJvbGVzIjpbInVzZXIiXSwieC1oYXN1cmEtZGVmYXVsdC1yb2xlIjoidXNlciIsIngtaGFzdXJhLXVzZXItaWQiOiI4ODg5ODc0Ni1kZmJhLTQ3NjItYmRjMi1jOTE2Yjg3ZjJkODUifX0.lePMoDjoEOnU9mPq6O2qTbsI61D-ptJ2w1yLF5CUFXQ"

@dataclass
class TestResult:
    """Data class to store test results."""
    endpoint: str
    config: str
    success: bool
    first_chunk_time: Optional[float]
    total_time: Optional[float]
    chunks_received: int
    response_length: int
    error_message: Optional[str]
    response_preview: str
    metadata: Dict

class ComprehensiveStreamingTester:
    def __init__(self, api_base_url: str, jwt_token: str):
        self.api_base_url = api_base_url
        self.headers = {
            "Authorization": f"Bearer {jwt_token}",
            "Content-Type": "text/event-stream"
        }
        self.results: List[TestResult] = []
        
    async def test_endpoint_config(
        self, 
        endpoint: str, 
        config: str, 
        message: str,
        request_data: Dict
    ) -> TestResult:
        """Test a specific endpoint with a specific configuration."""
        url = f"{self.api_base_url}{endpoint}"
        
        logger.info(f"Testing {endpoint} with config: {config}")
        
        start_time = time.time()
        first_chunk_time = None
        total_time = None
        chunks_received = 0
        full_response = ""
        metadata = {}
        
        try:
            timeout = aiohttp.ClientTimeout(total=60, connect=10)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.post(
                    url,
                    headers=self.headers,
                    json=request_data
                ) as response:
                    response.raise_for_status()
                    
                    # Check if it's a streaming response
                    if "stream" in request_data and request_data["stream"]:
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
                                    
                                    # Store metadata
                                    if data.get('metadata'):
                                        metadata.update(data['metadata'])
                                    
                                    # Record completion time
                                    if data.get('finish_reason') == 'stop':
                                        total_time = time.time() - start_time
                                        break
                                        
                                except json.JSONDecodeError:
                                    continue
                        
                        # If we didn't get a stop signal, use current time
                        if total_time is None:
                            total_time = time.time() - start_time
                    else:
                        # Non-streaming response
                        data = await response.json()
                        total_time = time.time() - start_time
                        first_chunk_time = total_time
                        chunks_received = 1
                        full_response = data.get('message', '')
                        metadata = data.get('metadata', {})
        
        except Exception as e:
            logger.error(f"Error testing {endpoint} with config {config}: {e}")
            return TestResult(
                endpoint=endpoint,
                config=config,
                success=False,
                first_chunk_time=None,
                total_time=None,
                chunks_received=0,
                response_length=0,
                error_message=str(e),
                response_preview="",
                metadata={}
            )
        
        return TestResult(
            endpoint=endpoint,
            config=config,
            success=True,
            first_chunk_time=first_chunk_time,
            total_time=total_time,
            chunks_received=chunks_received,
            response_length=len(full_response),
            error_message=None,
            response_preview=full_response[:100] + "..." if len(full_response) > 100 else full_response,
            metadata=metadata
        )
    
    async def run_comprehensive_tests(self) -> List[TestResult]:
        """Run comprehensive tests across all endpoints and configurations."""
        logger.info("🚀 Starting Comprehensive Streaming Tests")
        
        # Test configurations
        test_configs = [
            {
                "name": "Basic Streaming",
                "data": {
                    "message": "Tell me a short story about a robot learning to paint",
                    "stream": True
                }
            },
            {
                "name": "Streaming with Web Search",
                "data": {
                    "message": "What are the latest developments in AI?",
                    "stream": True,
                    "web_search": True
                }
            },
            {
                "name": "Streaming with Limited Web Search",
                "data": {
                    "message": "What is quantum computing?",
                    "stream": True,
                    "max_web_searches": 3
                }
            },
            {
                "name": "Non-Streaming (Baseline)",
                "data": {
                    "message": "Explain machine learning in simple terms",
                    "stream": False
                }
            },
            {
                "name": "Long Message Streaming",
                "data": {
                    "message": "Write a detailed explanation of how neural networks work, including the mathematics behind backpropagation and gradient descent. Include examples and practical applications.",
                    "stream": True
                }
            },
            {
                "name": "Short Response Streaming",
                "data": {
                    "message": "Say hello",
                    "stream": True
                }
            }
        ]
        
        # Test endpoints
        endpoints = [
            "/chat/stream",
            "/chat/"
        ]
        
        # Run all test combinations
        for endpoint in endpoints:
            for config in test_configs:
                result = await self.test_endpoint_config(
                    endpoint, 
                    config["name"], 
                    config["data"]["message"],
                    config["data"]
                )
                self.results.append(result)
                
                # Log result
                if result.success:
                    logger.info(f"✅ {endpoint} - {config['name']}:")
                    logger.info(f"   First chunk: {result.first_chunk_time:.3f}s")
                    logger.info(f"   Total time: {result.total_time:.3f}s")
                    logger.info(f"   Chunks: {result.chunks_received}")
                    logger.info(f"   Length: {result.response_length} chars")
                else:
                    logger.error(f"❌ {endpoint} - {config['name']}: {result.error_message}")
        
        return self.results
    
    def generate_comprehensive_report(self) -> str:
        """Generate a comprehensive performance report."""
        report = []
        report.append("# Comprehensive Streaming Test Report")
        report.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("")
        
        # Summary statistics
        successful_results = [r for r in self.results if r.success]
        failed_results = [r for r in self.results if not r.success]
        
        report.append("## Test Summary")
        report.append(f"- **Total Tests**: {len(self.results)}")
        report.append(f"- **Successful**: {len(successful_results)}")
        report.append(f"- **Failed**: {len(failed_results)}")
        report.append(f"- **Success Rate**: {(len(successful_results) / len(self.results) * 100):.1f}%")
        report.append("")
        
        # Performance summary table
        report.append("## Performance Summary")
        report.append("")
        report.append("| Endpoint | Config | First Chunk | Total Time | Chunks | Length | Status |")
        report.append("|----------|--------|-------------|------------|--------|--------|--------|")
        
        for result in self.results:
            if result.success:
                first_chunk = f"{result.first_chunk_time:.3f}s" if result.first_chunk_time else "N/A"
                total_time = f"{result.total_time:.3f}s" if result.total_time else "N/A"
                status = "✅ Success"
            else:
                first_chunk = "N/A"
                total_time = "N/A"
                status = f"❌ {result.error_message}"
            
            report.append(f"| {result.endpoint} | {result.config} | {first_chunk} | {total_time} | {result.chunks_received} | {result.response_length} | {status} |")
        
        report.append("")
        
        # Performance analysis by endpoint
        report.append("## Performance Analysis by Endpoint")
        report.append("")
        
        for endpoint in ["/chat/stream", "/chat/"]:
            endpoint_results = [r for r in successful_results if r.endpoint == endpoint]
            if endpoint_results:
                first_chunk_times = [r.first_chunk_time for r in endpoint_results if r.first_chunk_time]
                total_times = [r.total_time for r in endpoint_results if r.total_time]
                
                report.append(f"### {endpoint}")
                if first_chunk_times:
                    report.append(f"- **First Chunk**: Avg {statistics.mean(first_chunk_times):.3f}s (Min: {min(first_chunk_times):.3f}s, Max: {max(first_chunk_times):.3f}s)")
                if total_times:
                    report.append(f"- **Total Time**: Avg {statistics.mean(total_times):.3f}s (Min: {min(total_times):.3f}s, Max: {max(total_times):.3f}s)")
                report.append(f"- **Tests**: {len(endpoint_results)} successful")
                report.append("")
        
        # Performance analysis by configuration
        report.append("## Performance Analysis by Configuration")
        report.append("")
        
        configs = ["Basic Streaming", "Streaming with Web Search", "Streaming with Limited Web Search", 
                  "Non-Streaming (Baseline)", "Long Message Streaming", "Short Response Streaming"]
        
        for config in configs:
            config_results = [r for r in successful_results if r.config == config]
            if config_results:
                first_chunk_times = [r.first_chunk_time for r in config_results if r.first_chunk_time]
                total_times = [r.total_time for r in config_results if r.total_time]
                
                report.append(f"### {config}")
                if first_chunk_times:
                    report.append(f"- **First Chunk**: Avg {statistics.mean(first_chunk_times):.3f}s (Min: {min(first_chunk_times):.3f}s, Max: {max(first_chunk_times):.3f}s)")
                if total_times:
                    report.append(f"- **Total Time**: Avg {statistics.mean(total_times):.3f}s (Min: {min(total_times):.3f}s, Max: {max(total_times):.3f}s)")
                report.append(f"- **Tests**: {len(config_results)} successful")
                report.append("")
        
        # Optimization verification
        report.append("## Optimization Verification")
        report.append("")
        
        streaming_results = [r for r in successful_results if r.endpoint == "/chat/stream"]
        non_streaming_results = [r for r in successful_results if r.endpoint == "/chat/"]
        
        if streaming_results and non_streaming_results:
            avg_streaming_first = statistics.mean([r.first_chunk_time for r in streaming_results if r.first_chunk_time])
            avg_non_streaming_total = statistics.mean([r.total_time for r in non_streaming_results if r.total_time])
            
            improvement = ((avg_non_streaming_total - avg_streaming_first) / avg_non_streaming_total) * 100
            
            report.append("### Streaming vs Non-Streaming Performance")
            report.append(f"- **Streaming First Chunk**: {avg_streaming_first:.3f}s")
            report.append(f"- **Non-Streaming Total**: {avg_non_streaming_total:.3f}s")
            report.append(f"- **Improvement**: {improvement:.1f}% faster initial response")
            report.append("")
        
        # Recommendations
        report.append("## Recommendations")
        report.append("")
        
        if streaming_results:
            avg_first_chunk = statistics.mean([r.first_chunk_time for r in streaming_results if r.first_chunk_time])
            if avg_first_chunk < 1.0:
                report.append("✅ **Excellent Performance**: Streaming responses are very fast")
                report.append("- Optimizations are working correctly")
                report.append("- Background processing is effective")
            elif avg_first_chunk < 2.0:
                report.append("⚠️ **Good Performance**: Streaming responses are reasonably fast")
                report.append("- Consider checking network latency")
                report.append("- Monitor LLM API response times")
            else:
                report.append("❌ **Performance Issues**: Streaming responses are slow")
                report.append("- Check LLM API configuration")
                report.append("- Verify network connectivity")
                report.append("- Review optimization settings")
        else:
            report.append("❌ **No Successful Streaming Tests**")
            report.append("- Check API configuration")
            report.append("- Verify JWT token")
            report.append("- Check server logs")
        
        report.append("")
        
        # Response previews
        report.append("## Response Previews")
        report.append("")
        
        for result in successful_results[:5]:  # Show first 5 successful results
            report.append(f"### {result.endpoint} - {result.config}")
            report.append(f"```")
            report.append(result.response_preview)
            report.append(f"```")
            report.append("")
        
        # Error analysis
        if failed_results:
            report.append("## Error Analysis")
            report.append("")
            for result in failed_results:
                report.append(f"### {result.endpoint} - {result.config}")
                report.append(f"**Error**: {result.error_message}")
                report.append("")
        
        return "\n".join(report)
    
    def generate_csv_report(self) -> str:
        """Generate CSV report for data analysis."""
        csv_lines = []
        csv_lines.append("endpoint,config,success,first_chunk_time,total_time,chunks_received,response_length,error_message")
        
        for result in self.results:
            csv_lines.append(
                f"{result.endpoint},{result.config},{result.success},"
                f"{result.first_chunk_time or ''},{result.total_time or ''},"
                f"{result.chunks_received},{result.response_length},"
                f"\"{result.error_message or ''}\""
            )
        
        return "\n".join(csv_lines)


async def main():
    """Main test function."""
    logger.info("🚀 Starting Comprehensive Streaming Tests")
    
    # Initialize tester
    tester = ComprehensiveStreamingTester(API_BASE_URL, JWT_TOKEN)
    
    # Run tests
    results = await tester.run_comprehensive_tests()
    
    # Generate reports
    report = tester.generate_comprehensive_report()
    csv_report = tester.generate_csv_report()
    
    # Display report
    print("\n" + "="*80)
    print(report)
    print("="*80)
    
    # Save reports to files
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    with open(f"streaming_comprehensive_report_{timestamp}.md", "w") as f:
        f.write(report)
    
    with open(f"streaming_comprehensive_report_{timestamp}.csv", "w") as f:
        f.write(csv_report)
    
    logger.info(f"📊 Comprehensive reports saved:")
    logger.info(f"   - streaming_comprehensive_report_{timestamp}.md")
    logger.info(f"   - streaming_comprehensive_report_{timestamp}.csv")


if __name__ == "__main__":
    # Check if JWT token is set
    if JWT_TOKEN == "your_jwt_token_here":
        print("⚠️  Please set your JWT token in the script before running tests")
        print("   You can get a token by running the authentication flow")
        exit(1)
    
    # Run tests
    asyncio.run(main()) 