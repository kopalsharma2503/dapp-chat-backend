from typing import Dict, Any, List, Optional
import os
import logging

logger = logging.getLogger(__name__)

class ModelRegistry:
    """Registry for managing image generation models and their configurations"""
    
    def __init__(self):
        self._image_models = {
            "seedream-4-0-t2i": {
                "api_url": "https://ark.ap-southeast.bytepluses.com/api/v3/images/generations",
                "model_name": "seedream-4-0-t2i-250701",
                "provider": "bytedance_ark",
                "api_key_env": "ARK_API_KEY",
                "cost_multiplier": 2.0,
                "supported_resolutions": ["512x512", "1024x1024", "1536x1024", "2048x2048"],
                "features": ["high_quality", "style_control", "advanced_prompting"]
            },
            "seedream-3-0-t2i": {
                "api_url": "https://ark.ap-southeast.bytepluses.com/api/v3/images/generations", 
                "model_name": "seedream-3-0-t2i-250415",
                "provider": "bytedance_ark",
                "api_key_env": "ARK_API_KEY",
                "cost_multiplier": 1.0,
                "supported_resolutions": ["512x512", "1024x1024"],
                "features": ["standard_quality", "cost_effective"]
            },
            "seedream-3-0-lite": {
                "api_url": "https://ark.ap-southeast.bytepluses.com/api/v3/images/generations",
                "model_name": "seedream-3-0-lite-t2i-250415", 
                "provider": "bytedance_ark",
                "api_key_env": "ARK_API_KEY",
                "cost_multiplier": 0.5,
                "supported_resolutions": ["512x512", "768x768"],
                "features": ["fast_generation", "low_cost"]
            }
        }
        
        logger.info(f"Model registry initialized with {len(self._image_models)} models")
    
    def get_model_config(self, model_id: str) -> Dict[str, Any]:
        """Get configuration for a specific model"""
        if model_id not in self._image_models:
            available_models = list(self._image_models.keys())
            raise ValueError(f"Model '{model_id}' not found. Available models: {available_models}")
        
        config = self._image_models[model_id].copy()
        
        # Add API key from environment
        api_key = os.getenv(config["api_key_env"])
        if not api_key:
            raise ValueError(f"API key not found for model {model_id}. Please set {config['api_key_env']} environment variable.")
        
        config["api_key"] = api_key
        return config
    
    def get_all_models(self) -> Dict[str, Dict[str, Any]]:
        """Get all available models"""
        return self._image_models.copy()
    
    def is_resolution_supported(self, model_id: str, resolution: str) -> bool:
        """Check if resolution is supported by model"""
        config = self.get_model_config(model_id)
        return resolution in config.get("supported_resolutions", [])
    
    def list_model_ids(self) -> List[str]:
        """Get list of all model IDs"""
        return list(self._image_models.keys())
    
    def get_default_model(self) -> str:
        """Get the default model ID"""
        return "seedream-4-0-t2i"

# Global instance
model_registry = ModelRegistry()