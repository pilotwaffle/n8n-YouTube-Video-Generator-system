# 🔒 Security Guide

<div align="center">

![Security Guide](https://img.shields.io/badge/Security-Guide-red?style=for-the-badge&logo=shield-alt)
![Level](https://img.shields.io/badge/Level-Critical-important?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Actively_Maintained-success?style=for-the-badge)

**Comprehensive security guidelines for the n8n YouTube Video Generator System**

</div>

---

## 📋 Table of Contents

- [🔐 Security Overview](#-security-overview)
- [🛡️ Threat Model](#️-threat-model)
- [🔑 Authentication & Authorization](#-authentication--authorization)
- [🔒 Data Protection](#-data-protection)
- [🌐 Network Security](#-network-security)
- [🏭 Production Security](#-production-security)
- [🔍 Security Monitoring](#-security-monitoring)
- [⚠️ Vulnerability Management](#️-vulnerability-management)
- [🚨 Incident Response](#-incident-response)
- [📋 Security Checklist](#-security-checklist)
- [🤝 Reporting Security Issues](#-reporting-security-issues)

---

## 🔐 Security Overview

The n8n YouTube Video Generator System processes sensitive data including user content, API keys, and personal information. This security guide outlines best practices and implemented controls to protect the system and user data.

### 🎯 Security Principles

1. **Defense in Depth** - Multiple layers of security controls
2. **Least Privilege** - Minimum required access permissions
3. **Zero Trust** - Verify everything, trust nothing
4. **Data Minimization** - Collect only necessary data
5. **Security by Design** - Security built into development process

### 🔒 Key Security Features

- **JWT Authentication** with refresh tokens
- **API Rate Limiting** and DDoS protection
- **Data Encryption** at rest and in transit
- **Secure API Key Management** with vault integration
- **Input Validation** and sanitization
- **Audit Logging** for all user actions
- **Regular Security Scanning** and penetration testing

---

## 🛡️ Threat Model

### 🎯 Identified Threats

#### 1. Authentication Threats
- **Credential Stuffing** - Automated login attempts
- **Session Hijacking** - Stolen session tokens
- **API Key Exposure** - Leaked authentication credentials
- **Brute Force Attacks** - Repeated login attempts

#### 2. Data Threats
- **Data Breach** - Unauthorized data access
- **Data Exfiltration** - Stealing sensitive information
- **Injection Attacks** - SQL/NoSQL injection
- **Cross-Site Scripting (XSS)** - Malicious script injection

#### 3. Infrastructure Threats
- **Denial of Service** - Service availability disruption
- **Man-in-the-Middle** - Network traffic interception
- **Container Escape** - Breaking out of Docker containers
- **Supply Chain Attacks** - Compromised dependencies

#### 4. Business Logic Threats
- **Privilege Escalation** - Gaining unauthorized access
- **Resource Abuse** - Excessive resource consumption
- **Content Tampering** - Unauthorized content modification
- **Service Abuse** - Misusing system features

### 🛡️ Mitigation Strategies

| Threat | Mitigation | Implementation |
|--------|------------|----------------|
| **Credential Stuffing** | Rate limiting, account lockout | API rate limits, failed login tracking |
| **Data Breach** | Encryption, access controls | AES-256 encryption, RBAC |
| **Injection Attacks** | Input validation, parameterized queries | Pydantic models, SQLAlchemy ORM |
| **DDoS** | Rate limiting, CDN protection | Nginx rate limits, Cloudflare |
| **XSS** | Output encoding, CSP headers | Jinja2 auto-escaping, security headers |

---

## 🔑 Authentication & Authorization

### 🔐 JWT Authentication

#### Token Structure
```python
# Access Token (15 minutes)
{
  "sub": "user_123",
  "iat": 1640995200,
  "exp": 1640996100,
  "scope": ["read", "write"],
  "role": "user"
}

# Refresh Token (7 days)
{
  "sub": "user_123",
  "iat": 1640995200,
  "exp": 1641600000,
  "type": "refresh",
  "jti": "token_unique_id"
}
```

#### Implementation
```python
from jose import JWTError, jwt
from datetime import datetime, timedelta
from fastapi import HTTPException, Depends

SECRET_KEY = os.getenv("JWT_SECRET_KEY")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 15
REFRESH_TOKEN_EXPIRE_DAYS = 7

class AuthService:
    def create_access_token(
        self,
        data: dict,
        expires_delta: timedelta = None
    ):
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(
                minutes=ACCESS_TOKEN_EXPIRE_MINUTES
            )

        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(
            to_encode,
            SECRET_KEY,
            algorithm=ALGORITHM
        )
        return encoded_jwt

    async def verify_token(self, token: str):
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            user_id: str = payload.get("sub")
            if user_id is None:
                raise HTTPException(401, "Invalid token")
            return payload
        except JWTError:
            raise HTTPException(401, "Invalid token")
```

### 🛡️ Role-Based Access Control (RBAC)

#### Role Definitions
```python
from enum import Enum

class UserRole(str, Enum):
    ADMIN = "admin"
    MODERATOR = "moderator"
    USER = "user"
    VIEWER = "viewer"

class Permission(str, Enum):
    READ_VIDEOS = "read:videos"
    WRITE_VIDEOS = "write:videos"
    DELETE_VIDEOS = "delete:videos"
    MANAGE_USERS = "manage:users"
    VIEW_ANALYTICS = "view:analytics"
    MANAGE_SYSTEM = "manage:system"

# Role-Permission Mapping
ROLE_PERMISSIONS = {
    UserRole.ADMIN: [
        Permission.READ_VIDEOS,
        Permission.WRITE_VIDEOS,
        Permission.DELETE_VIDEOS,
        Permission.MANAGE_USERS,
        Permission.VIEW_ANALYTICS,
        Permission.MANAGE_SYSTEM
    ],
    UserRole.MODERATOR: [
        Permission.READ_VIDEOS,
        Permission.WRITE_VIDEOS,
        Permission.DELETE_VIDEOS,
        Permission.VIEW_ANALYTICS
    ],
    UserRole.USER: [
        Permission.READ_VIDEOS,
        Permission.WRITE_VIDEOS,
        Permission.VIEW_ANALYTICS
    ],
    UserRole.VIEWER: [
        Permission.READ_VIDEOS
    ]
}
```

#### Authorization Middleware
```python
from fastapi import HTTPException, Request, status
from functools import wraps

def require_permission(permission: Permission):
    def decorator(func):
        @wraps(func)
        async def wrapper(
            request: Request,
            current_user: User = Depends(get_current_user),
            **kwargs
        ):
            user_permissions = ROLE_PERMISSIONS.get(
                current_user.role, []
            )

            if permission not in user_permissions:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Insufficient permissions"
                )

            return await func(request, current_user=current_user, **kwargs)
        return wrapper
    return decorator

# Usage
@require_permission(Permission.DELETE_VIDEOS)
async def delete_video(video_id: str):
    # Delete video logic
    pass
```

### 🚦 API Rate Limiting

#### Rate Limiting Configuration
```python
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

limiter = Limiter(key_func=get_remote_address)

# Rate limits by endpoint
@app.post("/api/voice/generate")
@limiter.limit("10/minute")  # 10 requests per minute
async def generate_voice(request: Request):
    pass

@app.post("/api/video/process")
@limiter.limit("5/minute")  # 5 requests per minute
async def process_video(request: Request):
    pass

@app.get("/api/analytics")
@limiter.limit("100/minute")  # 100 requests per minute
async def get_analytics(request: Request):
    pass
```

---

## 🔒 Data Protection

### 🔐 Encryption at Rest

#### Database Encryption
```python
from cryptography.fernet import Fernet
import os

class EncryptionService:
    def __init__(self):
        self.key = os.getenv("ENCRYPTION_KEY").encode()
        self.cipher_suite = Fernet(self.key)

    def encrypt_sensitive_data(self, data: str) -> str:
        """Encrypt sensitive data before storage."""
        encrypted_data = self.cipher_suite.encrypt(data.encode())
        return encrypted_data.decode()

    def decrypt_sensitive_data(self, encrypted_data: str) -> str:
        """Decrypt sensitive data from storage."""
        decrypted_data = self.cipher_suite.decrypt(encrypted_data.encode())
        return decrypted_data.decode()

# Usage in models
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    email = Column(String, unique=True, nullable=False)
    api_key = Column(String, nullable=False)  # Encrypted

    def set_api_key(self, api_key: str):
        encryption_service = EncryptionService()
        self.api_key = encryption_service.encrypt_sensitive_data(api_key)

    def get_api_key(self) -> str:
        encryption_service = EncryptionService()
        return encryption_service.decrypt_sensitive_data(self.api_key)
```

#### File Encryption
```python
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
import os

class FileEncryption:
    def __init__(self):
        self.key = os.getenv("FILE_ENCRYPTION_KEY").encode()

    def encrypt_file(self, input_path: str, output_path: str):
        """Encrypt file using AES-256-GCM."""
        iv = os.urandom(12)  # 96-bit IV for GCM
        cipher = Cipher(
            algorithms.AES(self.key),
            modes.GCM(iv),
            backend=default_backend()
        )
        encryptor = cipher.encryptor()

        with open(input_path, 'rb') as infile, \
             open(output_path, 'wb') as outfile:

            # Write IV to file
            outfile.write(iv)

            # Encrypt file content
            while chunk := infile.read(8192):
                outfile.write(encryptor.update(chunk))

            outfile.write(encryptor.finalize())
            outfile.write(encryptor.tag)

    def decrypt_file(self, input_path: str, output_path: str):
        """Decrypt file using AES-256-GCM."""
        with open(input_path, 'rb') as infile, \
             open(output_path, 'wb') as outfile:

            # Read IV from file
            iv = infile.read(12)

            cipher = Cipher(
                algorithms.AES(self.key),
                modes.GCM(iv),
                backend=default_backend()
            )
            decryptor = cipher.decryptor()

            # Read and decrypt file content
            while chunk := infile.read(8192):
                outfile.write(decryptor.update(chunk))

            # Verify and finalize
            decryptor.finalize()
```

### 🔒 Data in Transit

#### SSL/TLS Configuration
```python
from fastapi import FastAPI
from fastapi.middleware.httpsredirect import HTTPSRedirectMiddleware

app = FastAPI()

# Force HTTPS in production
if os.getenv("ENVIRONMENT") == "production":
    app.add_middleware(HTTPSRedirectMiddleware)

# Security headers
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    response.headers["Content-Security-Policy"] = "default-src 'self'"
    return response
```

### 🔍 Input Validation and Sanitization

#### Pydantic Models for Validation
```python
from pydantic import BaseModel, validator, EmailStr
import bleach
import re

class VoiceGenerationRequest(BaseModel):
    text: str
    profile_id: str
    emotion: str = "neutral"
    language: str = "en"

    @validator('text')
    def validate_text(cls, v):
        if not v or len(v.strip()) == 0:
            raise ValueError('Text cannot be empty')
        if len(v) > 5000:
            raise ValueError('Text too long (max 5000 characters)')
        # Sanitize text to prevent injection
        return bleach.clean(v.strip())

    @validator('profile_id')
    def validate_profile_id(cls, v):
        if not re.match(r'^[a-zA-Z0-9_-]+$', v):
            raise ValueError('Invalid profile ID format')
        return v

    @validator('emotion')
    def validate_emotion(cls, v):
        allowed_emotions = ['neutral', 'happy', 'sad', 'angry', 'excited', 'calm']
        if v not in allowed_emotions:
            raise ValueError(f'Emotion must be one of: {allowed_emotions}')
        return v

    @validator('language')
    def validate_language(cls, v):
        allowed_languages = ['en', 'es', 'fr', 'de', 'it', 'pt', 'ru', 'ja', 'ko', 'zh']
        if v not in allowed_languages:
            raise ValueError(f'Language not supported: {v}')
        return v
```

---

## 🌐 Network Security

### 🔥 Firewall Configuration

#### Nginx Configuration
```nginx
# /etc/nginx/sites-available/youtube-generator
server {
    listen 443 ssl http2;
    server_name your-domain.com;

    # SSL Configuration
    ssl_certificate /path/to/your/cert.pem;
    ssl_certificate_key /path/to/your/key.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers ECDHE-RSA-AES256-GCM-SHA512:DHE-RSA-AES256-GCM-SHA512;

    # Security Headers
    add_header X-Frame-Options DENY;
    add_header X-Content-Type-Options nosniff;
    add_header X-XSS-Protection "1; mode=block";
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains";

    # Rate Limiting
    limit_req_zone $binary_remote_addr zone=api:10m rate=10r/s;
    limit_req zone=api burst=20 nodelay;

    # Allowed Methods
    if ($request_method !~ ^(GET|POST|PUT|DELETE|OPTIONS)$) {
        return 405;
    }

    # API Proxy
    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # n8n Proxy
    location /n8n/ {
        proxy_pass http://127.0.0.1:5678;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

### 🚢 Docker Security

#### Dockerfile Security Practices
```dockerfile
# Use minimal, official base images
FROM python:3.11-slim

# Create non-root user
RUN groupadd -r appuser && useradd -r -g appuser appuser

# Set working directory
WORKDIR /app

# Copy requirements first for better caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY --chown=appuser:appuser . .

# Switch to non-root user
USER appuser

# Expose only necessary ports
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8000/api/health || exit 1

# Run application with security flags
CMD ["python", "-u", "main.py"]
```

#### Docker Compose Security
```yaml
version: '3.8'

services:
  app:
    build: .
    user: "1001:1001"  # Non-root user
    read_only: true  # Immutable filesystem
    tmpfs:
      - /tmp
      - /var/tmp
    cap_drop:
      - ALL
    cap_add:
      - NET_BIND_SERVICE
    security_opt:
      - no-new-privileges:true
    environment:
      - ENVIRONMENT=production
    restart: unless-stopped

  nginx:
    image: nginx:alpine
    user: "101:101"
    read_only: true
    tmpfs:
      - /var/cache/nginx
      - /var/run
    cap_drop:
      - ALL
    cap_add:
      - NET_BIND_SERVICE
      - CHOWN
      - SETGID
      - SETUID
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
      - ./ssl:/etc/nginx/ssl:ro
    ports:
      - "80:80"
      - "443:443"
    restart: unless-stopped
```

---

## 🏭 Production Security

### 🔐 Environment Variables Management

#### Secure Environment Configuration
```python
import os
from typing import Optional
from pydantic import BaseSettings, validator

class SecuritySettings(BaseSettings):
    # JWT Settings
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Encryption Keys
    ENCRYPTION_KEY: str
    FILE_ENCRYPTION_KEY: str

    # Database Security
    DATABASE_URL: str
    DB_SSL_MODE: str = "require"

    # API Keys (External Services)
    ELEVENLABS_API_KEY: str
    OPENAI_API_KEY: str
    GOOGLE_API_KEY: str

    # Security Headers
    CORS_ORIGINS: str = "https://your-domain.com"

    @validator('JWT_SECRET_KEY', 'ENCRYPTION_KEY', 'FILE_ENCRYPTION_KEY')
    def validate_keys(cls, v):
        if len(v) < 32:
            raise ValueError('Key must be at least 32 characters')
        return v

    @validator('CORS_ORIGINS')
    def validate_cors_origins(cls, v):
        origins = [origin.strip() for origin in v.split(',')]
        for origin in origins:
            if not origin.startswith(('https://', 'http://localhost')):
                raise ValueError(f'Invalid CORS origin: {origin}')
        return v

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True

security_settings = SecuritySettings()
```

### 🔍 Audit Logging

#### Comprehensive Logging System
```python
import logging
import json
from datetime import datetime
from typing import Dict, Any
from fastapi import Request

class SecurityLogger:
    def __init__(self):
        self.logger = logging.getLogger("security")
        handler = logging.FileHandler("logs/security.log")
        formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        self.logger.addHandler(handler)
        self.logger.setLevel(logging.INFO)

    def log_authentication_event(
        self,
        user_id: str,
        event_type: str,
        ip_address: str,
        user_agent: str,
        success: bool = True
    ):
        """Log authentication attempts."""
        event = {
            "timestamp": datetime.utcnow().isoformat(),
            "event_type": "authentication",
            "action": event_type,
            "user_id": user_id,
            "ip_address": ip_address,
            "user_agent": user_agent,
            "success": success
        }
        self.logger.info(json.dumps(event))

    def log_authorization_event(
        self,
        user_id: str,
        resource: str,
        action: str,
        ip_address: str,
        success: bool = True
    ):
        """Log authorization attempts."""
        event = {
            "timestamp": datetime.utcnow().isoformat(),
            "event_type": "authorization",
            "user_id": user_id,
            "resource": resource,
            "action": action,
            "ip_address": ip_address,
            "success": success
        }
        self.logger.info(json.dumps(event))

    def log_data_access_event(
        self,
        user_id: str,
        data_type: str,
        action: str,
        record_count: int = 1
    ):
        """Log data access events."""
        event = {
            "timestamp": datetime.utcnow().isoformat(),
            "event_type": "data_access",
            "user_id": user_id,
            "data_type": data_type,
            "action": action,
            "record_count": record_count
        }
        self.logger.info(json.dumps(event))

# Security middleware for logging
async def security_logging_middleware(request: Request, call_next):
    user_id = getattr(request.state, 'user_id', 'anonymous')
    ip_address = request.client.host
    user_agent = request.headers.get('user-agent', '')

    # Log request
    security_logger.log_data_access_event(
        user_id=user_id,
        data_type=f"{request.method} {request.url.path}",
        action="request",
        record_count=1
    )

    response = await call_next(request)

    # Log response
    security_logger.log_data_access_event(
        user_id=user_id,
        data_type=f"{request.method} {request.url.path}",
        action="response",
        record_count=1
    )

    return response
```

---

## 🔍 Security Monitoring

### 📊 Real-time Monitoring

#### Prometheus Metrics for Security
```python
from prometheus_client import Counter, Histogram, Gauge, CollectorRegistry
import time

# Create custom registry for security metrics
security_registry = CollectorRegistry()

# Security metrics
auth_attempts_total = Counter(
    'security_auth_attempts_total',
    'Total authentication attempts',
    ['status', 'ip_address'],
    registry=security_registry
)

auth_duration = Histogram(
    'security_auth_duration_seconds',
    'Time spent on authentication',
    registry=security_registry
)

failed_logins_total = Counter(
    'security_failed_logins_total',
    'Total failed login attempts',
    ['user_id', 'reason'],
    registry=security_registry
)

api_calls_total = Counter(
    'security_api_calls_total',
    'Total API calls made',
    ['endpoint', 'method', 'status'],
    registry=security_registry
)

suspicious_activities = Counter(
    'security_suspicious_activities_total',
    'Total suspicious activities detected',
    ['activity_type', 'severity'],
    registry=security_registry
)

class SecurityMonitor:
    def __init__(self):
        self.rate_limit_tracker = {}
        self.suspicious_ips = set()

    def track_auth_attempt(self, status: str, ip_address: str, duration: float):
        """Track authentication attempts."""
        auth_attempts_total.labels(status=status, ip_address=ip_address).inc()
        auth_duration.observe(duration)

    def track_failed_login(self, user_id: str, reason: str):
        """Track failed login attempts."""
        failed_logins_total.labels(user_id=user_id, reason=reason).inc()

    def track_api_call(self, endpoint: str, method: str, status: int):
        """Track API calls."""
        api_calls_total.labels(
            endpoint=endpoint,
            method=method,
            status=str(status)
        ).inc()

    def detect_suspicious_activity(self, activity_type: str, severity: str, details: Dict):
        """Detect and log suspicious activities."""
        suspicious_activities.labels(
            activity_type=activity_type,
            severity=severity
        ).inc()

        # Send alert if high severity
        if severity in ['high', 'critical']:
            self.send_security_alert(activity_type, severity, details)

    def send_security_alert(self, activity_type: str, severity: str, details: Dict):
        """Send security alert to monitoring system."""
        alert = {
            "timestamp": time.time(),
            "activity_type": activity_type,
            "severity": severity,
            "details": details
        }
        # Integration with alerting system (Slack, email, etc.)
        # send_alert(alert)
```

### 🚨 Alerting System

#### Security Alert Configuration
```python
from dataclasses import dataclass
from enum import Enum
import smtplib
from email.mime.text import MimeText

class AlertSeverity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

@dataclass
class SecurityAlert:
    title: str
    description: str
    severity: AlertSeverity
    source_ip: str
    user_id: Optional[str] = None
    timestamp: float = None
    details: Dict = None

class AlertingService:
    def __init__(self):
        self.email_config = {
            'smtp_server': os.getenv('SMTP_SERVER'),
            'smtp_port': int(os.getenv('SMTP_PORT', '587')),
            'username': os.getenv('SMTP_USERNAME'),
            'password': os.getenv('SMTP_PASSWORD'),
            'recipients': os.getenv('ALERT_RECIPIENTS', '').split(',')
        }

    def send_email_alert(self, alert: SecurityAlert):
        """Send security alert via email."""
        if not self.email_config['recipients']:
            return

        subject = f"[SECURITY ALERT] {alert.severity.upper()}: {alert.title}"

        body = f"""
        Security Alert Generated

        Title: {alert.title}
        Severity: {alert.severity}
        Description: {alert.description}
        Source IP: {alert.source_ip}
        User ID: {alert.user_id or 'N/A'}
        Timestamp: {alert.timestamp}

        Additional Details:
        {json.dumps(alert.details, indent=2) if alert.details else 'None'}

        Please investigate immediately.
        """

        msg = MimeText(body)
        msg['Subject'] = subject
        msg['From'] = self.email_config['username']
        msg['To'] = ', '.join(self.email_config['recipients'])

        try:
            server = smtplib.SMTP(
                self.email_config['smtp_server'],
                self.email_config['smtp_port']
            )
            server.starttls()
            server.login(
                self.email_config['username'],
                self.email_config['password']
            )
            server.send_message(msg)
            server.quit()
        except Exception as e:
            logging.error(f"Failed to send security alert: {e}")
```

---

## ⚠️ Vulnerability Management

### 🔍 Security Scanning

#### Automated Security Tests
```python
import subprocess
import json
from typing import List, Dict

class SecurityScanner:
    def __init__(self):
        self.scan_results = []

    def run_dependency_scan(self) -> Dict:
        """Run dependency vulnerability scan using Safety."""
        try:
            result = subprocess.run(
                ['safety', 'check', '--json'],
                capture_output=True,
                text=True
            )

            vulnerabilities = json.loads(result.stdout)
            return {
                'scan_type': 'dependency',
                'vulnerabilities': vulnerabilities,
                'status': 'completed' if result.returncode == 0 else 'failed'
            }
        except Exception as e:
            return {
                'scan_type': 'dependency',
                'error': str(e),
                'status': 'error'
            }

    def run_code_analysis(self) -> Dict:
        """Run static code analysis using Bandit."""
        try:
            result = subprocess.run(
                ['bandit', '-r', 'src/', '-f', 'json'],
                capture_output=True,
                text=True
            )

            analysis = json.loads(result.stdout)
            return {
                'scan_type': 'code_analysis',
                'issues': analysis.get('results', []),
                'status': 'completed'
            }
        except Exception as e:
            return {
                'scan_type': 'code_analysis',
                'error': str(e),
                'status': 'error'
            }

    def run_container_scan(self, image_name: str) -> Dict:
        """Run container vulnerability scan using Trivy."""
        try:
            result = subprocess.run(
                ['trivy', 'image', '--format', 'json', image_name],
                capture_output=True,
                text=True
            )

            scan_results = json.loads(result.stdout)
            return {
                'scan_type': 'container',
                'vulnerabilities': scan_results.get('Results', []),
                'status': 'completed'
            }
        except Exception as e:
            return {
                'scan_type': 'container',
                'error': str(e),
                'status': 'error'
            }

# Automated security scanning in CI/CD
def run_security_scans():
    """Run all security scans and fail if critical issues found."""
    scanner = SecurityScanner()

    scans = [
        scanner.run_dependency_scan(),
        scanner.run_code_analysis(),
        scanner.run_container_scan('youtube-generator:latest')
    ]

    critical_issues = 0
    for scan in scans:
        if scan['status'] == 'error':
            print(f"Security scan failed: {scan['error']}")
            exit(1)

        # Check for critical vulnerabilities
        if 'vulnerabilities' in scan:
            for vuln in scan['vulnerabilities']:
                if vuln.get('severity') == 'CRITICAL':
                    critical_issues += 1

    if critical_issues > 0:
        print(f"Found {critical_issues} critical vulnerabilities!")
        exit(1)

    print("All security scans passed!")
```

### 🔄 Patch Management

#### Automated Dependency Updates
```yaml
# .github/workflows/security.yml
name: Security Scanning and Updates

on:
  schedule:
    - cron: '0 2 * * 1'  # Weekly on Monday at 2 AM
  workflow_dispatch:

jobs:
  security-scan:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v4

    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.11'

    - name: Install dependencies
      run: |
        pip install safety bandit pip-audit

    - name: Run dependency scan
      run: |
        safety check --json --output safety-report.json
        pip-audit --format=json --output=audit-report.json

    - name: Run code security scan
      run: |
        bandit -r src/ -f json -o bandit-report.json

    - name: Upload security reports
      uses: actions/upload-artifact@v3
      with:
        name: security-reports
        path: |
          safety-report.json
          audit-report.json
          bandit-report.json

  dependency-update:
    needs: security-scan
    runs-on: ubuntu-latest
    if: github.event_name == 'schedule'
    steps:
    - uses: actions/checkout@v4
      with:
        token: ${{ secrets.GITHUB_TOKEN }}

    - name: Update dependencies
      run: |
        pip install pip-tools
        pip-compile --upgrade requirements.in
        pip-compile --upgrade requirements-phase4.in

    - name: Create Pull Request
      uses: peter-evans/create-pull-request@v5
      with:
        title: 'Auto-update dependencies'
        body: 'Automated dependency updates from security scan'
        branch: 'auto-dependency-update'
        delete-branch: true
```

---

## 🚨 Incident Response

### 📋 Incident Response Plan

#### Incident Classification
```python
from enum import Enum
from dataclasses import dataclass
from datetime import datetime

class IncidentSeverity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class IncidentStatus(str, Enum):
    NEW = "new"
    INVESTIGATING = "investigating"
    CONTAINED = "contained"
    RESOLVED = "resolved"
    CLOSED = "closed"

@dataclass
class SecurityIncident:
    incident_id: str
    title: str
    description: str
    severity: IncidentSeverity
    status: IncidentStatus
    created_at: datetime
    updated_at: datetime
    assigned_to: str = None
    affected_systems: List[str] = None
    mitigation_steps: List[str] = None
    root_cause: str = None
    lessons_learned: str = None

class IncidentResponse:
    def __init__(self):
        self.incidents = {}
        self.response_playbooks = {
            'data_breach': self.data_breach_response,
            'ddos_attack': self.ddos_response,
            'unauthorized_access': self.unauthorized_access_response,
            'malware_detection': self.malware_response
        }

    def create_incident(
        self,
        title: str,
        description: str,
        severity: IncidentSeverity,
        incident_type: str
    ) -> SecurityIncident:
        """Create a new security incident."""
        incident_id = f"INC-{datetime.now().strftime('%Y%m%d-%H%M%S')}"

        incident = SecurityIncident(
            incident_id=incident_id,
            title=title,
            description=description,
            severity=severity,
            status=IncidentStatus.NEW,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )

        self.incidents[incident_id] = incident
        return incident

    def data_breach_response(self, incident: SecurityIncident):
        """Response playbook for data breach incidents."""
        # 1. Immediate containment
        self.contain_breach(incident)

        # 2. Investigation
        self.investigate_breach(incident)

        # 3. Notification
        self.notify_stakeholders(incident)

        # 4. Remediation
        self.remediate_breach(incident)

    def contain_breach(self, incident: SecurityIncident):
        """Immediate containment actions."""
        # Block suspicious IPs
        # Disable compromised accounts
        # Isolate affected systems
        # Preserve evidence
        pass

    def investigate_breach(self, incident: SecurityIncident):
        """Investigate the breach scope."""
        # Analyze logs
        # Identify affected data
        # Determine attack vector
        # Document timeline
        pass

    def notify_stakeholders(self, incident: SecurityIncident):
        """Notify appropriate stakeholders."""
        # Security team
        # Management
        # Legal team
        # Affected users (if required)
        pass

    def remediate_breach(self, incident: SecurityIncident):
        """Remediate the vulnerability."""
        # Patch vulnerabilities
        # Reset credentials
        # Implement additional controls
        # Monitor for reoccurrence
        pass
```

---

## 📋 Security Checklist

### ✅ Pre-deployment Security Checklist

#### Authentication & Authorization
- [ ] JWT tokens have appropriate expiration times
- [ ] Refresh tokens are properly secured and rotated
- [ ] Role-based access control is implemented
- [ ] API rate limiting is configured
- [ ] Failed login attempts are tracked and blocked
- [ ] Multi-factor authentication is implemented for admin accounts

#### Data Protection
- [ ] Sensitive data is encrypted at rest
- [ ] Data in transit is encrypted with TLS 1.3
- [ ] Database connections use SSL
- [ ] API keys and secrets are stored securely
- [ ] File uploads are validated and scanned
- [ ] Backup data is encrypted and securely stored

#### Network Security
- [ ] Firewall rules are configured
- [ ] DDoS protection is enabled
- [ ] VPN access is required for admin functions
- [ ] Network segmentation is implemented
- [ ] Intrusion detection system is configured
- [ ] SSL certificates are valid and renewed

#### Application Security
- [ ] Input validation is implemented
- [ ] SQL injection protection is in place
- [ ] XSS protection is enabled
- [ ] CSRF protection is implemented
- [ ] Security headers are configured
- [ ] Error handling doesn't leak sensitive information

#### Monitoring & Logging
- [ ] Security events are logged
- [ ] Log files are protected and rotated
- [ ] Real-time monitoring is configured
- [ ] Alert thresholds are set appropriately
- [ ] Audit trails are maintained
- [ ] Performance monitoring includes security metrics

#### Infrastructure Security
- [ ] Systems are patched and updated
- [ ] Container images are scanned for vulnerabilities
- [ ] Dependencies are regularly updated
- [ ] Access to production systems is restricted
- [ ] Backup systems are tested regularly
- [ ] Disaster recovery plan is in place

### 🔄 Ongoing Security Tasks

#### Daily
- [ ] Review security logs for anomalies
- [ ] Monitor system performance indicators
- [ ] Check for failed login attempts
- [ ] Verify backup completion

#### Weekly
- [ ] Review access logs
- [ ] Update security patches
- [ ] Run vulnerability scans
- [ ] Test incident response procedures

#### Monthly
- [ ] Conduct security assessments
- [ ] Review and update security policies
- [ ] Perform penetration testing
- [ ] Update documentation

#### Quarterly
- [ ] Security training for team
- [ ] Third-party security audit
- [ ] Review and update incident response plan
- [ ] Assess compliance requirements

---

## 🤝 Reporting Security Issues

### 📧 Responsible Disclosure

If you discover a security vulnerability, please report it responsibly:

#### How to Report
- **Email**: security@pilotwaffle.com
- **PGP Key**: Available on request
- **Response Time**: Within 24 hours
- **Resolution Time**: Within 30 days

#### What to Include
- Detailed description of the vulnerability
- Steps to reproduce the issue
- Potential impact assessment
- Proof of concept (if applicable)

#### Our Commitment
- We'll respond within 24 hours
- We'll keep you updated on our progress
- We'll credit you in our security advisories
- We'll work with you on a coordinated disclosure

#### Bug Bounty Program
- **Critical Vulnerabilities**: Up to $5,000
- **High Severity**: Up to $2,000
- **Medium Severity**: Up to $500
- **Low Severity**: Up to $100

### 🔐 Security Contacts

#### Immediate Security Issues
- **Email**: security@pilotwaffle.com
- **Phone**: +1-555-SECURITY (24/7)
- **Encrypted Messaging**: Signal available upon request

#### General Security Inquiries
- **Email**: security@pilotwaffle.com
- **GitHub**: @pilotwaffle/security
- **Discord**: #security channel

### 📜 Security Policy

Our security policy includes:
- Regular security assessments
- Vulnerability disclosure program
- Security awareness training
- Incident response procedures
- Compliance with security standards

---

*Security Guide Version: 4.0.0 | Last Updated: November 2024*

**Remember: Security is everyone's responsibility. Stay vigilant!** 🛡️