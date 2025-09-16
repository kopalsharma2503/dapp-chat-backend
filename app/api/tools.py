import logging
from typing import Dict, Any, List
from fastapi import APIRouter, HTTPException
from app.services.tool_executor import tool_executor
from app.services.web_search import web_search_service
from app.schemas.chat import ErrorResponse

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/tools", tags=["tools"])


@router.get("/")
async def get_available_tools():
    """Get list of available tools."""
    try:
        tools = tool_executor.get_available_tools()
        
        # Add web search tools
        web_search_tools = [
            {
                "name": "deep_web_search",
                "description": "Perform deep web research with advanced Tavily features"
            },
            {
                "name": "academic_search", 
                "description": "Search academic sources and research papers"
            },
            {
                "name": "technical_search",
                "description": "Search technical documentation and guides"
            },
            {
                "name": "news_search",
                "description": "Search recent news articles with time filtering"
            },
            {
                "name": "current_events_search",
                "description": "Search for current events and recent developments"
            },
            {
                "name": "extract_content",
                "description": "Extract content from a specific URL using Tavily Extract API"
            }
        ]
        
        all_tools = tools + web_search_tools
        
        return {
            "tools": all_tools,
            "total": len(all_tools)
        }
    except Exception as e:
        logger.error(f"Error getting available tools: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{tool_name}")
async def execute_tool(tool_name: str, parameters: Dict[str, Any]):
    """Execute a specific tool with given parameters."""
    try:
        # Handle web search tools
        if tool_name in ["deep_web_search", "academic_search", "technical_search", "news_search", "current_events_search", "extract_content"]:
            result = await execute_web_search_tool(tool_name, parameters)
        else:
            result = await tool_executor.execute_tool(tool_name, parameters)
        
        if not result["success"]:
            raise HTTPException(
                status_code=400,
                detail=ErrorResponse(
                    error="Tool execution failed",
                    detail=result["error"],
                    code="TOOL_ERROR"
                ).dict()
            )
        
        return {
            "success": True,
            "tool_used": tool_name,
            "result": result["result"]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error executing tool {tool_name}: {e}")
        raise HTTPException(
            status_code=500,
            detail=ErrorResponse(
                error="Internal server error",
                detail="Failed to execute tool",
                code="INTERNAL_ERROR"
            ).dict()
        )


async def execute_web_search_tool(tool_name: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
    """Execute web search tools with advanced Tavily features."""
    try:
        query = parameters.get("query")
        if not query:
            return {
                "success": False,
                "error": "Query parameter is required"
            }
        
        if tool_name == "deep_web_search":
            results = await web_search_service.deep_research(
                query=query,
                max_results=parameters.get("max_results", 10),
                time_range=parameters.get("time_range"),
                include_domains=parameters.get("include_domains"),
                exclude_domains=parameters.get("exclude_domains")
            )
        elif tool_name == "academic_search":
            results = await web_search_service.search_academic(query)
        elif tool_name == "technical_search":
            results = await web_search_service.search_technical(query)
        elif tool_name == "news_search":
            results = await web_search_service.search_news(
                query,
                time_range=parameters.get("time_range", "week")
            )
        elif tool_name == "current_events_search":
            results = await web_search_service.search_current_events(
                query,
                time_range=parameters.get("time_range", "week")
            )
        elif tool_name == "extract_content":
            url = parameters.get("url")
            if not url:
                return {
                    "success": False,
                    "error": "URL parameter is required for content extraction"
                }
            results = await web_search_service.extract_content(url)
        else:
            return {
                "success": False,
                "error": f"Unknown web search tool: {tool_name}"
            }
        
        return {
            "success": True,
            "result": {
                "query": query,
                "results_count": len(results),
                "results": results,
                "tool_used": tool_name
            }
        }
        
    except Exception as e:
        logger.error(f"Web search tool execution failed: {e}")
        return {
            "success": False,
            "error": str(e)
        }


@router.get("/{tool_name}/help")
async def get_tool_help(tool_name: str):
    """Get help information for a specific tool."""
    try:
        tools = tool_executor.get_available_tools()
        
        # Add web search tool descriptions
        web_search_tools = [
            {
                "name": "deep_web_search",
                "description": "Perform deep web research with advanced Tavily features"
            },
            {
                "name": "academic_search", 
                "description": "Search academic sources and research papers"
            },
            {
                "name": "technical_search",
                "description": "Search technical documentation and guides"
            },
            {
                "name": "news_search",
                "description": "Search recent news articles with time filtering"
            },
            {
                "name": "current_events_search",
                "description": "Search for current events and recent developments"
            },
            {
                "name": "extract_content",
                "description": "Extract content from a specific URL using Tavily Extract API"
            }
        ]
        
        all_tools = tools + web_search_tools
        tool_info = next((tool for tool in all_tools if tool["name"] == tool_name), None)
        
        if not tool_info:
            raise HTTPException(
                status_code=404,
                detail=ErrorResponse(
                    error="Tool not found",
                    detail=f"Tool '{tool_name}' does not exist",
                    code="TOOL_NOT_FOUND"
                ).dict()
            )
        
        # Add example usage based on tool type
        examples = {
            "current_time": {
                "description": "Get current time in specified timezone",
                "parameters": {
                    "timezone_name": "Optional timezone (e.g., 'UTC', 'America/New_York')"
                },
                "example": {
                    "timezone_name": "UTC"
                }
            },
            "date_converter": {
                "description": "Convert date from one format to another",
                "parameters": {
                    "date_string": "Date string to convert",
                    "from_format": "Source format (e.g., '%Y-%m-%d')",
                    "to_format": "Target format (e.g., '%d/%m/%Y')"
                },
                "example": {
                    "date_string": "2024-01-15",
                    "from_format": "%Y-%m-%d",
                    "to_format": "%d/%m/%Y"
                }
            },
            "text_analyzer": {
                "description": "Analyze text and provide statistics",
                "parameters": {
                    "text": "Text to analyze"
                },
                "example": {
                    "text": "This is a sample text for analysis."
                }
            },
            "json_validator": {
                "description": "Validate and format JSON string",
                "parameters": {
                    "json_string": "JSON string to validate"
                },
                "example": {
                    "json_string": '{"name": "John", "age": 30}'
                }
            },
            "url_extractor": {
                "description": "Extract URLs from text",
                "parameters": {
                    "text": "Text containing URLs"
                },
                "example": {
                    "text": "Visit https://example.com for more information."
                }
            },
            "deep_web_search": {
                "description": "Perform deep web research with advanced Tavily features including raw content and AI answers",
                "parameters": {
                    "query": "Search query",
                    "max_results": "Maximum number of results (default: 10)",
                    "time_range": "Time range filter: 'day', 'week', 'month', 'year'",
                    "include_domains": "List of domains to include",
                    "exclude_domains": "List of domains to exclude"
                },
                "example": {
                    "query": "artificial intelligence trends 2024",
                    "max_results": 10,
                    "time_range": "month"
                }
            },
            "academic_search": {
                "description": "Search academic sources and research papers from scholarly databases",
                "parameters": {
                    "query": "Academic search query"
                },
                "example": {
                    "query": "machine learning neural networks"
                }
            },
            "technical_search": {
                "description": "Search technical documentation and guides from developer resources",
                "parameters": {
                    "query": "Technical search query"
                },
                "example": {
                    "query": "Python async programming"
                }
            },
            "news_search": {
                "description": "Search recent news articles with time filtering from major news sources",
                "parameters": {
                    "query": "News search query",
                    "time_range": "Time range filter: 'day', 'week', 'month', 'year' (default: 'week')"
                },
                "example": {
                    "query": "climate change policy",
                    "time_range": "week"
                }
            },
            "current_events_search": {
                "description": "Search for current events and recent developments with time filtering",
                "parameters": {
                    "query": "Current events search query",
                    "time_range": "Time range filter: 'day', 'week', 'month', 'year' (default: 'week')"
                },
                "example": {
                    "query": "space exploration",
                    "time_range": "week"
                }
            },
            "extract_content": {
                "description": "Extract content from a specific URL using Tavily Extract API",
                "parameters": {
                    "url": "URL to extract content from"
                },
                "example": {
                    "url": "https://example.com/article"
                }
            }
        }
        
        return {
            "tool": tool_info,
            "help": examples.get(tool_name, {
                "description": tool_info["description"],
                "parameters": "See tool documentation",
                "example": {}
            })
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting tool help for {tool_name}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/config-test")
async def test_configuration():
    """Test configuration loading for debugging purposes."""
    import os
    from app.config import settings
    
    config_info = {
        "environment_variables": {
            "TRAVILY_API_KEY": os.getenv('TRAVILY_API_KEY', 'NOT SET'),
            "LLM_API_KEY": os.getenv('LLM_API_KEY', 'NOT SET')
        },
        "pydantic_settings": {
            "travily_api_key": "CONFIGURED" if settings.travily_api_key else "NOT CONFIGURED",
            "llm_api_key": "CONFIGURED" if settings.llm_api_key else "NOT CONFIGURED"
        },
        "web_search_service": {
            "api_key": "CONFIGURED" if web_search_service.api_key else "NOT CONFIGURED",
            "client_initialized": web_search_service.client is not None
        },
        "file_check": {
            "env_file_exists": os.path.exists('.env'),
            "env_file_has_travily_key": False
        }
    }
    
    # Check .env file content
    if os.path.exists('.env'):
        with open('.env', 'r') as f:
            content = f.read()
            config_info["file_check"]["env_file_has_travily_key"] = 'TRAVILY_API_KEY' in content
    
    return config_info 