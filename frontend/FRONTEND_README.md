# AI Chat & Generation Hub - Streamlit Frontend

A comprehensive Streamlit frontend for the AI Chat Backend API, featuring chat, image generation, video generation, and history management.

## Features

### 🤖 Chat Interface
- Real-time streaming chat responses
- Web search integration for enhanced responses
- Session management
- Chat history persistence

### 🎨 Image Generation
- Generate images using AI with customizable prompts
- Multiple size options (1024x1024, 864x1152, etc.)
- Adjustable guidance scale and seed values
- Support for both URL and base64 response formats
- Daily usage tracking (3 images per day)

### 🎬 Video Generation
- Generate videos using AI with detailed prompts
- Multiple aspect ratios (16:9, 4:3, 1:1, etc.)
- Resolution options (480p, 720p)
- Duration and FPS controls
- Real-time status monitoring
- Daily usage tracking (2 videos per day)

### 📚 History Management
- View image generation history
- View video generation history
- View chat history
- Organized by tabs for easy navigation

## Installation

1. **Install Python dependencies:**
   ```bash
   pip install -r streamlit_requirements.txt
   ```

2. **Ensure your backend API is running:**
   ```bash
   # In your backend directory
   python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```

## Usage

1. **Start the Streamlit frontend:**
   ```bash
   streamlit run streamlit_frontend.py
   ```

2. **Open your browser:**
   The application will be available at `http://localhost:8501`

3. **Navigate through features:**
   - Use the sidebar to switch between different features
   - Monitor API connection status in the sidebar
   - Track your daily usage limits

## Configuration

### API Settings
The frontend is configured to connect to your backend API at `http://localhost:8000`. If your API is running on a different host or port, update the `API_BASE_URL` variable in `streamlit_frontend.py`.

### Authentication
The frontend uses the provided JWT bearer token for authentication. The token is already configured in the code.

## API Endpoints Used

### Chat
- `POST /api/v1/chat/stream` - Stream chat responses
- `GET /api/v1/chat/history/{session_id}` - Get chat history

### Image Generation
- `POST /api/v1/images/generate` - Generate images
- `GET /api/v1/images/usage` - Get usage statistics
- `GET /api/v1/images/history` - Get generation history
- `GET /api/v1/images/available-sizes` - Get available size options

### Video Generation
- `POST /api/v1/videos/generate` - Generate videos
- `GET /api/v1/videos/status/{task_id}` - Check video generation status
- `GET /api/v1/videos/usage` - Get usage statistics
- `GET /api/v1/videos/history` - Get generation history
- `GET /api/v1/videos/available-options` - Get available options

### Health Check
- `GET /health` - API health status

## Features in Detail

### Chat Interface
- **Real-time streaming**: Responses appear as they're generated
- **Web search toggle**: Enable deep research mode for enhanced responses
- **Session persistence**: Chat history is maintained during the session
- **Clear chat**: Reset the current conversation

### Image Generation
- **Prompt input**: Describe the image you want to generate
- **Size selection**: Choose from various aspect ratios and resolutions
- **Advanced options**: Adjust guidance scale, seed, and watermark settings
- **Response format**: Choose between URL or base64 image data
- **Usage tracking**: Monitor your daily image generation limit

### Video Generation
- **Prompt input**: Describe the video you want to generate
- **Format options**: Choose aspect ratio, resolution, duration, and FPS
- **Real-time monitoring**: Watch the generation progress
- **Status updates**: Get notified when generation completes or fails
- **Usage tracking**: Monitor your daily video generation limit

### History Management
- **Image history**: View all generated images with prompts and metadata
- **Video history**: View all generated videos with status and metadata
- **Chat history**: View current session chat history
- **Organized display**: History items are displayed in expandable sections

## Troubleshooting

### API Connection Issues
- Ensure your backend API is running on the correct port
- Check that CORS is properly configured in your backend
- Verify the API base URL in the frontend code

### Authentication Issues
- Ensure the JWT token is valid and not expired
- Check that the token has the correct permissions

### Generation Failures
- Check your daily usage limits
- Ensure prompts are within the allowed length limits
- Verify that all required parameters are provided

## Customization

### Styling
The frontend uses custom CSS for styling. You can modify the CSS in the `st.markdown` section to change the appearance.

### Features
You can easily add new features by:
1. Adding new functions for the feature
2. Adding navigation options in the sidebar
3. Implementing the feature interface

### API Integration
To add support for new API endpoints:
1. Create new functions using the `make_api_request` helper
2. Add appropriate error handling
3. Update the UI to display the results

## Security Notes

- The JWT token is hardcoded in the frontend for demonstration purposes
- In production, implement proper token management
- Consider implementing token refresh mechanisms
- Add proper error handling for expired tokens

## Performance Considerations

- The frontend uses session state to maintain data between interactions
- Large image/video files are handled efficiently
- Streaming responses provide real-time feedback
- History is loaded on-demand to improve performance 