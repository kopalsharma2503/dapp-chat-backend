#!/usr/bin/env python3
"""
Test script to verify MAX_IMAGES_PER_DAY environment variable configuration.
"""

import os
from app.config import settings

def test_env_config():
    """Test environment variable configuration."""
    print("🔧 Testing Environment Variable Configuration")
    print("=" * 50)
    
    # Test current setting
    print(f"Current MAX_IMAGES_PER_DAY: {settings.max_images_per_day}")
    
    # Test environment variable
    env_value = os.getenv("MAX_IMAGES_PER_DAY")
    print(f"Environment variable MAX_IMAGES_PER_DAY: {env_value}")
    
    # Test other image generation settings
    print(f"ARK API URL: {settings.ark_api_url}")
    print(f"ARK Model: {settings.ark_model}")
    print(f"ARK API Key configured: {'Yes' if settings.ark_api_key else 'No'}")
    
    print("\n" + "=" * 50)
    print("✅ Configuration test complete!")


if __name__ == "__main__":
    test_env_config() 