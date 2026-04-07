# ZDIMP 2.0 Simple Startup Script

Write-Host "ZDIMP 2.0 Startup" -ForegroundColor Green
Write-Host "=================" -ForegroundColor Cyan

# Check if virtual environment exists
if (-not (Test-Path "venv")) {
    Write-Host "Creating virtual environment..." -ForegroundColor Yellow
    python -m venv venv
}

# Activate virtual environment
Write-Host "Activating virtual environment..." -ForegroundColor Cyan
try {
    & "venv\Scripts\Activate.ps1"
    Write-Host "Virtual environment activated" -ForegroundColor Green
} catch {
    Write-Host "Failed to activate virtual environment" -ForegroundColor Red
    Write-Host "Trying alternative activation method..." -ForegroundColor Yellow
    & "venv\Scripts\activate.bat"
}

# Upgrade pip
Write-Host "Upgrading pip..." -ForegroundColor Cyan
python -m pip install --upgrade pip

# Install basic dependencies
Write-Host "Installing dependencies..." -ForegroundColor Cyan
pip install fastapi uvicorn pydantic structlog

# Create directories
Write-Host "Creating directories..." -ForegroundColor Cyan
$directories = @("data", "models", "logs", "temp")
foreach ($dir in $directories) {
    if (-not (Test-Path $dir)) {
        New-Item -ItemType Directory -Path $dir | Out-Null
        Write-Host "Created directory: $dir" -ForegroundColor Green
    }
}

# Create environment file
if (-not (Test-Path ".env")) {
    if (Test-Path "env.modern.example") {
        Copy-Item "env.modern.example" ".env"
        Write-Host "Environment file created" -ForegroundColor Green
    }
}

# Start ZDIMP
Write-Host "Starting ZDIMP 2.0..." -ForegroundColor Green
Write-Host "=====================" -ForegroundColor Cyan
Write-Host "Application will be available at: http://localhost:8000" -ForegroundColor Green
Write-Host "API Documentation: http://localhost:8000/docs" -ForegroundColor Cyan
Write-Host "Health Check: http://localhost:8000/health" -ForegroundColor Cyan
Write-Host "" -ForegroundColor White
Write-Host "Press Ctrl+C to stop the server" -ForegroundColor Yellow
Write-Host "================================" -ForegroundColor Cyan

# Start the application
python -m uvicorn src.main_simple:app --host 0.0.0.0 --port 8000 --reload
