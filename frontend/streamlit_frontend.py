import streamlit as st
import requests
import json
import time
import base64
from datetime import datetime
import io
from PIL import Image
import pandas as pd
import asyncio

# Configuration
API_BASE_URL = "http://localhost:8000/api/v1"
BEARER_TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIzMDE4ODk5Yy0wYTRlLTRjNjQtYTg3YS1mZjBiMGZiMDAzYTQiLCJpYXQiOjE1MTYyMzkwMjIsImV4cCI6MTc1MjEyNzg1NCwiaHR0cHM6Ly9oYXN1cmEuaW8vand0L2NsYWltcyI6eyJ4LWhhc3VyYS1hbGxvd2VkLXJvbGVzIjpbInVzZXIiXSwieC1oYXN1cmEtZGVmYXVsdC1yb2xlIjoidXNlciIsIngtaGFzdXJhLXVzZXItaWQiOiIzMDE4ODk5Yy0wYTRlLTRjNjQtYTg3YS1mZjBiMGZiMDAzYTQifX0.gQPSkm-6J_iV9WhU4SyPVDAfScvqubF7gSz1eIbk2T8"

# Headers for API requests
headers = {
    "Authorization": f"Bearer {BEARER_TOKEN}",
    "Content-Type": "text/event-stream"
}

# Page configuration
st.set_page_config(
    page_title="AI Chat & Generation Hub",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .chat-message {
        padding: 1rem;
        border-radius: 10px;
        margin: 0.5rem 0;
    }
    .user-message {
        background-color: #e3f2fd;
        border-left: 4px solid #2196f3;
    }
    .bot-message {
        background-color: #f3e5f5;
        border-left: 4px solid #9c27b0;
    }
    .generation-card {
        border: 1px solid #ddd;
        border-radius: 10px;
        padding: 1rem;
        margin: 1rem 0;
    }
    .status-success {
        color: #4caf50;
        font-weight: bold;
    }
    .status-pending {
        color: #ff9800;
        font-weight: bold;
    }
    .status-error {
        color: #f44336;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)

# Session state initialization
if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []
if 'current_session_id' not in st.session_state:
    st.session_state.current_session_id = None
if 'image_history' not in st.session_state:
    st.session_state.image_history = []
if 'video_history' not in st.session_state:
    st.session_state.video_history = []

def make_api_request(endpoint, method="GET", data=None):
    """Make API request with error handling"""
    try:
        url = f"{API_BASE_URL}{endpoint}"
        if method == "GET":
            response = requests.get(url, headers=headers)
        elif method == "POST":
            response = requests.post(url, headers=headers, json=data)
        elif method == "DELETE":
            response = requests.delete(url, headers=headers)
        
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        st.error(f"API Error: {str(e)}")
        return None

def load_chat_history(session_id):
    """Load chat history from API for a given session"""
    try:
        history = make_api_request(f"/chat/history/{session_id}")
        if history:
            # Convert API format to frontend format
            chat_history = []
            for msg in history:
                chat_history.append({
                    'sender': msg['sender'],
                    'message': msg['message'],
                    'timestamp': datetime.fromisoformat(msg['timestamp'].replace('Z', '+00:00')) if msg['timestamp'] else datetime.now()
                })
            return chat_history
        return []
    except Exception as e:
        st.error(f"Failed to load chat history: {str(e)}")
        return []

def stream_chat_response(message, session_id=None, web_search=False):
    """Stream chat response from API using the optimized streaming endpoint"""
    data = {
        "message": message,
        "session_id": session_id,
        "web_search": web_search,
        "stream": True
    }
    
    try:
        # Use the optimized streaming endpoint
        response = requests.post(
            f"{API_BASE_URL}/chat/stream",
            headers=headers,
            json=data,
            stream=True,
            timeout=(5, 30)  # 5s connect timeout, 30s read timeout
        )
        response.raise_for_status()
        
        full_response = ""
        session_id_from_response = None
        
        for line in response.iter_lines():
            if line:
                try:
                    chunk = json.loads(line.decode('utf-8'))
                    if 'text' in chunk:
                        full_response += chunk['text']
                        # Extract session_id from the first chunk
                        if session_id_from_response is None and 'session_id' in chunk:
                            session_id_from_response = chunk['session_id']
                        yield chunk['text'], session_id_from_response
                        time.sleep(0.05)  # 50ms delay between chunks
                except json.JSONDecodeError:
                    continue
        
    except requests.exceptions.RequestException as e:
        st.error(f"Streaming Error: {str(e)}")
        yield "", None

def display_chat_message(sender, message, timestamp=None):
    """Display a chat message with proper styling"""
    if sender == "user":
        st.markdown(f"""
        <div class="chat-message user-message">
            <strong>You:</strong> {message}
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown(f"""
        <div class="chat-message bot-message">
            <strong>AI:</strong> {message}
        </div>
        """, unsafe_allow_html=True)

def chat_interface():
    """Main chat interface"""
    st.markdown('<h1 class="main-header">💬 AI Chat Assistant</h1>', unsafe_allow_html=True)
    
    # Chat options
    col1, col2 = st.columns([3, 1])
    with col2:
        web_search = st.checkbox("🔍 Enable Web Search", help="Enable deep research mode with web search")
        clear_chat = st.button("🗑️ Clear Chat")
        
        # Display session info
        if st.session_state.current_session_id:
            st.info(f"💾 Session: {st.session_state.current_session_id[:8]}...")
        else:
            st.info("🆕 New session")
    
    if clear_chat:
        st.session_state.chat_history = []
        st.session_state.current_session_id = None
        st.rerun()
    
    # Load chat history if we have a session ID but no local history
    if st.session_state.current_session_id and not st.session_state.chat_history:
        st.session_state.chat_history = load_chat_history(st.session_state.current_session_id)
    
    # Display chat history
    chat_container = st.container()
    with chat_container:
        for msg in st.session_state.chat_history:
            display_chat_message(msg['sender'], msg['message'], msg.get('timestamp'))
    
    # Chat input
    with st.form("chat_form", clear_on_submit=True):
        user_input = st.text_area("Your message:", height=100, placeholder="Type your message here...")
        col1, col2 = st.columns([4, 1])
        with col2:
            submit_button = st.form_submit_button("Send", use_container_width=True)
    
    if submit_button and user_input.strip():
        # Add user message to history
        st.session_state.chat_history.append({
            'sender': 'user',
            'message': user_input,
            'timestamp': datetime.now()
        })
        
        # Display user message
        display_chat_message('user', user_input)
        
        # Create placeholder for bot response
        bot_placeholder = st.empty()
        bot_response = ""
        
        # Stream bot response
        bot_response = ""
        session_id_from_response = None
        
        for chunk, session_id in stream_chat_response(user_input, st.session_state.current_session_id, web_search):
            bot_response += chunk
            # Update session_id if we got one from the response
            if session_id and session_id_from_response is None:
                session_id_from_response = session_id
                st.session_state.current_session_id = session_id
            
            bot_placeholder.markdown(f"""
            <div class="chat-message bot-message">
                <strong>AI:</strong> {bot_response}▌
            </div>
            """, unsafe_allow_html=True)
        
        # Final bot message
        bot_placeholder.markdown(f"""
        <div class="chat-message bot-message">
            <strong>AI:</strong> {bot_response}
        </div>
        """, unsafe_allow_html=True)
        
        # Add bot response to history
        st.session_state.chat_history.append({
            'sender': 'bot',
            'message': bot_response,
            'timestamp': datetime.now()
        })
        
        st.rerun()

def image_generation_interface():
    """Image generation interface"""
    st.markdown('<h1 class="main-header">🎨 AI Image Generator</h1>', unsafe_allow_html=True)
    
    # Get available options
    options = make_api_request("/images/available-sizes")
    
    with st.form("image_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            prompt = st.text_area("Image Prompt:", height=100, placeholder="Describe the image you want to generate...")
            size = st.selectbox("Size:", options.get('sizes', ['1024x1024']) if options else ['1024x1024'])
            guidance_scale = st.slider("Guidance Scale:", 1.0, 10.0, 7.0, 0.1)
        
        with col2:
            seed = st.number_input("Seed (-1 for random):", min_value=-1, max_value=2147483647, value=-1)
            watermark = st.checkbox("Add Watermark", value=True)
            response_format = st.selectbox("Response Format:", ["url", "b64_json"])
        
        submit_button = st.form_submit_button("Generate Image", use_container_width=True)
    
    if submit_button and prompt.strip():
        with st.spinner("Generating image..."):
            data = {
                "prompt": prompt,
                "size": size,
                "guidance_scale": guidance_scale,
                "seed": seed,
                "watermark": watermark,
                "response_format": response_format
            }
            
            result = make_api_request("/images/generate", method="POST", data=data)
            
            if result:
                st.success("Image generated successfully!")
                
                if response_format == "url" and result.get('url'):
                    st.image(result['url'], caption=prompt, use_column_width=True)
                elif response_format == "b64_json" and result.get('b64_json'):
                    # Decode base64 image
                    image_data = base64.b64decode(result['b64_json'])
                    image = Image.open(io.BytesIO(image_data))
                    st.image(image, caption=prompt, use_column_width=True)
                
                # Add to history
                st.session_state.image_history.append({
                    'prompt': prompt,
                    'url': result.get('url'),
                    'b64_json': result.get('b64_json'),
                    'timestamp': datetime.now(),
                    'size': size
                })
    
    # Display usage
    usage = make_api_request("/images/usage")
    if usage:
        st.info(f"📊 Usage: {usage.get('used_today', 0)}/3 images used today")

def video_generation_interface():
    """Video generation interface"""
    st.markdown('<h1 class="main-header">🎬 AI Video Generator</h1>', unsafe_allow_html=True)
    
    # Get available options
    options = make_api_request("/videos/available-options")
    
    with st.form("video_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            prompt = st.text_area("Video Prompt:", height=100, placeholder="Describe the video you want to generate...")
            ratio = st.selectbox("Aspect Ratio:", options.get('ratios', ['16:9']) if options else ['16:9'])
            resolution = st.selectbox("Resolution:", options.get('resolutions', ['720p']) if options else ['720p'])
        
        with col2:
            duration = st.selectbox("Duration (seconds):", options.get('durations', [10]) if options else [10])
            fps = st.selectbox("FPS:", options.get('fps_options', [24]) if options else [24])
            watermark = st.checkbox("Add Watermark", value=True)
            seed = st.number_input("Seed (-1 for random):", min_value=-1, max_value=2147483647, value=-1)
            camerafixed = st.checkbox("Fixed Camera", value=False)
        
        submit_button = st.form_submit_button("Generate Video", use_container_width=True)
    
    if submit_button and prompt.strip():
        with st.spinner("Generating video..."):
            data = {
                "prompt": prompt,
                "ratio": ratio,
                "resolution": resolution,
                "duration": duration,
                "fps": fps,
                "watermark": watermark,
                "seed": seed,
                "camerafixed": camerafixed
            }
            
            result = make_api_request("/videos/generate", method="POST", data=data)
            
            if result:
                st.success("Video generation started!")
                
                task_id = result.get('task_id')
                if task_id:
                    st.info(f"Task ID: {task_id}")
                    
                    # Monitor status
                    status_placeholder = st.empty()
                    while True:
                        status_result = make_api_request(f"/videos/status/{task_id}")
                        if status_result:
                            status = status_result.get('status')
                            status_placeholder.info(f"Status: {status}")
                            
                            if status in ['completed', 'failed']:
                                if status == 'completed' and status_result.get('url'):
                                    st.video(status_result['url'])
                                    st.success("Video generated successfully!")
                                    
                                    # Add to history
                                    st.session_state.video_history.append({
                                        'prompt': prompt,
                                        'url': status_result.get('url'),
                                        'task_id': task_id,
                                        'timestamp': datetime.now(),
                                        'ratio': ratio,
                                        'resolution': resolution
                                    })
                                elif status == 'failed':
                                    st.error("Video generation failed!")
                                break
                            
                            time.sleep(5)  # Check status every 5 seconds
    
    # Display usage
    usage = make_api_request("/videos/usage")
    if usage:
        st.info(f"📊 Usage: {usage.get('used_today', 0)}/2 videos used today")

def history_interface():
    """History management interface"""
    st.markdown('<h1 class="main-header">📚 Generation History</h1>', unsafe_allow_html=True)
    
    tab1, tab2, tab3 = st.tabs(["Image History", "Video History", "Chat History"])
    
    with tab1:
        st.subheader("🖼️ Image Generation History")
        image_history = make_api_request("/images/history?limit=50")
        
        if image_history and image_history.get('images'):
            for img in image_history['images']:
                with st.expander(f"📅 {img.get('created_at', 'Unknown')} - {img.get('prompt', 'No prompt')[:50]}..."):
                    col1, col2 = st.columns([2, 1])
                    with col1:
                        if img.get('url'):
                            st.image(img['url'], use_column_width=True)
                    with col2:
                        st.write(f"**Prompt:** {img.get('prompt', 'No prompt')}")
                        st.write(f"**Size:** {img.get('size', 'Unknown')}")
                        st.write(f"**Created:** {img.get('created_at', 'Unknown')}")
        else:
            st.info("No image generation history found.")
    
    with tab2:
        st.subheader("🎬 Video Generation History")
        video_history = make_api_request("/videos/history?limit=50")
        
        if video_history and video_history.get('videos'):
            for video in video_history['videos']:
                with st.expander(f"📅 {video.get('created_at', 'Unknown')} - {video.get('prompt', 'No prompt')[:50]}..."):
                    col1, col2 = st.columns([2, 1])
                    with col1:
                        if video.get('url'):
                            st.video(video['url'])
                    with col2:
                        st.write(f"**Prompt:** {video.get('prompt', 'No prompt')}")
                        st.write(f"**Ratio:** {video.get('ratio', 'Unknown')}")
                        st.write(f"**Resolution:** {video.get('resolution', 'Unknown')}")
                        st.write(f"**Status:** {video.get('status', 'Unknown')}")
                        st.write(f"**Created:** {video.get('created_at', 'Unknown')}")
        else:
            st.info("No video generation history found.")
    
    with tab3:
        st.subheader("💬 Chat History")
        if st.session_state.chat_history:
            for i, msg in enumerate(st.session_state.chat_history):
                display_chat_message(msg['sender'], msg['message'], msg.get('timestamp'))
        else:
            st.info("No chat history found.")

def main():
    """Main application"""
    # Sidebar navigation
    st.sidebar.title("🤖 AI Hub")
    st.sidebar.markdown("---")
    
    page = st.sidebar.selectbox(
        "Choose a feature:",
        ["💬 Chat", "🎨 Image Generator", "🎬 Video Generator", "📚 History"]
    )
    
    # API health check
    try:
        health = requests.get(f"{API_BASE_URL.replace('/api/v1', '')}/health")
        if health.status_code == 200:
            st.sidebar.success("✅ API Connected")
        else:
            st.sidebar.error("❌ API Error")
    except:
        st.sidebar.error("❌ API Unreachable")
    
    st.sidebar.markdown("---")
    st.sidebar.markdown("**API Status:**")
    
    # Display current usage
    image_usage = make_api_request("/images/usage")
    video_usage = make_api_request("/videos/usage")
    
    if image_usage:
        st.sidebar.metric("Images Used", f"{image_usage.get('used_today', 0)}/3")
    if video_usage:
        st.sidebar.metric("Videos Used", f"{video_usage.get('used_today', 0)}/2")
    
    # Page routing
    if page == "💬 Chat":
        chat_interface()
    elif page == "🎨 Image Generator":
        image_generation_interface()
    elif page == "🎬 Video Generator":
        video_generation_interface()
    elif page == "📚 History":
        history_interface()

if __name__ == "__main__":
    main() 