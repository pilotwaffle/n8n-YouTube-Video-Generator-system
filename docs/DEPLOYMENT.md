# 🚀 Deployment Guide

<div align="center">

![Deployment Guide](https://img.shields.io/badge/Deployment-Guide-green?style=for-the-badge&logo=rocket)
![Level](https://img.shields.io/badge/Level-Intermediate-orange?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Production_Ready-success?style=for-the-badge)

**Comprehensive deployment guide for the n8n YouTube Video Generator System**

</div>

---

## 📋 Table of Contents

- [🎯 Deployment Overview](#-deployment-overview)
- [🏠 Development Deployment](#-development-deployment)
- [🧪 Testing/Staging Deployment](#-testingstaging-deployment)
- [🏭 Production Deployment](#-production-deployment)
- [☁️ Cloud Deployment](#️-cloud-deployment)
- [🔧 Configuration Management](#-configuration-management)
- [📊 Monitoring & Logging](#-monitoring--logging)
- [🔒 Security Hardening](#-security-hardening)
- [🔄 CI/CD Pipeline](#-cicd-pipeline)
- [🧹 Maintenance](#-maintenance)

---

## 🎯 Deployment Overview

### 🏗️ Architecture Options

#### 1. Single Server Deployment
- **Use Case**: Small projects, development, testing
- **Resources**: 1 server, Docker Compose
- **Scalability**: Limited, vertical scaling only

#### 2. Multi-Server Deployment
- **Use Case**: Medium projects, production
- **Resources**: Load balancer + app servers
- **Scalability**: Horizontal scaling possible

#### 3. Container Orchestration
- **Use Case**: Large projects, enterprise
- **Resources**: Kubernetes cluster
- **Scalability**: Full auto-scaling

#### 4. Cloud-Native Deployment
- **Use Case**: Cloud-first organizations
- **Resources**: Managed services, serverless
- **Scalability**: Infinite, pay-as-you-go

### 📊 Resource Requirements

| Deployment Type | CPU | Memory | Storage | Network |
|-----------------|-----|--------|---------|---------|
| **Development** | 2 cores | 4GB | 50GB SSD | 100Mbps |
| **Testing** | 4 cores | 8GB | 100GB SSD | 500Mbps |
| **Production** | 8+ cores | 16GB+ | 500GB+ SSD | 1Gbps+ |
| **Enterprise** | 16+ cores | 32GB+ | 1TB+ SSD | 10Gbps+ |

---

## 🏠 Development Deployment

### 🐳 Docker Compose Setup

#### Quick Start
```bash
# Clone repository
git clone https://github.com/pilotwaffle/n8n-YouTube-Video-Generator-system.git
cd n8n-YouTube-Video-Generator-system

# Copy environment file
cp .env.example .env

# Edit configuration
nano .env

# Start services
docker-compose up -d

# Check status
docker-compose ps

# View logs
docker-compose logs -f
```

#### Development Docker Compose
```yaml
# docker-compose.dev.yml
version: '3.8'

services:
  app:
    build:
      context: .
      dockerfile: Dockerfile.dev
    ports:
      - "8000:8000"
    environment:
      - ENVIRONMENT=development
      - DEBUG=true
      - DATABASE_URL=postgresql://postgres:password@db:5432/youtube_generator_dev
      - REDIS_URL=redis://redis:6379
    volumes:
      - .:/app
      - /app/venv  # Exclude virtual environment
      - ./data:/app/data
      - ./logs:/app/logs
    depends_on:
      - db
      - redis
    command: python main.py --reload --debug
    restart: unless-stopped

  db:
    image: postgres:15-alpine
    environment:
      - POSTGRES_DB=youtube_generator_dev
      - POSTGRES_USER=postgres
      - POSTGRES_PASSWORD=password
    ports:
      - "5432:5432"
    volumes:
      - postgres_dev_data:/var/lib/postgresql/data
    restart: unless-stopped

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_dev_data:/data
    restart: unless-stopped

  n8n:
    image: n8nio/n8n:latest
    ports:
      - "5678:5678"
    environment:
      - N8N_BASIC_AUTH_ACTIVE=false
      - N8N_HOST=localhost
      - N8N_PORT=5678
      - N8N_LOG_LEVEL=debug
    volumes:
      - n8n_dev_data:/home/node/.n8n
    restart: unless-stopped

volumes:
  postgres_dev_data:
  redis_dev_data:
  n8n_dev_data:
```

### 🔧 Development Configuration

#### Environment Variables
```env
# Development environment
ENVIRONMENT=development
DEBUG=true
LOG_LEVEL=DEBUG

# Database
DATABASE_URL=postgresql://postgres:password@localhost:5432/youtube_generator_dev
REDIS_URL=redis://localhost:6379

# Development ports
API_PORT=8000
N8N_PORT=5678

# File paths
TEMP_DIR=./temp
OUTPUT_DIR=./output
LOG_FILE=./logs/application.log

# API keys (development values)
ELEVENLABS_API_KEY=dev_key_here
OPENAI_API_KEY=dev_key_here
GOOGLE_API_KEY=dev_key_here

# Development features
RELOAD_ON_CHANGE=true
ENABLE_DEBUG_BAR=true
ENABLE_PROFILER=true
```

---

## 🧪 Testing/Staging Deployment

### 🎯 Staging Configuration

#### Staging Docker Compose
```yaml
# docker-compose.staging.yml
version: '3.8'

services:
  app:
    image: youtube-generator:staging
    ports:
      - "8000:8000"
    environment:
      - ENVIRONMENT=staging
      - DEBUG=false
      - DATABASE_URL=postgresql://postgres:${DB_PASSWORD}@db:5432/youtube_generator_staging
      - REDIS_URL=redis://redis:6379
    volumes:
      - ./data:/app/data
      - ./logs:/app/logs
    depends_on:
      - db
      - redis
    restart: unless-stopped
    deploy:
      replicas: 2
      resources:
        limits:
          cpus: '2.0'
          memory: 4G
        reservations:
          cpus: '1.0'
          memory: 2G

  db:
    image: postgres:15-alpine
    environment:
      - POSTGRES_DB=youtube_generator_staging
      - POSTGRES_USER=postgres
      - POSTGRES_PASSWORD=${DB_PASSWORD}
    volumes:
      - postgres_staging_data:/var/lib/postgresql/data
      - ./scripts/staging-init.sql:/docker-entrypoint-initdb.d/init.sql
    restart: unless-stopped

  redis:
    image: redis:7-alpine
    volumes:
      - redis_staging_data:/data
    restart: unless-stopped

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/staging.conf:/etc/nginx/nginx.conf:ro
      - ./ssl/staging:/etc/nginx/ssl:ro
    depends_on:
      - app
    restart: unless-stopped

volumes:
  postgres_staging_data:
  redis_staging_data:
```

### 🧪 Automated Testing

#### Staging Tests
```bash
#!/bin/bash
# scripts/test-staging.sh

echo "Running staging deployment tests..."

# 1. Health check
echo "Checking application health..."
curl -f http://staging.your-domain.com/api/health || exit 1

# 2. API endpoints
echo "Testing API endpoints..."
curl -X POST http://staging.your-domain.com/api/voice/clone \
  -H "Content-Type: application/json" \
  -d '{"text": "Test", "profile_id": "test"}' || exit 1

# 3. Database connectivity
echo "Testing database..."
python scripts/test-db-connection.py --environment=staging || exit 1

# 4. Redis connectivity
echo "Testing Redis..."
python scripts/test-redis-connection.py --environment=staging || exit 1

# 5. n8n connectivity
echo "Testing n8n..."
curl -f http://staging.your-domain.com:5678 || exit 1

echo "All staging tests passed!"
```

---

## 🏭 Production Deployment

### 🚀 Production Architecture

#### High-Level Architecture
```
Internet → CDN → Load Balancer → Web Servers → Application Servers → Database
                                            ↓
                                      n8n Cluster
                                            ↓
                                      Redis Cluster
                                            ↓
                                     File Storage
```

### 🐳 Production Dockerfile

#### Multi-stage Build
```dockerfile
# Dockerfile.prod
FROM python:3.11-slim as builder

# Install build dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Create virtual environment
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy and install requirements
COPY requirements.txt requirements-phase4.txt ./
RUN pip install --no-cache-dir -r requirements.txt
RUN pip install --no-cache-dir -r requirements-phase4.txt

# Production stage
FROM python:3.11-slim

# Install runtime dependencies
RUN apt-get update && apt-get install -y \
    ffmpeg \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user
RUN groupadd -r appuser && useradd -r -g appuser appuser

# Copy virtual environment
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Create application directory
WORKDIR /app
COPY --chown=appuser:appuser . .

# Set permissions
RUN mkdir -p /app/data /app/logs /app/output /app/temp
RUN chown -R appuser:appuser /app

# Switch to non-root user
USER appuser

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/api/health || exit 1

# Expose port
EXPOSE 8000

# Start application
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "4", "--worker-class", "uvicorn.workers.UvicornWorker", "main:app"]
```

### 🔄 Production Docker Compose

#### Production Configuration
```yaml
# docker-compose.prod.yml
version: '3.8'

services:
  app:
    build:
      context: .
      dockerfile: Dockerfile.prod
    environment:
      - ENVIRONMENT=production
      - DATABASE_URL=postgresql://postgres:${DB_PASSWORD}@db:5432/youtube_generator
      - REDIS_URL=redis://redis:6379
    volumes:
      - ./data:/app/data
      - ./logs:/app/logs
      - ./output:/app/output
      - ./temp:/app/temp
    depends_on:
      - db
      - redis
    restart: unless-stopped
    deploy:
      replicas: 3
      resources:
        limits:
          cpus: '2.0'
          memory: 4G
        reservations:
          cpus: '1.0'
          memory: 2G
      update_config:
        parallelism: 1
        delay: 10s
        failure_action: rollback

  db:
    image: postgres:15-alpine
    environment:
      - POSTGRES_DB=youtube_generator
      - POSTGRES_USER=postgres
      - POSTGRES_PASSWORD=${DB_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./backups:/backups
    restart: unless-stopped
    deploy:
      resources:
        limits:
          cpus: '2.0'
          memory: 4G

  redis:
    image: redis:7-alpine
    volumes:
      - redis_data:/data
    restart: unless-stopped
    deploy:
      resources:
        limits:
          cpus: '1.0'
          memory: 2G

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/prod.conf:/etc/nginx/nginx.conf:ro
      - ./ssl:/etc/nginx/ssl:ro
      - ./static:/var/www/static:ro
    depends_on:
      - app
    restart: unless-stopped
    deploy:
      replicas: 2

  n8n:
    image: n8nio/n8n:latest
    environment:
      - N8N_BASIC_AUTH_ACTIVE=true
      - N8N_BASIC_AUTH_USER=${N8N_USER}
      - N8N_BASIC_AUTH_PASSWORD=${N8N_PASSWORD}
      - WEBHOOK_URL=https://your-domain.com/webhooks
      - DATABASE_TYPE=postgresdb
      - DATABASE_POSTGRESDB_HOST=db
      - DATABASE_POSTGRESDB_PORT=5432
      - DATABASE_POSTGRESDB_DATABASE=youtube_generator
      - DATABASE_POSTGRESDB_USER=postgres
      - DATABASE_POSTGRESDB_PASSWORD=${DB_PASSWORD}
    volumes:
      - n8n_data:/home/node/.n8n
    depends_on:
      - db
    restart: unless-stopped

volumes:
  postgres_data:
  redis_data:
  n8n_data:
```

### 🌐 Nginx Configuration

#### Production Nginx
```nginx
# nginx/prod.conf
user nginx;
worker_processes auto;
error_log /var/log/nginx/error.log warn;
pid /var/run/nginx.pid;

events {
    worker_connections 1024;
    use epoll;
    multi_accept on;
}

http {
    include /etc/nginx/mime.types;
    default_type application/octet-stream;

    # Logging
    log_format main '$remote_addr - $remote_user [$time_local] "$request" '
                   '$status $body_bytes_sent "$http_referer" '
                   '"$http_user_agent" "$http_x_forwarded_for"';

    access_log /var/log/nginx/access.log main;

    # Performance
    sendfile on;
    tcp_nopush on;
    tcp_nodelay on;
    keepalive_timeout 65;
    types_hash_max_size 2048;
    client_max_body_size 100M;

    # Gzip compression
    gzip on;
    gzip_vary on;
    gzip_min_length 1024;
    gzip_types text/plain text/css text/xml text/javascript
               application/javascript application/xml+rss application/json;

    # Rate limiting
    limit_req_zone $binary_remote_addr zone=api:10m rate=10r/s;
    limit_req_zone $binary_remote_addr zone=login:10m rate=1r/s;

    # Upstream servers
    upstream app_servers {
        least_conn;
        server app:8000 max_fails=3 fail_timeout=30s;
        keepalive 32;
    }

    # HTTPS redirect
    server {
        listen 80;
        server_name your-domain.com www.your-domain.com;
        return 301 https://$server_name$request_uri;
    }

    # Main server
    server {
        listen 443 ssl http2;
        server_name your-domain.com www.your-domain.com;

        # SSL configuration
        ssl_certificate /etc/nginx/ssl/cert.pem;
        ssl_certificate_key /etc/nginx/ssl/key.pem;
        ssl_protocols TLSv1.2 TLSv1.3;
        ssl_ciphers ECDHE-RSA-AES256-GCM-SHA512:DHE-RSA-AES256-GCM-SHA512;
        ssl_prefer_server_ciphers off;
        ssl_session_cache shared:SSL:10m;
        ssl_session_timeout 10m;

        # Security headers
        add_header X-Frame-Options DENY always;
        add_header X-Content-Type-Options nosniff always;
        add_header X-XSS-Protection "1; mode=block" always;
        add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
        add_header Referrer-Policy "strict-origin-when-cross-origin" always;

        # API routes
        location /api/ {
            limit_req zone=api burst=20 nodelay;
            proxy_pass http://app_servers;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
            proxy_connect_timeout 30s;
            proxy_send_timeout 30s;
            proxy_read_timeout 30s;
        }

        # Auth routes with stricter rate limiting
        location /api/auth/ {
            limit_req zone=login burst=5 nodelay;
            proxy_pass http://app_servers;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
        }

        # Static files
        location /static/ {
            alias /var/www/static/;
            expires 1y;
            add_header Cache-Control "public, immutable";
        }

        # Health check
        location /health {
            proxy_pass http://app_servers/api/health;
            access_log off;
        }
    }
}
```

---

## ☁️ Cloud Deployment

### ☁️ AWS Deployment

#### ECS Task Definition
```json
{
  "family": "youtube-generator",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "2048",
  "memory": "4096",
  "executionRoleArn": "arn:aws:iam::account:role/ecsTaskExecutionRole",
  "taskRoleArn": "arn:aws:iam::account:role/ecsTaskRole",
  "containerDefinitions": [
    {
      "name": "app",
      "image": "your-account.dkr.ecr.region.amazonaws.com/youtube-generator:latest",
      "portMappings": [
        {
          "containerPort": 8000,
          "protocol": "tcp"
        }
      ],
      "environment": [
        {
          "name": "ENVIRONMENT",
          "value": "production"
        }
      ],
      "secrets": [
        {
          "name": "DATABASE_URL",
          "valueFrom": "arn:aws:secretsmanager:region:account:secret:database-url"
        },
        {
          "name": "ELEVENLABS_API_KEY",
          "valueFrom": "arn:aws:secretsmanager:region:account:secret:elevenlabs-key"
        }
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/youtube-generator",
          "awslogs-region": "us-west-2",
          "awslogs-stream-prefix": "ecs"
        }
      },
      "healthCheck": {
        "command": ["CMD-SHELL", "curl -f http://localhost:8000/api/health || exit 1"],
        "interval": 30,
        "timeout": 5,
        "retries": 3
      }
    }
  ]
}
```

#### Terraform Configuration
```hcl
# terraform/main.tf

provider "aws" {
  region = var.aws_region
}

# VPC
resource "aws_vpc" "main" {
  cidr_block           = "10.0.0.0/16"
  enable_dns_support   = true
  enable_dns_hostnames = true

  tags = {
    Name = "youtube-generator-vpc"
  }
}

# ECS Cluster
resource "aws_ecs_cluster" "main" {
  name = "youtube-generator"

  setting {
    name  = "containerInsights"
    value = "enabled"
  }
}

# Application Load Balancer
resource "aws_lb" "main" {
  name               = "youtube-generator-alb"
  internal           = false
  load_balancer_type = "application"
  security_groups    = [aws_security_group.alb.id]
  subnets            = aws_subnet.public[*].id

  enable_deletion_protection = false
}

# ECS Service
resource "aws_ecs_service" "app" {
  name            = "youtube-generator-app"
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.app.arn
  desired_count   = 2
  launch_type     = "FARGATE"

  network_configuration {
    subnets          = aws_subnet.private[*].id
    security_groups  = [aws_security_group.ecs.id]
    assign_public_ip = false
  }

  load_balancer {
    target_group_arn = aws_lb_target_group.app.arn
    container_name   = "app"
    container_port   = 8000
  }
}
```

### 🔵 Google Cloud Deployment

#### Cloud Run Service
```yaml
# cloudrun/service.yaml
apiVersion: serving.knative.dev/v1
kind: Service
metadata:
  name: youtube-generator
  annotations:
    run.googleapis.com/ingress: all
spec:
  template:
    metadata:
      annotations:
        autoscaling.knative.dev/maxScale: "100"
        run.googleapis.com/cpu-throttling: "false"
        run.googleapis.com/memory: "4Gi"
        run.googleapis.com/cpu: "2000m"
    spec:
      containerConcurrency: 10
      containers:
      - image: gcr.io/PROJECT_ID/youtube-generator:latest
        ports:
        - containerPort: 8000
        env:
        - name: ENVIRONMENT
          value: "production"
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: database-secret
              key: url
        resources:
          limits:
            cpu: "2000m"
            memory: "4Gi"
        readinessProbe:
          httpGet:
            path: /api/health
            port: 8000
          initialDelaySeconds: 10
          periodSeconds: 5
```

---

## 🔧 Configuration Management

### 🔐 Secrets Management

#### HashiCorp Vault Integration
```python
# src/config/vault.py
import hvac
from typing import Dict, Optional

class VaultManager:
    def __init__(self, vault_url: str, token: str):
        self.client = hvac.Client(url=vault_url, token=token)

    def get_secret(self, path: str) -> Dict[str, str]:
        """Retrieve secret from Vault."""
        try:
            response = self.client.secrets.kv.v2.read_secret_version(path=path)
            return response['data']['data']
        except Exception as e:
            raise VaultError(f"Failed to retrieve secret {path}: {e}")

    def set_secret(self, path: str, data: Dict[str, str]) -> None:
        """Store secret in Vault."""
        try:
            self.client.secrets.kv.v2.create_or_update_secret_version(
                path=path,
                secret=data
            )
        except Exception as e:
            raise VaultError(f"Failed to store secret {path}: {e}")

# Usage
vault = VaultManager(
    vault_url=os.getenv("VAULT_URL"),
    token=os.getenv("VAULT_TOKEN")
)

secrets = vault.get_secret("youtube-generator/production")
database_url = secrets.get("database_url")
```

### 🔧 Environment Management

#### Configuration Classes
```python
# src/config/settings.py
from pydantic import BaseSettings, validator
from typing import List
import os

class DatabaseSettings(BaseSettings):
    url: str
    pool_size: int = 20
    max_overflow: int = 30
    echo: bool = False

    @validator('url')
    def validate_url(cls, v):
        if not v.startswith(('postgresql://', 'sqlite:///')):
            raise ValueError('Invalid database URL')
        return v

class RedisSettings(BaseSettings):
    url: str = "redis://localhost:6379"
    max_connections: int = 100

class APISettings(BaseSettings):
    host: str = "0.0.0.0"
    port: int = 8000
    workers: int = 4
    reload: bool = False

class Settings(BaseSettings):
    environment: str = "development"
    debug: bool = False

    database: DatabaseSettings = DatabaseSettings()
    redis: RedisSettings = RedisSettings()
    api: APISettings = APISettings()

    # Security
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15

    # External APIs
    elevenlabs_api_key: str
    openai_api_key: str
    google_api_key: str

    # File storage
    temp_dir: str = "./temp"
    output_dir: str = "./output"
    max_file_size: int = 100 * 1024 * 1024  # 100MB

    class Config:
        env_file = ".env"
        env_nested_delimiter = "__"
        case_sensitive = False

# Environment-specific settings
def get_settings() -> Settings:
    env_file = f".env.{os.getenv('ENVIRONMENT', 'development')}"
    return Settings(_env_file=env_file)
```

---

## 📊 Monitoring & Logging

### 📈 Prometheus Metrics

#### Application Metrics
```python
# src/monitoring/metrics.py
from prometheus_client import Counter, Histogram, Gauge, start_http_server
import time

# Metrics
REQUEST_COUNT = Counter(
    'http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status']
)

REQUEST_DURATION = Histogram(
    'http_request_duration_seconds',
    'HTTP request duration',
    ['method', 'endpoint']
)

ACTIVE_CONNECTIONS = Gauge(
    'active_connections',
    'Active database connections'
)

VIDEO_PROCESSING_TIME = Histogram(
    'video_processing_seconds',
    'Time spent processing videos'
)

VOICE_GENERATION_TIME = Histogram(
    'voice_generation_seconds',
    'Time spent generating voice'
)

class MetricsMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            start_time = time.time()

            # Process request
            await self.app(scope, receive, send)

            # Record metrics
            duration = time.time() - start_time
            REQUEST_DURATION.labels(
                method=scope["method"],
                endpoint=scope["path"]
            ).observe(duration)

            REQUEST_COUNT.labels(
                method=scope["method"],
                endpoint=scope["path"],
                status="200"  # Get actual status from response
            ).inc()
        else:
            await self.app(scope, receive, send)
```

### 📝 Structured Logging

#### JSON Logging Configuration
```python
# src/logging/config.py
import logging
import json
from datetime import datetime
from typing import Dict, Any

class JSONFormatter(logging.Formatter):
    def format(self, record):
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno
        }

        # Add extra fields if available
        if hasattr(record, 'user_id'):
            log_entry['user_id'] = record.user_id
        if hasattr(record, 'request_id'):
            log_entry['request_id'] = record.request_id
        if hasattr(record, 'ip_address'):
            log_entry['ip_address'] = record.ip_address

        # Add exception info if available
        if record.exc_info:
            log_entry['exception'] = self.formatException(record.exc_info)

        return json.dumps(log_entry)

def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('logs/application.json')
        ]
    )

    # Set JSON formatter for all handlers
    for handler in logging.root.handlers:
        handler.setFormatter(JSONFormatter())

    # Configure specific loggers
    logging.getLogger('uvicorn').setLevel(logging.INFO)
    logging.getLogger('sqlalchemy.engine').setLevel(logging.WARNING)
```

---

## 🔒 Security Hardening

### 🛡️ Security Headers

#### Security Middleware
```python
# src/middleware/security.py
from fastapi import Request, Response
from fastapi.middleware.base import BaseHTTPMiddleware

class SecurityMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)

        # Add security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

        if request.url.scheme == "https":
            response.headers["Strict-Transport-Security"] = \
                "max-age=31536000; includeSubDomains"

        # Content Security Policy
        csp = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' 'unsafe-eval'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: https:; "
            "font-src 'self'; "
            "connect-src 'self' https://api.elevenlabs.io https://api.openai.com"
        )
        response.headers["Content-Security-Policy"] = csp

        return response
```

---

## 🔄 CI/CD Pipeline

### 🚀 GitHub Actions Workflow

#### Complete CI/CD Pipeline
```yaml
# .github/workflows/deploy.yml
name: Build and Deploy

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

env:
  REGISTRY: ghcr.io
  IMAGE_NAME: ${{ github.repository }}

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v4

    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.11'

    - name: Install dependencies
      run: |
        pip install -r requirements.txt
        pip install -r requirements-dev.txt

    - name: Run tests
      run: |
        python -m pytest --cov=src --cov-report=xml

    - name: Run security scan
      run: |
        bandit -r src/ -f json -o bandit-report.json
        safety check --json --output safety-report.json

    - name: Upload coverage
      uses: codecov/codecov-action@v3
      with:
        file: ./coverage.xml

  build:
    needs: test
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'

    steps:
    - uses: actions/checkout@v4

    - name: Log in to Container Registry
      uses: docker/login-action@v3
      with:
        registry: ${{ env.REGISTRY }}
        username: ${{ github.actor }}
        password: ${{ secrets.GITHUB_TOKEN }}

    - name: Extract metadata
      id: meta
      uses: docker/metadata-action@v5
      with:
        images: ${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}
        tags: |
          type=ref,event=branch
          type=ref,event=pr
          type=sha

    - name: Build and push Docker image
      uses: docker/build-push-action@v5
      with:
        context: .
        push: true
        tags: ${{ steps.meta.outputs.tags }}
        labels: ${{ steps.meta.outputs.labels }}
        cache-from: type=gha
        cache-to: type=gha,mode=max

  deploy-staging:
    needs: build
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'
    environment: staging

    steps:
    - uses: actions/checkout@v4

    - name: Deploy to staging
      run: |
        # Deploy to staging environment
        ./scripts/deploy-staging.sh

    - name: Run smoke tests
      run: |
        ./scripts/smoke-tests.sh

  deploy-production:
    needs: deploy-staging
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'
    environment: production

    steps:
    - uses: actions/checkout@v4

    - name: Deploy to production
      run: |
        # Deploy to production environment
        ./scripts/deploy-production.sh

    - name: Run production tests
      run: |
        ./scripts/production-tests.sh
```

---

## 🧹 Maintenance

### 🔄 Backup Strategy

#### Automated Backups
```bash
#!/bin/bash
# scripts/backup.sh

set -e

# Configuration
BACKUP_DIR="/backups"
DATE=$(date +%Y%m%d_%H%M%S)
DB_NAME="youtube_generator"

# Create backup directory
mkdir -p $BACKUP_DIR

# Database backup
echo "Creating database backup..."
pg_dump $DB_NAME | gzip > "$BACKUP_DIR/db_backup_$DATE.sql.gz"

# File backup
echo "Creating file backup..."
tar -czf "$BACKUP_DIR/files_backup_$DATE.tar.gz" \
    /app/data \
    /app/output \
    /app/logs

# Upload to cloud storage
echo "Uploading to cloud storage..."
aws s3 cp "$BACKUP_DIR/db_backup_$DATE.sql.gz" \
    s3://your-backup-bucket/database/
aws s3 cp "$BACKUP_DIR/files_backup_$DATE.tar.gz" \
    s3://your-backup-bucket/files/

# Cleanup old backups (keep last 30 days)
find $BACKUP_DIR -name "*.gz" -mtime +30 -delete

echo "Backup completed successfully!"
```

### 🔄 Update Strategy

#### Rolling Updates
```bash
#!/bin/bash
# scripts/rolling-update.sh

set -e

NEW_VERSION=$1
if [ -z "$NEW_VERSION" ]; then
    echo "Usage: $0 <version>"
    exit 1
fi

echo "Starting rolling update to version $NEW_VERSION"

# Pull new image
docker pull youtube-generator:$NEW_VERSION

# Update services one by one
services=("app_1" "app_2" "app_3")

for service in "${services[@]}"; do
    echo "Updating $service..."

    # Stop old container
    docker stop $service

    # Remove old container
    docker rm $service

    # Start new container
    docker run -d \
        --name $service \
        --network youtube_generator_network \
        -e DATABASE_URL=$DATABASE_URL \
        -e REDIS_URL=$REDIS_URL \
        youtube-generator:$NEW_VERSION

    # Health check
    echo "Waiting for $service to be healthy..."
    sleep 30

    if ! docker exec $service curl -f http://localhost:8000/api/health; then
        echo "Health check failed for $service, rolling back..."
        docker stop $service
        docker rm $service
        # Restart previous version
        docker run -d \
            --name $service \
            --network youtube_generator_network \
            -e DATABASE_URL=$DATABASE_URL \
            -e REDIS_URL=$REDIS_URL \
            youtube-generator:previous
        exit 1
    fi

    echo "$service updated successfully"
done

echo "Rolling update completed successfully!"
```

---

## 📋 Deployment Checklist

### ✅ Pre-deployment Checklist

#### Security
- [ ] SSL certificates are valid and renewed
- [ ] Security headers are configured
- [ ] API keys and secrets are properly managed
- [ ] Firewall rules are in place
- [ ] Access controls are configured
- [ ] Backup systems are tested

#### Performance
- [ ] Load balancer is configured
- [ ] CDN is set up and caching rules defined
- [ ] Database indexes are optimized
- [ ] Redis caching is configured
- [ ] Monitoring alerts are set up
- [ ] Performance benchmarks are run

#### Functionality
- [ ] All API endpoints are tested
- [ ] Database migrations are applied
- [ ] File storage is accessible
- [ ] n8n workflows are imported
- [ ] External integrations are tested
- [ ] Health checks are passing

#### Documentation
- [ ] Deployment documentation is updated
- [ ] Runbooks are created
- [ ] Emergency contacts are documented
- [ ] Rollback procedures are tested
- [ ] Monitoring dashboards are configured

### 🔄 Post-deployment Checklist

#### Verification
- [ ] Application is accessible
- [ ] All features are working
- [ ] Performance is within expected ranges
- [ ] Error rates are low
- [ ] User authentication works
- [ ] External integrations function

#### Monitoring
- [ ] Metrics are being collected
- [ ] Logs are being generated
- [ ] Alerts are configured
- [ ] Dashboards are updated
- [ ] Health checks are passing
- [ ] Backup jobs are running

---

*Deployment Guide Version: 4.0.0 | Last Updated: November 2024*