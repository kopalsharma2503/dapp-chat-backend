#!/usr/bin/env python3
"""
Streaming Smoothness Test Script

This script tests streaming responses and creates a detailed table showing
chunk timing to analyze smoothness of the streaming output.
"""

import asyncio
import aiohttp
import time
import json
import logging
from typing import Dict, List, Tuple
from dataclasses import dataclass
from datetime import datetime
import pandas as pd

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuration
API_BASE_URL = "http://localhost:8000/api/v1"
JWT_TOKEN = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJmMDBlMzA0OS05YjE3LTQzMzktOTlhNy04MWJhMTg3ZDNjODEiLCJpYXQiOjE3NTE1Nzg4NjUsImV4cCI6MTc1MTU4MjQ2NSwiaHR0cHM6Ly9oYXN1cmEuaW8vand0L2NsYWltcyI6eyJ4LWhhc3VyYS1hbGxvd2VkLXJvbGVzIjpbInVzZXIiXSwieC1oYXN1cmEtZGVmYXVsdC1yb2xlIjoidXNlciIsIngtaGFzdXJhLXVzZXItaWQiOiJmMDBlMzA0OS05YjE3LTQzMzktOTlhNy04MWJhMTg3ZDNjODEifX0.NlV9E16jMSLNCN9al_br_TPXUEoBSKF1CclivH9msmY"

@dataclass
class ChunkData:
    """Data class to store chunk information."""
    chunk_number: int
    text: str
    timestamp: float
    chunk_start_time: float
    chunk_delay: float
    time_since_start: float
    time_since_previous: float
    text_length: int

class StreamingSmoothnessTester:
    def __init__(self, api_base_url: str, jwt_token: str):
        self.api_base_url = api_base_url
        self.headers = {
            "Authorization": f"Bearer {jwt_token}",
            "Content-Type": "text/event-stream"
        }
        
    async def test_streaming_smoothness(self, message: str, test_name: str = "Smoothness Test") -> Dict:
        """Test streaming smoothness and collect detailed chunk timing data."""
        url = f"{self.api_base_url}/chat/stream"
        
        logger.info(f"Testing streaming smoothness: {test_name}")
        logger.info(f"Message: {message}")
        
        start_time = time.time()
        chunks: List[ChunkData] = []
        full_response = ""
        last_chunk_time = start_time
        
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
                                current_time = time.time()
                                
                                if data.get('text') is not None:
                                    text = data.get('text', '')
                                    full_response += text
                                    
                                    # Calculate timing information
                                    chunk_start_time = data.get('chunk_start_time', current_time)
                                    chunk_delay = data.get('chunk_delay', 0.001)
                                    time_since_start = current_time - start_time
                                    time_since_previous = current_time - last_chunk_time
                                    
                                    chunk_data = ChunkData(
                                        chunk_number=data.get('chunk_number', len(chunks) + 1),
                                        text=text,
                                        timestamp=current_time,
                                        chunk_start_time=chunk_start_time,
                                        chunk_delay=chunk_delay,
                                        time_since_start=time_since_start,
                                        time_since_previous=time_since_previous,
                                        text_length=len(text)
                                    )
                                    chunks.append(chunk_data)
                                    last_chunk_time = current_time
                                    
                                    # Log chunk in real-time
                                    logger.info(f"Chunk {chunk_data.chunk_number}: '{text}' (delay: {chunk_data.time_since_previous:.3f}s)")
                                
                                if data.get('finish_reason') == 'stop':
                                    break
                                    
                            except json.JSONDecodeError:
                                continue
        
        except Exception as e:
            logger.error(f"Error testing streaming smoothness: {e}")
            return {
                "success": False,
                "error": str(e),
                "chunks": [],
                "full_response": "",
                "total_time": 0,
                "total_chunks": 0
            }
        
        total_time = time.time() - start_time
        
        return {
            "success": True,
            "chunks": chunks,
            "full_response": full_response,
            "total_time": total_time,
            "total_chunks": len(chunks),
            "test_name": test_name
        }
    
    def generate_smoothness_report(self, results: List[Dict]) -> str:
        """Generate a detailed smoothness analysis report."""
        report = []
        report.append("# Streaming Smoothness Analysis Report")
        report.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("")
        
        for result in results:
            if not result["success"]:
                report.append(f"## {result.get('test_name', 'Test')} - FAILED")
                report.append(f"**Error**: {result['error']}")
                report.append("")
                continue
            
            report.append(f"## {result['test_name']}")
            report.append("")
            
            # Summary statistics
            chunks = result["chunks"]
            total_time = result["total_time"]
            total_chunks = result["total_chunks"]
            
            if chunks:
                # Calculate timing statistics
                delays = [chunk.time_since_previous for chunk in chunks[1:]]  # Skip first chunk
                avg_delay = sum(delays) / len(delays) if delays else 0
                min_delay = min(delays) if delays else 0
                max_delay = max(delays) if delays else 0
                
                report.append("### Summary Statistics")
                report.append(f"- **Total Time**: {total_time:.3f}s")
                report.append(f"- **Total Chunks**: {total_chunks}")
                report.append(f"- **Average Delay Between Chunks**: {avg_delay:.3f}s")
                report.append(f"- **Min Delay**: {min_delay:.3f}s")
                report.append(f"- **Max Delay**: {max_delay:.3f}s")
                report.append(f"- **Response Length**: {len(result['full_response'])} chars")
                report.append("")
                
                # Smoothness assessment
                if avg_delay <= 0.01:
                    smoothness = "Excellent"
                elif avg_delay <= 0.05:
                    smoothness = "Good"
                elif avg_delay <= 0.1:
                    smoothness = "Fair"
                else:
                    smoothness = "Poor"
                
                report.append(f"### Smoothness Assessment: **{smoothness}**")
                report.append("")
                
                # Detailed chunk table
                report.append("### Detailed Chunk Timing Table")
                report.append("")
                report.append("| Chunk | Text | Length | Time Since Start | Delay | Cumulative Text |")
                report.append("|-------|------|--------|------------------|-------|-----------------|")
                
                cumulative_text = ""
                for chunk in chunks:
                    cumulative_text += chunk.text
                    report.append(
                        f"| {chunk.chunk_number} | `{chunk.text}` | {chunk.text_length} | "
                        f"{chunk.time_since_start:.3f}s | {chunk.time_since_previous:.3f}s | "
                        f"`{cumulative_text[:30]}{'...' if len(cumulative_text) > 30 else ''}` |"
                    )
                
                report.append("")
                
                # Response preview
                report.append("### Full Response Preview")
                report.append("```")
                report.append(result['full_response'])
                report.append("```")
                report.append("")
                
                # Timing analysis
                report.append("### Timing Analysis")
                report.append("")
                
                if len(chunks) > 1:
                    # Calculate consistency
                    delay_variance = sum((d - avg_delay) ** 2 for d in delays) / len(delays) if delays else 0
                    delay_std = delay_variance ** 0.5
                    
                    report.append(f"- **Delay Consistency**: {delay_std:.3f}s standard deviation")
                    report.append(f"- **Consistency Rating**: {'Excellent' if delay_std < 0.01 else 'Good' if delay_std < 0.05 else 'Fair' if delay_std < 0.1 else 'Poor'}")
                    
                    # Identify any gaps
                    gaps = [d for d in delays if d > 0.1]
                    if gaps:
                        report.append(f"- **Gaps Detected**: {len(gaps)} chunks with delays > 0.1s")
                        report.append(f"- **Largest Gap**: {max(gaps):.3f}s")
                    else:
                        report.append("- **Gaps Detected**: None (all delays < 0.1s)")
                
                report.append("")
            else:
                report.append("**No chunks received**")
                report.append("")
        
        return "\n".join(report)
    
    def generate_csv_report(self, results: List[Dict]) -> str:
        """Generate CSV report for detailed analysis."""
        csv_lines = []
        csv_lines.append("test_name,chunk_number,text,text_length,timestamp,chunk_start_time,chunk_delay,time_since_start,time_since_previous")
        
        for result in results:
            if result["success"]:
                for chunk in result["chunks"]:
                    csv_lines.append(
                        f"{result['test_name']},{chunk.chunk_number},\"{chunk.text}\",{chunk.text_length},"
                        f"{chunk.timestamp},{chunk.chunk_start_time},{chunk.chunk_delay},"
                        f"{chunk.time_since_start},{chunk.time_since_previous}"
                    )
        
        return "\n".join(csv_lines)


async def main():
    """Main test function."""
    logger.info("🚀 Starting Streaming Smoothness Tests")
    
    # Initialize tester
    tester = StreamingSmoothnessTester(API_BASE_URL, JWT_TOKEN)
    
    # Test configurations
    test_configs = [
        {
            "name": "Short Message Test",
            "message": "Say hello"
        },
        {
            "name": "Medium Message Test", 
            "message": "Tell me a short story about a robot learning to paint"
        },
        {
            "name": "Long Message Test",
            "message": "Write a detailed explanation of how neural networks work, including the mathematics behind backpropagation and gradient descent. Include examples and practical applications."
        }
    ]
    
    results = []
    
    # Run tests
    for config in test_configs:
        result = await tester.test_streaming_smoothness(config["message"], config["name"])
        results.append(result)
        
        if result["success"]:
            logger.info(f"✅ {config['name']}: {result['total_chunks']} chunks in {result['total_time']:.3f}s")
        else:
            logger.error(f"❌ {config['name']}: {result['error']}")
    
    # Generate reports
    report = tester.generate_smoothness_report(results)
    csv_report = tester.generate_csv_report(results)
    
    # Display report
    print("\n" + "="*80)
    print(report)
    print("="*80)
    
    # Save reports to files
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    with open(f"streaming_smoothness_report_{timestamp}.md", "w") as f:
        f.write(report)
    
    with open(f"streaming_smoothness_report_{timestamp}.csv", "w") as f:
        f.write(csv_report)
    
    logger.info(f"📊 Smoothness reports saved:")
    logger.info(f"   - streaming_smoothness_report_{timestamp}.md")
    logger.info(f"   - streaming_smoothness_report_{timestamp}.csv")


if __name__ == "__main__":
    # Check if JWT token is set
    if JWT_TOKEN == "your_jwt_token_here":
        print("⚠️  Please set your JWT token in the script before running tests")
        print("   You can get a token by running the authentication flow")
        exit(1)
    
    # Run tests
    asyncio.run(main()) 