from app.services.model_registry import model_registry
from typing import Dict, Any, Optional
import httpx
import logging
import asyncio

logger = logging.getLogger(__name__)

class ImageGenerationService:
    """Service for handling dynamic image generation with multiple models"""
    
    def __init__(self):
        self.model_registry = model_registry
        self.http_client = None
    
    async def get_http_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client"""
        if self.http_client is None:
            self.http_client = httpx.AsyncClient(
                timeout=httpx.Timeout(60.0),
                limits=httpx.Limits(max_keepalive_connections=20, max_connections=100)
            )
        return self.http_client
    
    async def generate_image_with_model(
        self, 
        prompt: str, 
        model_id: str,
        size: str = "1024x1024",
        **additional_params
    ) -> Dict[str, Any]:
        """Generate image using specified model - core dynamic routing logic"""
        
        try:
            # Step 1: Get model configuration based on model_id
            model_config = self.model_registry.get_model_config(model_id)
            logger.info(f"Using model: {model_id} -> {model_config['model_name']} at {model_config['api_url']}")
            
            # Step 2: Validate resolution for this specific model
            if not self.model_registry.is_resolution_supported(model_id, size):
                supported = model_config["supported_resolutions"]
                raise ValueError(f"Resolution {size} not supported by {model_id}. Supported: {supported}")
            
            # Step 3: Prepare API request with model-specific settings
            api_payload = {
                "model": model_config["model_name"],  # Map to actual model name
                "prompt": prompt,
                "size": size,
                "n": 1,
                **additional_params
            }
            
            headers = {
                "Authorization": f"Bearer {model_config['api_key']}",
                "Content-Type": "application/json"
            }
            
            # Step 4: Make API call to model-specific URL
            client = await self.get_http_client()
            response = await client.post(
                model_config["api_url"],  # Dynamic URL based on model
                json=api_payload,
                headers=headers
            )
            
            # Step 5: Handle response
            if response.status_code != 200:
                error_msg = f"API error for model {model_id}: {response.status_code} - {response.text}"
                logger.error(error_msg)
                response.raise_for_status()
            
            result = response.json()
            
            # Step 6: Add metadata about which model was used
            result.update({
                "model_used": model_id,
                "model_name": model_config["model_name"],
                "api_url_used": model_config["api_url"],
                "resolution": size,
                "estimated_cost": model_config["cost_multiplier"] * 0.04,
                "provider": model_config["provider"],
                "features": model_config["features"]
            })
            
            logger.info(f"Successfully generated image with {model_id}")
            return result
                
        except Exception as e:
            logger.error(f"Error generating image with model {model_id}: {str(e)}")
            raise
    
    async def close(self):
        """Close HTTP client"""
        if self.http_client:
            await self.http_client.aclose()

# Global instance
image_service = ImageGenerationService()