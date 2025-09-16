import streamlit as st
import requests
import json
import time
from datetime import datetime
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# Configuration
API_BASE_URL = "http://localhost:8000/api/v1"
JWT_TOKEN = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJmMDBlMzA0OS05YjE3LTQzMzktOTlhNy04MWJhMTg3ZDNjODEiLCJpYXQiOjE3NTE1NzY5ODMsImV4cCI6MTc1MTU4MDU4MywiaHR0cHM6Ly9oYXN1cmEuaW8vand0L2NsYWltcyI6eyJ4LWhhc3VyYS1hbGxvd2VkLXJvbGVzIjpbInVzZXIiXSwieC1oYXN1cmEtZGVmYXVsdC1yb2xlIjoidXNlciIsIngtaGFzdXJhLXVzZXItaWQiOiJmMDBlMzA0OS05YjE3LTQzMzktOTlhNy04MWJhMTg3ZDNjODEifX0.hbDDix35SmevMFtZEZXMNzZw08Qoc2tTkKoD0Y8E76M"

def stream_chat(message, session_id=None):
    """Stream chat response and collect timing data."""
    headers = {
        "Authorization": f"Bearer {JWT_TOKEN}",
        "Content-Type": "text/event-stream"
    }
    
    data = {
        "message": message,
        "session_id": session_id,
        "stream": True
    }
    
    chunks = []
    start_time = time.time()
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/chat/stream",
            headers=headers,
            json=data,
            stream=True
        )
        
        if response.status_code == 200:
            for line in response.iter_lines():
                if line:
                    chunk_time = time.time() - start_time
                    line_str = line.decode('utf-8')
                    
                    if line_str.startswith('data: '):
                        try:
                            chunk_data = json.loads(line_str[6:])
                            if 'content' in chunk_data:
                                chunks.append({
                                    'content': chunk_data['content'],
                                    'timestamp': chunk_time,
                                    'length': len(chunk_data['content'])
                                })
                        except json.JSONDecodeError:
                            continue
        else:
            st.error(f"Error: {response.status_code} - {response.text}")
            
    except Exception as e:
        st.error(f"Streaming error: {e}")
    
    return chunks

def create_streaming_visualization(chunks):
    """Create interactive visualization of streaming data."""
    if not chunks:
        return None
    
    # Prepare data for plotting
    timestamps = [chunk['timestamp'] for chunk in chunks]
    lengths = [chunk['length'] for chunk in chunks]
    cumulative_length = []
    current_length = 0
    
    for chunk in chunks:
        current_length += chunk['length']
        cumulative_length.append(current_length)
    
    # Create subplots
    fig = make_subplots(
        rows=3, cols=1,
        subplot_titles=('Chunk Sizes Over Time', 'Cumulative Text Length', 'Chunk Timing Distribution'),
        vertical_spacing=0.1
    )
    
    # Plot 1: Chunk sizes over time
    fig.add_trace(
        go.Scatter(
            x=timestamps,
            y=lengths,
            mode='lines+markers',
            name='Chunk Size',
            line=dict(color='blue', width=2),
            marker=dict(size=6, color='blue')
        ),
        row=1, col=1
    )
    
    # Plot 2: Cumulative text length
    fig.add_trace(
        go.Scatter(
            x=timestamps,
            y=cumulative_length,
            mode='lines',
            name='Cumulative Length',
            line=dict(color='green', width=3)
        ),
        row=2, col=1
    )
    
    # Plot 3: Timing distribution (histogram)
    if len(timestamps) > 1:
        delays = [timestamps[i] - timestamps[i-1] for i in range(1, len(timestamps))]
        fig.add_trace(
            go.Histogram(
                x=delays,
                name='Delay Distribution',
                nbinsx=20,
                marker_color='orange'
            ),
            row=3, col=1
        )
    
    # Update layout
    fig.update_layout(
        height=800,
        title_text="Streaming Performance Analysis",
        showlegend=False
    )
    
    # Update axes labels
    fig.update_xaxes(title_text="Time (seconds)", row=1, col=1)
    fig.update_yaxes(title_text="Chunk Size (chars)", row=1, col=1)
    fig.update_xaxes(title_text="Time (seconds)", row=2, col=1)
    fig.update_yaxes(title_text="Cumulative Length (chars)", row=2, col=1)
    fig.update_xaxes(title_text="Delay (seconds)", row=3, col=1)
    fig.update_yaxes(title_text="Frequency", row=3, col=1)
    
    return fig

def main():
    st.set_page_config(
        page_title="Streaming Demo",
        page_icon="🚀",
        layout="wide"
    )
    
    st.title("🚀 Real-Time Streaming Demo")
    st.markdown("Watch the streaming response in real-time with performance metrics!")
    
    # Sidebar for configuration
    with st.sidebar:
        st.header("⚙️ Configuration")
        
        # Message input
        message = st.text_area(
            "Enter your message:",
            value="Tell me a short story about a robot learning to paint",
            height=100
        )
        
        # Test options
        test_type = st.selectbox(
            "Test Type:",
            ["Short Message", "Long Story", "Custom Message"]
        )
        
        if test_type == "Short Message":
            message = "Hello, how are you?"
        elif test_type == "Long Story":
            message = "Write a detailed story about a robot discovering art and creativity in a futuristic world"
        
        # Performance settings
        st.subheader("📊 Performance Settings")
        show_timing = st.checkbox("Show timing analysis", value=True)
        show_chart = st.checkbox("Show performance chart", value=True)
        auto_scroll = st.checkbox("Auto-scroll to bottom", value=True)

    # Main content area
    col1, col2 = st.columns([2, 1])

    with col1:
        st.subheader("💬 Streaming Response")
        
        # Response container
        response_container = st.container()
        
        # Performance metrics container
        if show_timing:
            metrics_container = st.container()

    with col2:
        st.subheader("📈 Real-Time Metrics")
        
        # Live metrics
        if st.button("🚀 Start Streaming Test", type="primary"):
            # Initialize session state
            if 'streaming_data' not in st.session_state:
                st.session_state.streaming_data = []
            if 'start_time' not in st.session_state:
                st.session_state.start_time = None
            
            # Clear previous data
            st.session_state.streaming_data = []
            st.session_state.start_time = time.time()
            
            # Start streaming
            with response_container:
                response_placeholder = st.empty()
                
            with metrics_container if show_timing else st.empty():
                metrics_placeholder = st.empty()
            
            # Prepare request
            headers = {
                "Content-Type": "text/event-stream",
                "Authorization": f"Bearer {JWT_TOKEN}"
            }
            
            data = {
                "message": message,
                "session_id": None
            }
            
            try:
                # Make streaming request
                response = requests.post(
                    f"{API_BASE_URL}/chat/stream",
                    headers=headers,
                    json=data,
                    stream=True
                )
                
                if response.status_code == 200:
                    full_response = ""
                    chunk_count = 0
                    first_chunk_time = None
                    last_chunk_time = None
                    
                    # Process streaming response
                    for line in response.iter_lines():
                        if line:
                            try:
                                chunk_data = json.loads(line.decode('utf-8'))
                                chunk_count += 1
                                
                                # Extract timing information
                                chunk_start_time = chunk_data.get('metadata', {}).get('chunk_start_time', time.time())
                                chunk_delay = chunk_data.get('metadata', {}).get('chunk_delay', 0)
                                
                                if first_chunk_time is None:
                                    first_chunk_time = chunk_start_time
                                
                                last_chunk_time = chunk_start_time
                                
                                # Add text to response
                                text = chunk_data.get('text', '')
                                full_response += text
                                
                                # Store data for analysis
                                st.session_state.streaming_data.append({
                                    'chunk_number': chunk_count,
                                    'text': text,
                                    'chunk_start_time': chunk_start_time,
                                    'chunk_delay': chunk_delay,
                                    'cumulative_text': full_response,
                                    'timestamp': datetime.now()
                                })
                                
                                # Update display
                                with response_placeholder:
                                    st.markdown(f"**Response:**\n{full_response}")
                                    if auto_scroll:
                                        st.markdown("<script>window.scrollTo(0, document.body.scrollHeight);</script>", unsafe_allow_html=True)
                                
                                # Update metrics
                                if show_timing and chunk_count % 10 == 0:  # Update every 10 chunks
                                    with metrics_placeholder:
                                        elapsed_time = time.time() - st.session_state.start_time
                                        chunks_per_second = chunk_count / elapsed_time if elapsed_time > 0 else 0
                                        
                                        col1, col2, col3, col4 = st.columns(4)
                                        with col1:
                                            st.metric("Chunks", chunk_count)
                                        with col2:
                                            st.metric("Chunks/sec", f"{chunks_per_second:.1f}")
                                        with col3:
                                            st.metric("Elapsed", f"{elapsed_time:.1f}s")
                                        with col4:
                                            st.metric("Response Length", len(full_response))
                                
                                # Check if streaming is complete
                                if chunk_data.get('finish_reason') == 'stop':
                                    break
                                    
                            except json.JSONDecodeError:
                                continue
                    
                    # Final metrics
                    total_time = time.time() - st.session_state.start_time
                    st.success(f"✅ Streaming completed! {chunk_count} chunks in {total_time:.2f}s")
                    
                    # Performance analysis
                    if show_timing and st.session_state.streaming_data:
                        st.subheader("📊 Performance Analysis")
                        
                        # Calculate metrics
                        df = pd.DataFrame(st.session_state.streaming_data)
                        df['time_since_start'] = df['chunk_start_time'] - df['chunk_start_time'].iloc[0]
                        df['delay_between_chunks'] = df['time_since_start'].diff()
                        
                        # Display metrics
                        col1, col2, col3, col4 = st.columns(4)
                        with col1:
                            st.metric("Total Chunks", len(df))
                        with col2:
                            st.metric("Total Time", f"{total_time:.2f}s")
                        with col3:
                            st.metric("Avg Delay", f"{df['delay_between_chunks'].mean():.3f}s")
                        with col4:
                            st.metric("Response Length", len(full_response))
                        
                        # Performance chart
                        if show_chart and len(df) > 1:
                            st.subheader("📈 Timing Analysis")
                            
                            fig = make_subplots(
                                rows=2, cols=1,
                                subplot_titles=('Chunk Timing', 'Delay Between Chunks'),
                                vertical_spacing=0.1
                            )
                            
                            # Chunk timing
                            fig.add_trace(
                                go.Scatter(
                                    x=df['chunk_number'],
                                    y=df['time_since_start'],
                                    mode='lines+markers',
                                    name='Chunk Timing',
                                    line=dict(color='blue')
                                ),
                                row=1, col=1
                            )
                            
                            # Delay between chunks
                            fig.add_trace(
                                go.Scatter(
                                    x=df['chunk_number'][1:],
                                    y=df['delay_between_chunks'][1:],
                                    mode='lines+markers',
                                    name='Delay Between Chunks',
                                    line=dict(color='red')
                                ),
                                row=2, col=1
                            )
                            
                            fig.update_layout(height=600, showlegend=True)
                            st.plotly_chart(fig, use_container_width=True)
                            
                            # Smoothness analysis
                            delays = df['delay_between_chunks'].dropna()
                            if len(delays) > 0:
                                st.subheader("🎯 Smoothness Analysis")
                                
                                col1, col2, col3 = st.columns(3)
                                with col1:
                                    st.metric("Min Delay", f"{delays.min():.3f}s")
                                with col2:
                                    st.metric("Max Delay", f"{delays.max():.3f}s")
                                with col3:
                                    st.metric("Std Dev", f"{delays.std():.3f}s")
                                
                                # Smoothness rating
                                avg_delay = delays.mean()
                                if avg_delay < 0.01:
                                    smoothness = "Excellent"
                                    color = "green"
                                elif avg_delay < 0.05:
                                    smoothness = "Good"
                                    color = "blue"
                                elif avg_delay < 0.1:
                                    smoothness = "Fair"
                                    color = "orange"
                                else:
                                    smoothness = "Poor"
                                    color = "red"
                                
                                st.markdown(f"**Smoothness Rating:** <span style='color:{color}'>{smoothness}</span>", unsafe_allow_html=True)
                
                else:
                    st.error(f"❌ Error: {response.status_code} - {response.text}")
                    
            except Exception as e:
                st.error(f"❌ Connection error: {str(e)}")

    # Instructions
    with st.expander("ℹ️ How to use this demo"):
        st.markdown("""
        ### 🚀 Streaming Demo Instructions
        
        1. **Configure your test** in the sidebar
        2. **Click 'Start Streaming Test'** to begin
        3. **Watch the real-time response** appear chunk by chunk
        4. **Monitor performance metrics** as they update
        5. **Analyze the results** with charts and timing data
        
        ### 📊 What you'll see:
        
        - **Real-time streaming**: Watch text appear as it's generated
        - **Performance metrics**: Chunks per second, timing, delays
        - **Smoothness analysis**: How consistent the streaming is
        - **Visual charts**: Timing patterns and delays
        
        ### 🎯 Performance Indicators:
        
        - **Excellent**: < 0.01s average delay
        - **Good**: 0.01-0.05s average delay  
        - **Fair**: 0.05-0.1s average delay
        - **Poor**: > 0.1s average delay
        
        This demo shows the optimized streaming with:
        - ✅ HTTP/2 support
        - ✅ Connection pooling
        - ✅ Background session setup
        - ✅ Smoothness delays
        - ✅ Real-time metrics
        """)

    # Footer
    st.markdown("---")
    st.markdown("**Streaming Demo** - Built with FastAPI + Streamlit + HTTP/2")

if __name__ == "__main__":
    main() 