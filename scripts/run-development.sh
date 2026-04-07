#!/bin/bash
# ZDIMP Development Startup Script

set -e

echo "🚀 Starting ZDIMP in Development Mode"

# Check if .env file exists
if [ ! -f .env ]; then
    echo "📋 Creating .env file from template..."
    cp env.modern.example .env
    echo "⚠️  Please edit .env with your configuration values"
fi

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo "📥 Installing dependencies..."
pip install --upgrade pip
pip install -r requirements-modern.txt

# Create necessary directories
echo "📁 Creating application directories..."
mkdir -p data models logs temp

# Run database migrations (if any)
echo "🗄️  Running database migrations..."
# alembic upgrade head  # Uncomment when Alembic is set up

# Start Redis and PostgreSQL with Docker Compose (development services only)
echo "🐳 Starting development services..."
docker-compose -f docker-compose.dev.yml up -d postgres redis

# Wait for services to be ready
echo "⏳ Waiting for services to be ready..."
sleep 10

# Start the application
echo "🎯 Starting ZDIMP application..."
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload --log-level debug

echo "✅ ZDIMP is running at http://localhost:8000"
echo "📚 API Documentation: http://localhost:8000/docs"
echo "🔍 Health Check: http://localhost:8000/health"
