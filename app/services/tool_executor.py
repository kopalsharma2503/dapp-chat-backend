import logging
import math
import re
from typing import Dict, Any, Optional, List
from datetime import datetime, timezone
import json

logger = logging.getLogger(__name__)


class ToolExecutor:
    """Service for executing various tools that can be used by the LLM."""
    
    def __init__(self):
        self.available_tools = {
            "current_time": self.get_current_time,
            "date_converter": self.convert_date,
            "text_analyzer": self.analyze_text,
            "json_validator": self.validate_json,
            "url_extractor": self.extract_urls,
        }
    
    async def execute_tool(self, tool_name: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute a tool with given parameters.
        
        Args:
            tool_name: Name of the tool to execute
            parameters: Parameters for the tool
            
        Returns:
            Result of the tool execution
        """
        if tool_name not in self.available_tools:
            return {
                "success": False,
                "error": f"Tool '{tool_name}' not found",
                "available_tools": list(self.available_tools.keys())
            }
        
        try:
            result = await self.available_tools[tool_name](**parameters)
            return {
                "success": True,
                "result": result,
                "tool_used": tool_name
            }
        except Exception as e:
            logger.error(f"Error executing tool {tool_name}: {e}")
            return {
                "success": False,
                "error": str(e),
                "tool_used": tool_name
            }
    
    
    async def get_current_time(self, timezone_name: Optional[str] = None) -> Dict[str, Any]:
        """Get current time in specified timezone."""
        try:
            if timezone_name:
                import pytz
                tz = pytz.timezone(timezone_name)
                current_time = datetime.now(tz)
            else:
                current_time = datetime.now(timezone.utc)
            
            return {
                "current_time": current_time.isoformat(),
                "timezone": timezone_name or "UTC",
                "timestamp": current_time.timestamp()
            }
        except Exception as e:
            raise ValueError(f"Invalid timezone: {e}")
    
    async def convert_date(self, date_string: str, from_format: str, to_format: str) -> Dict[str, Any]:
        """Convert date from one format to another."""
        try:
            parsed_date = datetime.strptime(date_string, from_format)
            converted_date = parsed_date.strftime(to_format)
            
            return {
                "original_date": date_string,
                "converted_date": converted_date,
                "from_format": from_format,
                "to_format": to_format
            }
        except Exception as e:
            raise ValueError(f"Date conversion failed: {e}")
    
    async def analyze_text(self, text: str) -> Dict[str, Any]:
        """Analyze text and provide statistics."""
        try:
            words = text.split()
            characters = len(text)
            word_count = len(words)
            sentence_count = len(re.split(r'[.!?]+', text))
            paragraph_count = len([p for p in text.split('\n\n') if p.strip()])
            
            # Calculate average word length
            avg_word_length = sum(len(word) for word in words) / word_count if word_count > 0 else 0
            
            return {
                "character_count": characters,
                "word_count": word_count,
                "sentence_count": sentence_count,
                "paragraph_count": paragraph_count,
                "average_word_length": round(avg_word_length, 2),
                "reading_time_minutes": round(word_count / 200, 2)  # Assuming 200 words per minute
            }
        except Exception as e:
            raise ValueError(f"Text analysis failed: {e}")
    
    async def validate_json(self, json_string: str) -> Dict[str, Any]:
        """Validate and format JSON string."""
        try:
            parsed_json = json.loads(json_string)
            formatted_json = json.dumps(parsed_json, indent=2)
            
            return {
                "is_valid": True,
                "formatted_json": formatted_json,
                "type": type(parsed_json).__name__
            }
        except json.JSONDecodeError as e:
            return {
                "is_valid": False,
                "error": str(e),
                "position": e.pos
            }
    
    async def extract_urls(self, text: str) -> Dict[str, Any]:
        """Extract URLs from text."""
        try:
            url_pattern = r'https?://(?:[-\w.])+(?:[:\d]+)?(?:/(?:[\w/_.])*(?:\?(?:[\w&=%.])*)?(?:#(?:[\w.])*)?)?'
            urls = re.findall(url_pattern, text)
            
            return {
                "urls_found": len(urls),
                "urls": urls,
                "text_length": len(text)
            }
        except Exception as e:
            raise ValueError(f"URL extraction failed: {e}")
    
    def get_available_tools(self) -> List[Dict[str, Any]]:
        """Get list of available tools with their descriptions."""
        tool_descriptions = {
            "current_time": "Get current time in specified timezone",
            "date_converter": "Convert dates between different formats",
            "text_analyzer": "Analyze text and provide statistics",
            "json_validator": "Validate and format JSON strings",
            "url_extractor": "Extract URLs from text"
        }
        
        return [
            {
                "name": tool_name,
                "description": tool_descriptions.get(tool_name, "No description available")
            }
            for tool_name in self.available_tools.keys()
        ]


# Global tool executor instance
tool_executor = ToolExecutor() 