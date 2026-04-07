# 🚀 ZDIMP 2.0 Quick Start Guide

## 🎯 **Get ZDIMP Running in 5 Minutes**

This guide will get you up and running with ZDIMP 2.0 quickly, regardless of your current setup.

---

## 📋 **Prerequisites Check**

### Option 1: Automated Setup (Recommended)
If you don't have Python installed or want an automated setup:

```powershell
# Run the automated setup script
.\setup-zdimp.ps1
```

This will:
- ✅ Install Python 3.11 if needed
- ✅ Create virtual environment
- ✅ Install dependencies
- ✅ Start ZDIMP automatically

### Option 2: Manual Setup
If you prefer manual control:

---

## 🔧 **Manual Setup Steps**

### Step 1: Install Python (if needed)
1. Download Python 3.11+ from https://www.python.org/downloads/
2. During installation, check "Add Python to PATH"
3. Verify installation:
   ```bash
   python --version
   ```

### Step 2: Setup Virtual Environment
```bash
# Create virtual environment
python -m venv venv

# Activate it (Windows)
venv\Scripts\activate

# Activate it (Linux/Mac)
source venv/bin/activate
```

### Step 3: Install Dependencies
```bash
# Install basic dependencies
pip install -r requirements-basic.txt
```

### Step 4: Create Environment File
```bash
# Copy environment template
copy env.modern.example .env

# Edit .env with your settings (optional for demo)
```

### Step 5: Start ZDIMP
```bash
# Start the simple version
python -m uvicorn src.main_simple:app --host 0.0.0.0 --port 8000 --reload
```

---

## 🌐 **Access ZDIMP**

Once started, access these URLs:

| Service | URL | Description |
|---------|-----|-------------|
| **Main Application** | http://localhost:8000 | Main ZDIMP interface |
| **API Documentation** | http://localhost:8000/docs | Interactive API docs |
| **Health Check** | http://localhost:8000/health | System health status |
| **Alternative Docs** | http://localhost:8000/redoc | ReDoc documentation |

---

## 🧪 **Test the Installation**

### Quick Test
```bash
# In a new terminal/PowerShell window:
python test-zdimp.py
```

### Manual Test
1. Open http://localhost:8000 in your browser
2. You should see the ZDIMP welcome page
3. Go to http://localhost:8000/docs for API documentation
4. Try the health check: http://localhost:8000/health

---

## 📊 **Try the APIs**

### 1. Health Check
```bash
curl http://localhost:8000/health
```

### 2. Create a Demo Migration
```bash
curl -X POST "http://localhost:8000/api/v1/migrations/" \
     -H "Content-Type: application/json" \
     -d '{
       "source_database": "demo_source",
       "target_database": "demo_target",
       "strategy": "demo"
     }'
```

### 3. List Migrations
```bash
curl http://localhost:8000/api/v1/migrations/
```

### 4. Check Migration Progress
```bash
curl http://localhost:8000/api/v1/migrations/demo-12345/progress
```

---

## 🔧 **Next Steps**

### For Development
1. **Enable Full Features**: Set up PostgreSQL and Redis for full functionality
   ```bash
   docker-compose -f docker-compose.dev.yml up -d
   ```

2. **Switch to Full Version**: Use `src.main:app` instead of `src.main_simple:app`

3. **Install Complete Dependencies**:
   ```bash
   pip install -r requirements-modern.txt
   ```

### For Production
1. **Use Production Stack**:
   ```bash
   docker-compose -f docker-compose.modern.yml up -d
   ```

2. **Configure Environment**: Edit `.env` with production settings

3. **Set up SSL**: Configure SSL certificates for HTTPS

---

## 🐳 **Docker Quick Start**

### Simple Development
```bash
# Start basic services
docker-compose -f docker-compose.dev.yml up -d

# View logs
docker-compose -f docker-compose.dev.yml logs -f
```

### Full Production Stack
```bash
# Start complete stack with monitoring
docker-compose -f docker-compose.modern.yml up -d

# Access services:
# - ZDIMP: https://localhost
# - Grafana: http://localhost:3000
# - Prometheus: http://localhost:9090
# - Jaeger: http://localhost:16686
```

---

## 🛠️ **Troubleshooting**

### Common Issues

#### 1. Python Not Found
```powershell
# Install Python from Microsoft Store or python.org
# Or run the automated setup:
.\setup-zdimp.ps1
```

#### 2. Port 8000 Already in Use
```bash
# Use a different port
python -m uvicorn src.main_simple:app --host 0.0.0.0 --port 8001
```

#### 3. Dependencies Installation Failed
```bash
# Try basic installation
pip install fastapi uvicorn pydantic

# Then start with minimal features
python src/main_simple.py
```

#### 4. Virtual Environment Issues
```bash
# Remove and recreate
rmdir /s venv
python -m venv venv
venv\Scripts\activate
```

### Getting Help

1. **Check Logs**: Look at console output for error messages
2. **Health Check**: Visit http://localhost:8000/health
3. **API Docs**: Use http://localhost:8000/docs to test endpoints
4. **Issues**: Report problems on GitHub

---

## 📚 **What's Working**

### ✅ Current Features (Simple Version)
- **FastAPI Application** with auto-documentation
- **Health Monitoring** endpoints
- **Migration APIs** (demo mode)
- **CORS Support** for web applications
- **Exception Handling** with proper error responses
- **Structured Logging** for debugging

### 🔄 Coming Online (Full Version)
- **Database Integration** (PostgreSQL/MySQL)
- **Redis State Management** for real-time updates
- **AI/ML Strategy Selection** for optimal migrations
- **Authentication & Security** with JWT tokens
- **Real-time Progress Streaming** via WebSockets
- **Comprehensive Monitoring** with Prometheus/Grafana

---

## 🎉 **Success!**

If you can access http://localhost:8000 and see the ZDIMP welcome page, you're ready to go!

**Next:** Explore the API documentation at http://localhost:8000/docs to see all available endpoints.

---

## 📞 **Support**

- **Documentation**: http://localhost:8000/docs
- **Health Status**: http://localhost:8000/health
- **Test Suite**: Run `python test-zdimp.py`
- **Configuration**: Edit `.env` file for customization

**Welcome to ZDIMP 2.0! 🚀**
