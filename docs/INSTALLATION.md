# 🚀 Installation Guide

<div align="center">

![Installation Guide](https://img.shields.io/badge/Installation-Guide-brightgreen?style=for-the-badge&logo=install)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-blue?style=for-the-badge)
![Difficulty](https://img.shields.io/badge/Difficulty-Intermediate-yellow?style=for-the-badge)

**Complete setup instructions for the n8n YouTube Video Generator System**

</div>

---

## 📋 Table of Contents

- [🎯 Prerequisites](#-prerequisites)
- [⚡ Quick Installation](#-quick-installation)
- [🔧 Detailed Installation](#-detailed-installation)
- [🐳 Docker Installation](#-docker-installation)
- [☁️ Cloud Installation](#-cloud-installation)
- [🔍 Verification](#-verification)
- [🛠️ Configuration](#️-configuration)
- [🧪 Troubleshooting](#-troubleshooting)

---

## 🎯 Prerequisites

### 💻 System Requirements

| Requirement | Minimum | Recommended |
|-------------|---------|-------------|
| **Operating System** | Windows 10, macOS 10.15, Ubuntu 18.04 | Windows 11, macOS 12, Ubuntu 20.04+ |
| **CPU** | 4 cores | 8+ cores |
| **Memory** | 8GB RAM | 16GB+ RAM |
| **Storage** | 50GB free space | 100GB+ SSD |
| **Network** | Broadband | High-speed broadband |

### 🛠️ Software Requirements

#### Required Software

1. **Python 3.9+**
   ```bash
   # Check Python version
   python --version
   # Must be 3.9 or higher

   # Install Python (Ubuntu/Debian)
   sudo apt update
   sudo apt install python3.9 python3.9-pip python3.9-venv

   # Install Python (macOS)
   brew install python@3.9

   # Install Python (Windows)
   # Download from https://python.org/downloads/
   ```

2. **Node.js 16+**
   ```bash
   # Check Node.js version
   node --version
   # Must be 16 or higher

   # Install Node.js (Ubuntu/Debian)
   curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
   sudo apt-get install -y nodejs

   # Install Node.js (macOS)
   brew install node

   # Install Node.js (Windows)
   # Download from https://nodejs.org/
   ```

3. **FFmpeg**
   ```bash
   # Ubuntu/Debian
   sudo apt update
   sudo apt install ffmpeg

   # macOS
   brew install ffmpeg

   # Windows
   # Download from https://ffmpeg.org/download.html
   # Add to PATH environment variable
   ```

4. **Git**
   ```bash
   # Ubuntu/Debian
   sudo apt install git

   # macOS
   brew install git

   # Windows
   # Download from https://git-scm.com/download/win
   ```

#### Optional Software

5. **Redis** (Recommended for caching)
   ```bash
   # Ubuntu/Debian
   sudo apt install redis-server

   # macOS
   brew install redis

   # Windows
   # Download from https://redis.io/download
   ```

6. **Docker** (For containerized deployment)
   ```bash
   # Ubuntu/Debian
   curl -fsSL https://get.docker.com -o get-docker.sh
   sudo sh get-docker.sh

   # macOS
   # Download Docker Desktop from https://docker.com/products/docker-desktop

   # Windows
   # Download Docker Desktop from https://docker.com/products/docker-desktop
   ```

7. **CUDA Toolkit** (For GPU acceleration)
   ```bash
   # Only if you have an NVIDIA GPU
   # Download from https://developer.nvidia.com/cuda-downloads
   ```

---

## ⚡ Quick Installation

### 🎯 One-Command Setup

```bash
# Run the automatic installer
curl -fsSL https://raw.githubusercontent.com/pilotwaffle/n8n-YouTube-Video-Generator-system/main/install.sh | bash
```

### 🐳 Quick Docker Setup

```bash
# Clone and run with Docker Compose
git clone https://github.com/pilotwaffle/n8n-YouTube-Video-Generator-system.git
cd n8n-YouTube-Video-Generator-system
docker-compose up -d
```

### ⚡ 5-Minute Setup (Manual)

```bash
# Step 1: Clone the repository
git clone https://github.com/pilotwaffle/n8n-YouTube-Video-Generator-system.git
cd n8n-YouTube-Video-Generator-system

# Step 2: Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Step 3: Install dependencies
pip install -r requirements.txt

# Step 4: Configure environment
cp .env.example .env
# Edit .env with your API keys

# Step 5: Test installation
python scripts/test-installation.py
```

---

## 🔧 Detailed Installation

### 📂 Step 1: Repository Setup

```bash
# Clone the repository
git clone https://github.com/pilotwaffle/n8n-YouTube-Video-Generator-system.git
cd n8n-YouTube-Video-Generator-system

# Verify the repository structure
ls -la
# You should see directories like voice-cloning/, advanced-editing/, etc.
```

### 🐍 Step 2: Python Environment Setup

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# Linux/macOS:
source venv/bin/activate
# Windows:
venv\Scripts\activate

# Verify Python version
python --version
# Should show Python 3.9.x or higher

# Upgrade pip
pip install --upgrade pip
```

### 📦 Step 3: Install Python Dependencies

```bash
# Install main requirements
pip install -r requirements.txt

# Install Phase 4 requirements (AI and advanced features)
pip install -r requirements-phase4.txt

# Install development dependencies (optional)
pip install -r requirements-dev.txt
```

#### Requirements Files Overview

**requirements.txt** - Core dependencies:
```txt
fastapi==0.104.1
uvicorn==0.24.0
pydantic==2.5.0
moviepy==1.0.3
opencv-python==4.8.1.78
requests==2.31.0
python-multipart==0.0.6
python-dotenv==1.0.0
sqlalchemy==2.0.23
alembic==1.13.0
redis==5.0.1
celery==5.3.4
```

**requirements-phase4.txt** - Advanced features:
```txt
elevenlabs==0.2.26
openai==1.3.8
google-api-python-client==2.108.0
google-auth-httplib2==0.1.1
google-auth-oauthlib==1.1.0
transformers==4.35.2
torch==2.1.1
torchaudio==2.1.1
accelerate==0.24.1
datasets==2.15.0
```

### 🌐 Step 4: Install Node.js and n8n

```bash
# Install n8n globally
npm install -g n8n

# Verify n8n installation
n8n --version

# Test n8n (optional)
n8n start --help
```

### 🗄️ Step 5: Database Setup

```bash
# Initialize SQLite database
python scripts/init_database.py

# Setup Redis cache (if installed)
redis-server --daemonize yes

# Test database connection
python scripts/test-database.py
```

### 🔐 Step 6: API Keys and Configuration

```bash
# Copy environment template
cp .env.example .env

# Edit configuration file
nano .env  # or use your preferred editor
```

**Required API Keys:**

1. **ElevenLabs API Key** (Voice cloning)
   - Sign up at https://elevenlabs.io/
   - Get API key from dashboard
   - Add to `.env`: `ELEVENLABS_API_KEY=your_key_here`

2. **OpenAI API Key** (AI features)
   - Sign up at https://openai.com/
   - Get API key from account settings
   - Add to `.env`: `OPENAI_API_KEY=your_key_here`

3. **Google API Key** (Calendar, YouTube)
   - Go to Google Cloud Console
   - Enable Calendar API and YouTube Data API v3
   - Create credentials
   - Add to `.env`: `GOOGLE_API_KEY=your_key_here`

4. **Google Calendar Credentials**
   - Download OAuth 2.0 credentials
   - Save as `config/google-credentials.json`
   - Add to `.env`: `GOOGLE_CREDENTIALS_FILE=config/google-credentials.json`

### 🧪 Step 7: Installation Verification

```bash
# Run comprehensive test suite
python scripts/test-phase4-complete.py

# Check system status
python scripts/system-check.py

# Validate all components
python scripts/validate-installation.py
```

---

## 🐳 Docker Installation

### 🐋 Development Environment

```bash
# Build development image
docker build -t youtube-generator:dev .

# Run with development settings
docker run -d \
  --name youtube-generator-dev \
  -p 5678:5678 \
  -p 8000:8000 \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/.env:/app/.env \
  youtube-generator:dev
```

### 🏭 Production Environment

```bash
# Use Docker Compose for production
docker-compose -f docker-compose.prod.yml up -d

# Check service status
docker-compose ps

# View logs
docker-compose logs -f
```

#### Docker Compose Production File

Create `docker-compose.prod.yml`:

```yaml
version: '3.8'

services:
  app:
    build:
      context: .
      dockerfile: Dockerfile.prod
    ports:
      - "8000:8000"
    environment:
      - ENVIRONMENT=production
    volumes:
      - ./data:/app/data
      - ./logs:/app/logs
    depends_on:
      - redis
      - db

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data

  db:
    image: postgres:15-alpine
    environment:
      - POSTGRES_DB=youtube_generator
      - POSTGRES_USER=postgres
      - POSTGRES_PASSWORD=password
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"

  n8n:
    image: n8nio/n8n
    ports:
      - "5678:5678"
    environment:
      - N8N_BASIC_AUTH_ACTIVE=true
      - N8N_BASIC_AUTH_USER=admin
      - N8N_BASIC_AUTH_PASSWORD=your_password
    volumes:
      - n8n_data:/home/node/.n8n

volumes:
  redis_data:
  postgres_data:
  n8n_data:
```

---

## ☁️ Cloud Installation

### ☁️ AWS Deployment

```bash
# Deploy to ECS
./scripts/deploy-aws.sh

# The script will:
# 1. Create ECS cluster
# 2. Build and push Docker image
# 3. Create task definition
# 4. Deploy service
# 5. Set up load balancer
```

**Manual AWS Setup:**

1. **Create ECR Repository**
   ```bash
   aws ecr create-repository --repository-name youtube-generator
   ```

2. **Build and Push Image**
   ```bash
   # Get login token
   aws ecr get-login-password --region us-west-2 | docker login --username AWS --password-stdin <account-id>.dkr.ecr.us-west-2.amazonaws.com

   # Build and tag
   docker build -t youtube-generator .
   docker tag youtube-generator:latest <account-id>.dkr.ecr.us-west-2.amazonaws.com/youtube-generator:latest

   # Push
   docker push <account-id>.dkr.ecr.us-west-2.amazonaws.com/youtube-generator:latest
   ```

3. **Deploy to ECS**
   ```bash
   aws ecs create-service \
     --cluster youtube-generator \
     --service-name youtube-generator \
     --task-definition youtube-generator \
     --desired-count 2
   ```

### 🔵 Google Cloud Platform

```bash
# Deploy to Cloud Run
./scripts/deploy-gcp.sh

# The script will:
# 1. Enable Cloud Run API
# 2. Build and push image to Artifact Registry
# 3. Deploy Cloud Run service
# 4. Configure IAM permissions
```

**Manual GCP Setup:**

1. **Enable APIs**
   ```bash
   gcloud services enable run.googleapis.com
   gcloud services enable artifactregistry.googleapis.com
   ```

2. **Build and Deploy**
   ```bash
   # Build image
   gcloud builds submit --tag gcr.io/PROJECT_ID/youtube-generator

   # Deploy to Cloud Run
   gcloud run deploy youtube-generator \
     --image gcr.io/PROJECT_ID/youtube-generator \
     --platform managed \
     --region us-central1 \
     --allow-unauthenticated
   ```

### 🟦 Microsoft Azure

```bash
# Deploy to Container Instances
./scripts/deploy-azure.sh

# The script will:
# 1. Create resource group
# 2. Create container registry
# 3. Build and push image
# 4. Deploy container instance
```

---

## 🔍 Verification

### ✅ System Health Check

```bash
# Run comprehensive health check
python scripts/system-check.py

# Expected output:
# ✅ Python 3.9+ installed
# ✅ Node.js 16+ installed
# ✅ FFmpeg installed
# ✅ Git installed
# ✅ Virtual environment activated
# ✅ Dependencies installed
# ✅ Database initialized
# ✅ API keys configured
# ✅ n8n installed
# ✅ All components ready
```

### 🧪 Component Tests

```bash
# Test individual components
python scripts/test-voice-cloning.py
python scripts/test-advanced-editing.py
python scripts/test-content-calendar.py
python scripts/test-integrations.py

# Run all tests
python scripts/test-phase4-complete.py
```

### 🌐 Web Interface Verification

```bash
# Start the application
python main.py

# In another terminal, test endpoints
curl http://localhost:8000/api/health
# Expected: {"status": "healthy", "version": "4.0.0"}

curl http://localhost:8000/docs
# Should show Swagger documentation

# Access n8n interface
# Open browser to http://localhost:5678
```

### 📊 Performance Validation

```bash
# Run performance benchmarks
python scripts/benchmark-complete.py

# Check memory usage
python scripts/memory-usage.py

# Test concurrent processing
python scripts/test-concurrency.py
```

---

## 🛠️ Configuration

### 📁 Directory Structure Setup

```bash
# Create necessary directories
mkdir -p data/{videos,audio,temp,profiles}
mkdir -p logs/{application,performance,errors}
mkdir -p config
mkdir -p backups
mkdir -p outputs/{videos,audio,thumbnails}

# Set permissions
chmod 755 data logs config backups outputs
chmod +x scripts/*.sh
```

### 🔧 Environment Configuration

Complete `.env` file configuration:

```env
# ===========================================
# System Configuration
# ===========================================
ENVIRONMENT=development
DEBUG=true
LOG_LEVEL=INFO
LOG_FILE=logs/application.log

# ===========================================
# Database Configuration
# ===========================================
DATABASE_URL=sqlite:///data/youtube_generator.db
REDIS_URL=redis://localhost:6379

# ===========================================
# API Configuration
# ===========================================
API_HOST=localhost
API_PORT=8000
API_RATE_LIMIT=100
CORS_ORIGINS=http://localhost:3000

# ===========================================
# File Storage Configuration
# ===========================================
TEMP_DIR=temp
OUTPUT_DIR=output
MAX_FILE_SIZE=500MB
STORAGE_TYPE=local

# ===========================================
# Processing Configuration
# ===========================================
MAX_CONCURRENT_VIDEOS=5
WORKER_TIMEOUT=300
MAX_VIDEO_DURATION=1800
QUALITY_PRESET=high
GPU_ACCELERATION=true

# ===========================================
# n8n Configuration
# ===========================================
N8N_HOST=localhost
N8N_PORT=5678
N8N_BASIC_AUTH_ACTIVE=true
N8N_BASIC_AUTH_USER=admin
N8N_BASIC_AUTH_PASSWORD=change_this_password
N8N_PATH_WORKFLOWS=data/n8n_workflows

# ===========================================
# Security Configuration
# ===========================================
JWT_SECRET=your_jwt_secret_key_here
ENCRYPTION_KEY=your_encryption_key_here
SESSION_TIMEOUT=3600

# ===========================================
# Performance Configuration
# ===========================================
CACHE_TTL=3600
BATCH_SIZE=10
MAX_QUEUE_SIZE=100
CLEANUP_INTERVAL=3600
```

### 🗄️ Database Migration

```bash
# Initialize database tables
python scripts/init_database.py

# Run migrations (if upgrading)
python scripts/migrate_database.py

# Create admin user
python scripts/create_admin.py
```

### 🔐 Security Setup

```bash
# Generate secure keys
python scripts/generate-keys.py

# Set up SSL certificates (production)
./scripts/setup-ssl.sh

# Configure firewall
./scripts/setup-firewall.sh
```

---

## 🧪 Troubleshooting

### 🔍 Common Issues

#### Python Installation Issues

**Problem**: Python version not found or too old
```bash
# Check multiple Python versions
python3 --version
python3.9 --version

# Install specific Python version
pyenv install 3.9.18
pyenv global 3.9.18
```

#### Dependency Installation Issues

**Problem**: `pip install` fails with build errors
```bash
# Update build tools
pip install --upgrade pip setuptools wheel

# Install system dependencies
# Ubuntu/Debian:
sudo apt install python3-dev build-essential
# macOS:
xcode-select --install
# Windows:
# Install Visual Studio Build Tools
```

#### FFmpeg Not Found

**Problem**: FFmpeg not in PATH
```bash
# Find FFmpeg installation
which ffmpeg
ffmpeg -version

# Add to PATH (Linux/macOS)
export PATH=$PATH:/usr/local/bin/ffmpeg

# Add to PATH (Windows)
# Go to System Properties > Environment Variables > PATH
# Add FFmpeg installation directory
```

#### API Key Issues

**Problem**: API authentication failures
```bash
# Test API keys individually
python scripts/test-api-keys.py

# Verify .env file format
cat .env | grep -E "API_KEY|CREDENTIALS"
```

#### Database Connection Issues

**Problem**: Cannot connect to database
```bash
# Test database connection
python scripts/test-database.py

# Reset database
python scripts/reset_database.py
```

#### n8n Connection Issues

**Problem**: Cannot access n8n interface
```bash
# Check n8n status
ps aux | grep n8n

# Restart n8n
pkill n8n
n8n start

# Check port availability
netstat -tulpn | grep 5678
```

### 🔧 Performance Issues

#### Slow Video Processing

**Solutions**:
```bash
# Enable GPU acceleration
export GPU_ACCELERATION=true

# Increase worker processes
export WORKER_PROCESSES=4

# Optimize FFmpeg settings
export FFMPEG_PRESET=fast
```

#### Memory Issues

**Solutions**:
```bash
# Monitor memory usage
python scripts/memory-monitor.py

# Optimize batch size
export BATCH_SIZE=5

# Enable memory cleanup
python scripts/cleanup-memory.py
```

### 📞 Getting Help

1. **Check Logs**
   ```bash
   tail -f logs/application.log
   tail -f logs/error.log
   ```

2. **Run Diagnostics**
   ```bash
   python scripts/diagnostics.py
   ```

3. **Community Support**
   - GitHub Issues: https://github.com/pilotwaffle/n8n-YouTube-Video-Generator-system/issues
   - GitHub Discussions: https://github.com/pilotwaffle/n8n-YouTube-Video-Generator-system/discussions

4. **Professional Support**
   - Email: support@pilotwaffle.com
   - Documentation: https://pilotwaffle.github.io/n8n-YouTube-Video-Generator-system

---

## ✅ Installation Complete!

Congratulations! You have successfully installed the n8n YouTube Video Generator System.

### 🎯 Next Steps

1. **[User Guide](USER_GUIDE.md)** - Learn how to use the system
2. **[API Documentation](API_DOCUMENTATION.md)** - Explore the API
3. **[Configuration Guide](../README.md#️-configuration)** - Customize your setup
4. **[Testing Guide](../README.md#-testing)** - Verify everything works

### 🚀 Quick Start

```bash
# Start the application
python main.py

# Access the web interface
# API: http://localhost:8000/docs
# n8n: http://localhost:5678

# Generate your first video
python scripts/generate-sample-video.py
```

### 📚 Resources

- **Documentation**: [docs/](../docs/)
- **Examples**: [examples/](../examples/)
- **Templates**: [templates/](../templates/)
- **Community**: [GitHub Discussions](https://github.com/pilotwaffle/n8n-YouTube-Video-Generator-system/discussions)

---

*Installation Guide Version: 4.0.0 | Last Updated: November 2024*