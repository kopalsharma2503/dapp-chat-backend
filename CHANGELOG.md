# Changelog

All notable changes to the Chat Backend API project will be documented in this file.

## [1.1.0] - 2024-12-19

### Changed
- **Enhanced Token Limits**: Increased `max_tokens` from default to 8000 for both regular and streaming responses
- **Improved Response Quality**: Longer responses enable more detailed and comprehensive AI interactions
- **Better Streaming**: Enhanced streaming response handling with increased token capacity

### Technical Details
- Updated `app/services/llm_client.py`:
  - `generate()` method: `max_tokens` default changed to 8000
  - `generate_stream()` method: `max_tokens` default changed to 8000
- Improved error handling for token limit scenarios
- Enhanced documentation for token usage

### Docker
- Updated Docker image to version 1.1.0
- Includes all max_tokens improvements
- Tagged as both `1.1.0` and `latest`

## [1.0.0] - Initial Release

### Features
- Chat API with streaming support
- Image generation using ARK API
- Video generation with status monitoring
- JWT authentication
- Redis caching
- PostgreSQL database integration
- Comprehensive API documentation
- Health check endpoints
- Usage tracking and limits

### Technical Stack
- FastAPI backend
- DeepSeek LLM integration
- Docker containerization
- Comprehensive testing suite 