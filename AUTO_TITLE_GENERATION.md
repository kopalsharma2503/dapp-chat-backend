# Automatic Session Title Generation

## Overview

The Chat Backend API now includes **automatic session title generation** that intelligently creates descriptive titles for chat sessions based on the conversation content. This feature enhances user experience by providing meaningful session names without requiring manual input.

## How It Works

### 1. Initial Session Creation
- **Default Title**: All new sessions are created with the title "New Chat"
- **No User Input Required**: Users don't need to specify a title when creating sessions
- **Immediate Availability**: Sessions are ready to use immediately

### 2. Automatic Title Generation
- **Trigger**: After 2-3 messages are exchanged in a session
- **Background Processing**: Title generation runs asynchronously without blocking the main response
- **LLM-Powered**: Uses the DeepSeek LLM to analyze conversation content and generate descriptive titles
- **Smart Analysis**: Considers the first 3 user messages to understand the conversation topic

### 3. Title Quality Control
- **Length Limit**: Generated titles are limited to 50 characters
- **Content Filtering**: Removes quotes and invalid responses
- **Fallback**: Returns to "New Chat" if generation fails
- **Validation**: Ensures titles are meaningful and not generic

## Implementation Details

### Core Functions

#### `generate_session_title()`
```python
async def generate_session_title(
    db: Database,
    session_id: str,
    messages: List[Dict[str, Any]]
) -> str:
```
- Extracts user messages from the conversation
- Creates a concise prompt for the LLM
- Uses minimal tokens (max 20) for efficiency
- Returns a clean, descriptive title

#### `check_and_update_session_title()`
```python
async def check_and_update_session_title(
    db: Database,
    session_id: str
):
```
- Checks if session has 2-3 messages
- Verifies current title is still "New Chat"
- Triggers title generation if conditions are met
- Updates the session title in the database

### Integration Points

#### 1. Session Creation
- Modified `create_or_get_session()` to use "New Chat" as default
- Updated history API to use consistent default title

#### 2. Message Processing
- Added background task to main chat endpoint
- Integrated with streaming chat endpoint
- Runs after both user and bot messages are persisted

#### 3. Background Processing
- Uses FastAPI's `BackgroundTasks` for non-blocking execution
- Ensures main response is not delayed
- Handles errors gracefully without affecting user experience

## Performance Optimizations

### 1. Minimal LLM Usage
- **Token Limit**: Maximum 20 tokens for title generation
- **Efficient Prompt**: Concise, focused prompt design
- **Low Temperature**: 0.3 for consistent, predictable results

### 2. Background Execution
- **Non-blocking**: Title generation doesn't delay chat responses
- **Async Processing**: Uses async/await for efficient I/O
- **Error Isolation**: Failures don't affect main functionality

### 3. Smart Triggering
- **Message Count Check**: Only runs when 2-3 messages exist
- **Title Validation**: Only updates if current title is "New Chat"
- **Single Execution**: Prevents duplicate title generation

## Usage Examples

### Creating a New Session
```bash
curl -X POST "http://localhost:8000/api/v1/history/sessions" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{}'
```

**Response:**
```json
{
  "id": "uuid-string",
  "user_id": "user123",
  "title": "New Chat",
  "created_at": "2024-01-15T10:30:00Z",
  "last_activity": "2024-01-15T10:30:00Z",
  "message_count": 0
}
```

### After Sending Messages
```bash
# Send first message
curl -X POST "http://localhost:8000/api/v1/chat/" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Hello! I want to learn about machine learning",
    "session_id": "your-session-id"
  }'

# Send second message
curl -X POST "http://localhost:8000/api/v1/chat/" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Can you explain neural networks?",
    "session_id": "your-session-id"
  }'
```

### Checking Updated Title
```bash
curl -X GET "http://localhost:8000/api/v1/history/sessions/your-session-id" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

**Response (after title generation):**
```json
{
  "id": "uuid-string",
  "user_id": "user123",
  "title": "Machine Learning & Neural Networks",
  "created_at": "2024-01-15T10:30:00Z",
  "last_activity": "2024-01-15T10:35:00Z",
  "message_count": 4
}
```

## Example Generated Titles

| Conversation Topic | Generated Title |
|-------------------|-----------------|
| "Hello! I want to learn about machine learning" + "Can you explain neural networks?" | "Machine Learning & Neural Networks" |
| "What's the weather like today?" + "Will it rain tomorrow?" | "Weather Forecast Discussion" |
| "I need help with Python programming" + "How do I use async/await?" | "Python Async Programming Help" |
| "Tell me about quantum computing" + "What are qubits?" | "Quantum Computing & Qubits" |
| "I'm planning a trip to Japan" + "What should I see in Tokyo?" | "Japan Travel Planning" |

## Testing

Run the automated test script to verify functionality:

```bash
python test_auto_title.py
```

The test script will:
1. Create new sessions and verify "New Chat" default title
2. Send messages and check automatic title updates
3. Test multiple sessions for consistency
4. Verify title quality and length constraints

## Configuration

### Environment Variables
No additional configuration is required. The feature uses existing LLM settings:
- `LLM_API_KEY`: DeepSeek API key for title generation
- `LLM_MODEL`: Model used for title generation (default: deepseek-r1-250528)

### Customization Options
To modify the behavior, you can adjust these parameters in the code:
- **Message threshold**: Change from 2-3 messages to trigger title generation
- **Title length limit**: Modify the 50-character limit
- **LLM parameters**: Adjust temperature, max_tokens, or model
- **Prompt template**: Customize the title generation prompt

## Benefits

### 1. User Experience
- **No Manual Input**: Users don't need to think of session titles
- **Meaningful Names**: Sessions have descriptive, searchable titles
- **Automatic Organization**: Conversations are automatically categorized

### 2. System Performance
- **Background Processing**: No impact on chat response times
- **Efficient Resource Usage**: Minimal LLM calls with low token usage
- **Error Resilience**: Failures don't affect core functionality

### 3. Data Quality
- **Consistent Format**: All titles follow the same length and style guidelines
- **Content Relevance**: Titles accurately reflect conversation topics
- **Searchability**: Users can easily find specific conversations

## Troubleshooting

### Common Issues

1. **Title Not Updating**
   - Check if session has 2-3 messages
   - Verify LLM API key is valid
   - Check logs for generation errors

2. **Poor Title Quality**
   - Review the conversation content
   - Check LLM model configuration
   - Verify prompt template

3. **Performance Issues**
   - Monitor background task execution
   - Check LLM API response times
   - Review database update performance

### Debug Mode
Enable debug logging to troubleshoot title generation:

```bash
LOG_LEVEL=DEBUG python -m uvicorn app.main:app --reload
```

## Future Enhancements

### Potential Improvements
1. **Multi-language Support**: Generate titles in user's preferred language
2. **Category Classification**: Add conversation categories (tech, travel, etc.)
3. **User Preferences**: Allow users to customize title generation behavior
4. **Title History**: Track title changes and allow reverting
5. **Batch Processing**: Update titles for existing sessions

### Advanced Features
1. **Sentiment Analysis**: Include conversation tone in titles
2. **Key Phrase Extraction**: Use NLP for more accurate titles
3. **User Feedback**: Allow users to rate and improve generated titles
4. **Template System**: Support custom title templates per user/organization

## Conclusion

The automatic session title generation feature provides a seamless, intelligent way to organize chat sessions without requiring any user effort. By leveraging LLM capabilities in the background, it enhances the user experience while maintaining high performance and reliability.

The implementation is optimized for efficiency, using minimal resources and running asynchronously to ensure it doesn't impact the core chat functionality. The feature is production-ready and includes comprehensive error handling and testing. 