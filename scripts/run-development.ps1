# ZDIMP Development Startup Script for Windows PowerShell

Write-Host "🚀 Starting ZDIMP in Development Mode" -ForegroundColor Green

# Check if .env file exists
if (-not (Test-Path ".env")) {
    Write-Host "📋 Creating .env file from template..." -ForegroundColor Yellow
    Copy-Item "env.modern.example" ".env"
    Write-Host "⚠️  Please edit .env with your configuration values" -ForegroundColor Red
}

# Check if virtual environment exists
if (-not (Test-Path "venv")) {
    Write-Host "📦 Creating virtual environment..." -ForegroundColor Yellow
    python -m venv venv
}

# Activate virtual environment
Write-Host "🔧 Activating virtual environment..." -ForegroundColor Cyan
& "venv\Scripts\Activate.ps1"

# Install dependencies
Write-Host "📥 Installing dependencies..." -ForegroundColor Cyan
python -m pip install --upgrade pip
pip install -r requirements-modern.txt

# Create necessary directories
Write-Host "📁 Creating application directories..." -ForegroundColor Cyan
New-Item -ItemType Directory -Force -Path "data", "models", "logs", "temp" | Out-Null

# Start Redis and PostgreSQL with Docker Compose (development services only)
Write-Host "🐳 Starting development services..." -ForegroundColor Cyan
docker-compose -f docker-compose.dev.yml up -d postgres redis

# Wait for services to be ready
Write-Host "⏳ Waiting for services to be ready..." -ForegroundColor Yellow
Start-Sleep -Seconds 10

# Set Python path
$env:PYTHONPATH = "$env:PYTHONPATH;$(Get-Location)"

# Start the application
Write-Host "🎯 Starting ZDIMP application..." -ForegroundColor Green
uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload --log-level debug

Write-Host "✅ ZDIMP is running at http://localhost:8000" -ForegroundColor Green
Write-Host "📚 API Documentation: http://localhost:8000/docs" -ForegroundColor Cyan
Write-Host "🔍 Health Check: http://localhost:8000/health" -ForegroundColor Cyan
