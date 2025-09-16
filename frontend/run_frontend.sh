#!/bin/bash

# AI Chat & Generation Hub - Frontend Startup Script

echo "🤖 Starting AI Chat & Generation Hub Frontend..."
echo "================================================"

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install Python 3 first."
    exit 1
fi

# Check if pip is installed
if ! command -v pip3 &> /dev/null; then
    echo "❌ pip3 is not installed. Please install pip3 first."
    exit 1
fi

# Install dependencies if requirements file exists
if [ -f "streamlit_requirements.txt" ]; then
    echo "📦 Installing dependencies..."
    pip3 install -r streamlit_requirements.txt
    if [ $? -ne 0 ]; then
        echo "❌ Failed to install dependencies. Please check your Python environment."
        exit 1
    fi
    echo "✅ Dependencies installed successfully!"
else
    echo "⚠️  streamlit_requirements.txt not found. Installing basic dependencies..."
    pip3 install streamlit requests Pillow pandas
fi

# Check if backend is running
echo "🔍 Checking backend API status..."
if curl -s http://localhost:8000/health > /dev/null; then
    echo "✅ Backend API is running!"
else
    echo "⚠️  Backend API is not running on localhost:8000"
    echo "   Please start your backend API first:"
    echo "   python -m uvicorn app.main:app --host 0.0.0.0 --port 8000"
    echo ""
    read -p "Continue anyway? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

echo ""
echo "🚀 Starting Streamlit frontend..."
echo "   The application will be available at: http://localhost:8501"
echo "   Press Ctrl+C to stop the server"
echo ""

# Start Streamlit
streamlit run streamlit_frontend.py --server.port 8501 --server.address 0.0.0.0 