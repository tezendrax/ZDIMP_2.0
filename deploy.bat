@echo off
echo 🚀 ZDIMP 2.0 Quick Deploy
echo =========================

REM Navigate to project directory
cd /d "C:\Users\hp\Desktop\ZDIMP - Copy - Copy"

REM Remove existing venv if it exists
if exist "venv" (
    echo 📁 Removing existing virtual environment...
    rmdir /s /q "venv"
)

REM Create virtual environment
echo 🔧 Creating virtual environment...
python -m venv venv

REM Activate virtual environment
echo 🔧 Activating virtual environment...
call venv\Scripts\activate.bat

REM Install dependencies
echo 📦 Installing dependencies...
pip install fastapi uvicorn pydantic pydantic-settings sqlalchemy aiosqlite python-jose python-multipart python-dotenv structlog

REM Create directories
echo 📁 Creating directories...
if not exist "data" mkdir data
if not exist "models" mkdir models
if not exist "logs" mkdir logs
if not exist "temp" mkdir temp

REM Setup environment
echo 📋 Setting up environment...
if not exist ".env" copy "env.modern.example" ".env"

REM Start application
echo 🚀 Starting ZDIMP...
echo 🌐 Available at: http://localhost:8000
echo 📚 API Docs: http://localhost:8000/docs
echo Press Ctrl+C to stop

python -m uvicorn src.main_simple:app --host 0.0.0.0 --port 8000 --reload
