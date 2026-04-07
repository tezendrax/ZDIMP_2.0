# 🚀 ZDIMP 2.0 Deployment Commands

## Quick Deploy Commands (Copy & Paste)

### 1. **One-Command Setup & Deploy**
```powershell
# Complete setup and start in one command
python -m venv venv && venv\Scripts\Activate.ps1 && pip install fastapi uvicorn pydantic && mkdir data, models, logs, temp -Force && Copy-Item "env.modern.example" ".env" && python -m uvicorn src.main_simple:app --host 0.0.0.0 --port 8000 --reload
```

### 2. **Step-by-Step Deployment**

#### Step 1: Navigate to Project Directory
```powershell
cd "C:\Users\hp\Desktop\ZDIMP - Copy - Copy"
```

#### Step 2: Create/Recreate Virtual Environment
```powershell
# Remove existing venv if it exists
if (Test-Path "venv") { Remove-Item -Recurse -Force "venv" }

# Create new virtual environment
python -m venv venv
```

#### Step 3: Activate Virtual Environment
```powershell
# Activate virtual environment
& "venv\Scripts\Activate.ps1"
```

#### Step 4: Install Dependencies
```powershell
# Upgrade pip first
python -m pip install --upgrade pip

# Install essential packages
pip install fastapi uvicorn pydantic pydantic-settings sqlalchemy aiosqlite python-jose python-multipart python-dotenv structlog scikit-learn pandas numpy joblib pytest pytest-asyncio httpx black isort
```

#### Step 5: Create Required Directories
```powershell
# Create application directories
mkdir data, models, logs, temp -Force
```

#### Step 6: Setup Environment Configuration
```powershell
# Copy environment template
Copy-Item "env.modern.example" ".env"
```

#### Step 7: Start the Application
```powershell
# Start ZDIMP Simple Version
python -m uvicorn src.main_simple:app --host 0.0.0.0 --port 8000 --reload
```

---

## 🔧 **Alternative Deployment Methods**

### Method 1: Using the Setup Script (Fixed)
```powershell
# Run the automated setup (if script is fixed)
powershell -ExecutionPolicy Bypass -File "setup-zdimp.ps1"
```

### Method 2: Docker Deployment
```powershell
# Start with Docker Compose (if Docker is installed)
docker-compose -f docker-compose.dev.yml up -d

# Or for production
docker-compose -f docker-compose.modern.yml up -d
```

### Method 3: Direct Python Execution
```powershell
# Activate venv and run directly
venv\Scripts\Activate.ps1
python src/main_simple.py
```

---

## 🚀 **Quick Start Scripts**

### Create a Quick Deploy Script
```powershell
# Create deploy.ps1
@"
Write-Host "🚀 ZDIMP 2.0 Quick Deploy" -ForegroundColor Green
Write-Host "=========================" -ForegroundColor Cyan

# Navigate to project directory
Set-Location "C:\Users\hp\Desktop\ZDIMP - Copy - Copy"

# Remove existing venv
if (Test-Path "venv") { 
    Write-Host "📁 Removing existing virtual environment..." -ForegroundColor Yellow
    Remove-Item -Recurse -Force "venv" 
}

# Create virtual environment
Write-Host "🔧 Creating virtual environment..." -ForegroundColor Cyan
python -m venv venv

# Activate virtual environment
Write-Host "🔧 Activating virtual environment..." -ForegroundColor Cyan
& "venv\Scripts\Activate.ps1"

# Install dependencies
Write-Host "📦 Installing dependencies..." -ForegroundColor Cyan
pip install fastapi uvicorn pydantic pydantic-settings sqlalchemy aiosqlite python-jose python-multipart python-dotenv structlog

# Create directories
Write-Host "📁 Creating directories..." -ForegroundColor Cyan
mkdir data, models, logs, temp -Force

# Setup environment
Write-Host "📋 Setting up environment..." -ForegroundColor Cyan
if (-not (Test-Path ".env")) {
    Copy-Item "env.modern.example" ".env"
}

# Start application
Write-Host "🚀 Starting ZDIMP..." -ForegroundColor Green
Write-Host "🌐 Available at: http://localhost:8000" -ForegroundColor Cyan
Write-Host "📚 API Docs: http://localhost:8000/docs" -ForegroundColor Cyan
Write-Host "Press Ctrl+C to stop" -ForegroundColor Yellow

python -m uvicorn src.main_simple:app --host 0.0.0.0 --port 8000 --reload
"@ | Out-File -FilePath "deploy.ps1" -Encoding UTF8
```

### Run the Quick Deploy Script
```powershell
# Execute the deploy script
powershell -ExecutionPolicy Bypass -File "deploy.ps1"
```

---

## 🔍 **Verification Commands**

### Test Application Health
```powershell
# Test health endpoint
curl http://localhost:8000/health

# Test main dashboard
curl http://localhost:8000/

# Test API documentation
curl http://localhost:8000/docs
```

### Check if Application is Running
```powershell
# Check if port 8000 is in use
netstat -an | findstr :8000

# Check running processes
Get-Process | Where-Object {$_.ProcessName -like "*python*"}
```

---

## 🛠️ **Troubleshooting Commands**

### If Virtual Environment Issues
```powershell
# Remove and recreate venv
Remove-Item -Recurse -Force venv
python -m venv venv
& "venv\Scripts\Activate.ps1"
```

### If Port 8000 is Busy
```powershell
# Use different port
python -m uvicorn src.main_simple:app --host 0.0.0.0 --port 8001 --reload
```

### If Dependencies Missing
```powershell
# Install minimal requirements
pip install fastapi uvicorn pydantic

# Or install from requirements file
pip install -r requirements-basic.txt
```

---

## 📋 **Complete Deployment Checklist**

- [ ] Navigate to project directory
- [ ] Remove existing virtual environment (if exists)
- [ ] Create new virtual environment
- [ ] Activate virtual environment
- [ ] Upgrade pip
- [ ] Install dependencies
- [ ] Create required directories
- [ ] Setup environment file
- [ ] Start application
- [ ] Test health endpoint
- [ ] Verify dashboard access
- [ ] Check API documentation

---

## 🌐 **Access URLs After Deployment**

| Service | URL | Description |
|---------|-----|-------------|
| **Main Dashboard** | http://localhost:8000 | ZDIMP Interface |
| **API Documentation** | http://localhost:8000/docs | Swagger UI |
| **Health Check** | http://localhost:8000/health | System Status |
| **Alternative Docs** | http://localhost:8000/redoc | ReDoc UI |

---

## ⚡ **One-Line Deploy (Copy This)**

```powershell
cd "C:\Users\hp\Desktop\ZDIMP - Copy - Copy" && if (Test-Path "venv") { Remove-Item -Recurse -Force "venv" } && python -m venv venv && & "venv\Scripts\Activate.ps1" && pip install fastapi uvicorn pydantic pydantic-settings sqlalchemy aiosqlite python-jose python-multipart python-dotenv structlog && mkdir data, models, logs, temp -Force && if (-not (Test-Path ".env")) { Copy-Item "env.modern.example" ".env" } && python -m uvicorn src.main_simple:app --host 0.0.0.0 --port 8000 --reload
```

**That's it! Your ZDIMP platform will be running at http://localhost:8000** 🚀
