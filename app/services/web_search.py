import logging
import asyncio
from typing import List, Dict, Any, Optional, Literal
from tavily import TavilyClient
from app.config import settings

logger = logging.getLogger(__name__)


class WebSearchService:
    """Enhanced service for performing web searches with research capabilities using Tavily Python SDK."""
    
    def __init__(self):
        self.api_key = settings.travily_api_key
        self.client = None
        
        # Initialize Tavily client if API key is available
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize the Tavily client with proper error handling."""
        if self.api_key and self.api_key != "dummy_key":
            try:
                self.client = TavilyClient(api_key=self.api_key)
                logger.info("Tavily client initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize Tavily client: {e}")
                self.client = None
        else:
            logger.warning("Tavily API key not configured - web search will not work")
            logger.warning("Please set TRAVILY_API_KEY in your .env file")
    
    def _ensure_client(self):
        """Ensure the Tavily client is initialized, reinitialize if needed."""
        if not self.client and self.api_key and self.api_key != "dummy_key":
            logger.info("Reinitializing Tavily client...")
            self._initialize_client()
        return self.client is not None
    
    async def search(
        self, 
        query: str, 
        max_results: int = 5,
        search_depth: Literal["basic", "advanced"] = "basic",
        include_answer: bool = False,
        time_range: Optional[str] = None,
        include_domains: Optional[List[str]] = None,
        exclude_domains: Optional[List[str]] = None,
        include_images: bool = False
    ) -> List[Dict[str, Any]]:
        """
        Perform a web search using Tavily Search API.
        
        Args:
            query: Search query
            max_results: Maximum number of results to return
            search_depth: "basic" for quick results, "advanced" for deep research
            include_answer: Include AI-generated answer
            time_range: Time range filter ("day", "week", "month", "year")
            include_domains: List of domains to include in search
            exclude_domains: List of domains to exclude from search
            include_images: Include image results
            
        Returns:
            List of search results with title, snippet, URL, and additional data
        """
        if not self._ensure_client():
            logger.warning("Tavily client not initialized - returning empty results")
            return []
        
        try:
            # Prepare search parameters
            search_params = {
                "query": query,
                "search_depth": search_depth,
                "max_results": max_results,
                "include_answer": include_answer,
                "include_images": include_images
            }
            
            # Add optional parameters
            if time_range:
                search_params["time_period"] = time_range
            if include_domains:
                search_params["include_domains"] = include_domains
            if exclude_domains:
                search_params["exclude_domains"] = exclude_domains
            
            logger.info(f"Performing Tavily search: {query} (depth: {search_depth})")
            
            # Execute search
            response = await asyncio.to_thread(self.client.search, **search_params)
            
            results = []
            
            # Process search results
            if "results" in response:
                for item in response["results"]:
                    result = {
                        "title": item.get("title", ""),
                        "snippet": item.get("content", ""),
                        "url": item.get("url", ""),
                        "source": "tavily_search",
                        "search_depth": search_depth
                    }
                    
                    # Add additional metadata
                    if "published_date" in item:
                        result["published_date"] = item["published_date"]
                    if "score" in item:
                        result["relevance_score"] = item["score"]
                    
                    results.append(result)
            
            # Add AI-generated answer if available
            if include_answer and "answer" in response:
                results.append({
                    "title": "AI-Generated Answer",
                    "snippet": response["answer"],
                    "url": "",
                    "source": "tavily_ai_answer",
                    "search_depth": search_depth,
                    "is_ai_answer": True
                })
            
            logger.info(f"Tavily search completed: {len(results)} results for query: {query}")
            return results
            
        except Exception as e:
            logger.error(f"Tavily search failed: {e}")
            return []
    
    async def extract_content(self, url: str) -> Dict[str, Any]:
        """
        Extract content from a specific URL using Tavily Extract API.
        
        Args:
            url: URL to extract content from
            
        Returns:
            Extracted content and metadata
        """
        if not self._ensure_client():
            logger.warning("Tavily client not initialized - cannot extract content")
            return {}
        
        try:
            logger.info(f"Extracting content from: {url}")
            
            response = await asyncio.to_thread(
                self.client.extract,
                urls=[url]
            )
            
            logger.info(f"Extract response type: {type(response)}")
            logger.info(f"Extract response: {response}")
            
            # Handle the response structure
            if response and isinstance(response, list) and len(response) > 0:
                extracted_data = response[0]  # Get first result
                logger.info(f"Extracted data: {extracted_data}")
                return {
                    "url": url,
                    "title": extracted_data.get("title", ""),
                    "content": extracted_data.get("content", ""),
                    "text": extracted_data.get("text", ""),
                    "source": "tavily_extract",
                    "extraction_success": True
                }
            else:
                logger.warning(f"No content extracted from {url}, response: {response}")
                return {
                    "url": url,
                    "extraction_success": False,
                    "error": "No content extracted"
                }
            
        except Exception as e:
            logger.error(f"Content extraction failed for {url}: {e}")
            return {
                "url": url,
                "extraction_success": False,
                "error": str(e)
            }
    
    async def deep_research(
        self, 
        query: str, 
        max_results: int = 10,
        time_range: Optional[str] = None,
        include_domains: Optional[List[str]] = None,
        exclude_domains: Optional[List[str]] = None,
        extract_top_results: bool = True,
        max_extractions: int = 3
    ) -> List[Dict[str, Any]]:
        """
        Perform deep research with advanced Tavily features including content extraction.
        
        Args:
            query: Research query
            max_results: Maximum number of search results
            time_range: Time range filter for recent information
            include_domains: Specific domains to include
            exclude_domains: Domains to exclude
            extract_top_results: Whether to extract content from top results
            max_extractions: Maximum number of URLs to extract content from
            
        Returns:
            Comprehensive research results
        """
        logger.info(f"Starting deep research on: {query}")
        
        # Step 1: Perform advanced search
        search_results = await self.search(
            query=query,
            max_results=max_results,
            search_depth="advanced",
            include_answer=True,
            time_range=time_range,
            include_domains=include_domains,
            exclude_domains=exclude_domains
        )
        
        all_results = search_results.copy()
        
        # Step 2: Extract content from top results if requested
        if extract_top_results and search_results:
            extraction_tasks = []
            urls_to_extract = []
            
            # Get unique URLs from search results (excluding AI answers)
            for result in search_results:
                if result.get("url") and not result.get("is_ai_answer"):
                    urls_to_extract.append(result["url"])
                    if len(urls_to_extract) >= max_extractions:
                        break
            
            # Create extraction tasks
            for url in urls_to_extract:
                extraction_tasks.append(self.extract_content(url))
            
            # Execute extractions concurrently
            if extraction_tasks:
                logger.info(f"Extracting content from {len(extraction_tasks)} URLs")
                extraction_results = await asyncio.gather(*extraction_tasks, return_exceptions=True)
                
                for result in extraction_results:
                    if isinstance(result, dict) and result.get("extraction_success"):
                        all_results.append(result)
        
        logger.info(f"Deep research completed: {len(all_results)} total results")
        return all_results
    
    async def research_query(self, base_query: str, research_type: str = "comprehensive") -> List[Dict[str, Any]]:
        """
        Perform comprehensive research with multiple related searches using advanced features.
        
        Args:
            base_query: The main research topic
            research_type: Type of research ("comprehensive" or "focused")
            
        Returns:
            List of research results from multiple searches
        """
        logger.info(f"Starting {research_type} research on: {base_query}")
        
        all_results = []
        
        # Generate research queries based on the base query
        research_queries = self._generate_research_queries(base_query, research_type)
        
        for i, query in enumerate(research_queries):
            logger.info(f"Research query {i+1}/{len(research_queries)}: {query}")
            
            # Use advanced search for comprehensive research
            if research_type == "comprehensive":
                results = await self.deep_research(query, max_results=5, extract_top_results=True)
            else:
                results = await self.search(query, max_results=3, search_depth="basic", include_answer=True)
            
            all_results.extend(results)
            
            # Add small delay between searches to be respectful to APIs
            if i < len(research_queries) - 1:
                await asyncio.sleep(1.0)
        
        # Remove duplicates based on URL
        unique_results = []
        seen_urls = set()
        for result in all_results:
            if result.get("url") not in seen_urls:
                unique_results.append(result)
                seen_urls.add(result.get("url"))
        
        logger.info(f"Research completed: {len(unique_results)} unique results from {len(research_queries)} queries")
        return unique_results
    
    async def search_current_events(self, topic: str, time_range: str = "week") -> List[Dict[str, Any]]:
        """Search for current events related to a topic with time filtering."""
        query = f"latest news {topic}"
        return await self.search(
            query, 
            max_results=5, 
            search_depth="advanced",
            include_answer=True,
            time_range=time_range
        )
    
    async def search_weather(self, location: str) -> List[Dict[str, Any]]:
        """Search for weather information."""
        query = f"current weather {location}"
        return await self.search(
            query, 
            max_results=3, 
            search_depth="basic",
            time_range="day"
        )
    
    async def search_stock_price(self, symbol: str) -> List[Dict[str, Any]]:
        """Search for stock price information."""
        query = f"current stock price {symbol}"
        return await self.search(
            query, 
            max_results=3, 
            search_depth="basic",
            time_range="day"
        )
    
    async def search_academic(self, topic: str) -> List[Dict[str, Any]]:
        """Search for academic/research information with academic domains."""
        query = f"{topic} research paper study"
        academic_domains = [
            "scholar.google.com",
            "arxiv.org",
            "researchgate.net",
            "academia.edu",
            "jstor.org",
            "sciencedirect.com",
            "ieee.org",
            "acm.org"
        ]
        return await self.search(
            query, 
            max_results=5, 
            search_depth="advanced",
            include_domains=academic_domains
        )
    
    async def search_technical(self, topic: str) -> List[Dict[str, Any]]:
        """Search for technical documentation and guides."""
        query = f"{topic} technical documentation guide tutorial"
        tech_domains = [
            "github.com",
            "stackoverflow.com",
            "docs.python.org",
            "developer.mozilla.org",
            "kubernetes.io",
            "docker.com"
        ]
        return await self.search(
            query, 
            max_results=5, 
            search_depth="advanced",
            include_domains=tech_domains
        )
    
    async def search_news(self, topic: str, time_range: str = "week") -> List[Dict[str, Any]]:
        """Search for news articles with time filtering."""
        query = f"news {topic}"
        news_domains = [
            "reuters.com",
            "bloomberg.com",
            "cnn.com",
            "bbc.com",
            "nytimes.com",
            "wsj.com"
        ]
        return await self.search(
            query,
            max_results=5,
            search_depth="advanced",
            time_range=time_range,
            include_domains=news_domains,
            include_answer=True
        )
    
    def _generate_research_queries(self, base_query: str, research_type: str) -> List[str]:
        """
        Generate multiple research queries for comprehensive research.
        
        Args:
            base_query: The main topic
            research_type: Type of research ("comprehensive" or "focused")
            
        Returns:
            List of search queries to perform
        """
        queries = []
        
        if research_type == "comprehensive":
            # Comprehensive research with multiple angles
            queries = [
                f"{base_query} latest news",
                f"{base_query} recent developments",
                f"{base_query} current trends",
                f"{base_query} analysis",
                f"{base_query} expert opinions",
                f"{base_query} research studies",
                f"{base_query} future outlook",
                f"{base_query} challenges",
                f"{base_query} opportunities",
                f"{base_query} best practices"
            ]
        else:  # focused
            # Focused research with fewer, more targeted queries
            queries = [
                f"{base_query} overview",
                f"{base_query} current status"
            ]
        
        return queries


# Global web search service instance
web_search_service = WebSearchService() 