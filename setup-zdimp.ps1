# ZDIMP 2.0 Setup Script for Windows
# This script will install Python and set up ZDIMP

Write-Host "🚀 ZDIMP 2.0 Setup and Installation" -ForegroundColor Green
Write-Host "=====================================" -ForegroundColor Cyan

# Check if Python is installed
$pythonInstalled = $false
try {
    $pythonVersion = python --version 2>$null
    if ($pythonVersion) {
        Write-Host "✅ Python found: $pythonVersion" -ForegroundColor Green
        $pythonInstalled = $true
    }
} catch {
    Write-Host "❌ Python not found" -ForegroundColor Red
}

# Install Python if not present
if (-not $pythonInstalled) {
    Write-Host "📦 Installing Python 3.11..." -ForegroundColor Yellow
    
    # Download Python installer
    $pythonUrl = "https://www.python.org/ftp/python/3.11.7/python-3.11.7-amd64.exe"
    $installerPath = "$env:TEMP\python-installer.exe"
    
    Write-Host "⬇️  Downloading Python installer..." -ForegroundColor Cyan
    try {
        Invoke-WebRequest -Uri $pythonUrl -OutFile $installerPath
        Write-Host "✅ Python installer downloaded" -ForegroundColor Green
        
        # Install Python silently
        Write-Host "🔧 Installing Python (this may take a few minutes)..." -ForegroundColor Cyan
        Start-Process -FilePath $installerPath -ArgumentList "/quiet", "InstallAllUsers=1", "PrependPath=1", "Include_test=0" -Wait
        
        # Refresh PATH
        $env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")
        
        Write-Host "✅ Python installation completed" -ForegroundColor Green
        
        # Verify installation
        Start-Sleep -Seconds 5
        $pythonVersion = python --version 2>$null
        if ($pythonVersion) {
            Write-Host "Python verified: $pythonVersion" -ForegroundColor Green
        } else {
            Write-Host "Python installation may need a system restart" -ForegroundColor Yellow
            Write-Host "Please restart your PowerShell session and run this script again" -ForegroundColor Yellow
            exit 1
        }
    } catch {
        Write-Host "Failed to download or install Python" -ForegroundColor Red
        Write-Host "Please install Python manually from https://www.python.org/downloads/" -ForegroundColor Yellow
        exit 1
    }
}

# Create virtual environment
Write-Host "🔧 Setting up virtual environment..." -ForegroundColor Cyan
try {
    if (Test-Path "venv") {
        Write-Host "📁 Removing existing virtual environment..." -ForegroundColor Yellow
        Remove-Item -Recurse -Force "venv"
    }
    
    python -m venv venv
    Write-Host "✅ Virtual environment created" -ForegroundColor Green
} catch {
    Write-Host "❌ Failed to create virtual environment" -ForegroundColor Red
    exit 1
}

# Activate virtual environment
Write-Host "🔧 Activating virtual environment..." -ForegroundColor Cyan
try {
    & "venv\Scripts\Activate.ps1"
    Write-Host "✅ Virtual environment activated" -ForegroundColor Green
} catch {
    Write-Host "❌ Failed to activate virtual environment" -ForegroundColor Red
    exit 1
}

# Upgrade pip
Write-Host "📦 Upgrading pip..." -ForegroundColor Cyan
python -m pip install --upgrade pip

# Install basic dependencies
Write-Host "📦 Installing ZDIMP dependencies..." -ForegroundColor Cyan
try {
    pip install -r requirements-basic.txt
    Write-Host "✅ Dependencies installed successfully" -ForegroundColor Green
} catch {
    Write-Host "❌ Failed to install some dependencies" -ForegroundColor Red
    Write-Host "Continuing with available packages..." -ForegroundColor Yellow
}

# Create necessary directories
Write-Host "📁 Creating application directories..." -ForegroundColor Cyan
$directories = @("data", "models", "logs", "temp")
foreach ($dir in $directories) {
    if (-not (Test-Path $dir)) {
        New-Item -ItemType Directory -Path $dir | Out-Null
        Write-Host "✅ Created directory: $dir" -ForegroundColor Green
    }
}

# Create environment file
Write-Host "📋 Setting up environment configuration..." -ForegroundColor Cyan
if (-not (Test-Path ".env")) {
    Copy-Item "env.modern.example" ".env"
    Write-Host "✅ Environment file created (.env)" -ForegroundColor Green
    Write-Host "⚠️  Please edit .env file with your configuration" -ForegroundColor Yellow
}

# Test the application
Write-Host "🧪 Testing ZDIMP application..." -ForegroundColor Cyan
try {
    # Start the simple version first
    Write-Host "🚀 Starting ZDIMP Simple Version..." -ForegroundColor Green
    Write-Host "=====================================" -ForegroundColor Cyan
    Write-Host "🌐 ZDIMP will be available at: http://localhost:8000" -ForegroundColor Green
    Write-Host "📚 API Documentation: http://localhost:8000/docs" -ForegroundColor Cyan
    Write-Host "🔍 Health Check: http://localhost:8000/health" -ForegroundColor Cyan
    Write-Host "" -ForegroundColor White
    Write-Host "Press Ctrl+C to stop the server" -ForegroundColor Yellow
    Write-Host "=====================================" -ForegroundColor Cyan
    
    # Run the simple application
    python -m uvicorn src.main_simple:app --host 0.0.0.0 --port 8000 --reload
    
} catch {
    Write-Host "❌ Failed to start application" -ForegroundColor Red
    Write-Host "Error: $($_.Exception.Message)" -ForegroundColor Red
}

Write-Host "ZDIMP 2.0 setup completed!" -ForegroundColor Green
