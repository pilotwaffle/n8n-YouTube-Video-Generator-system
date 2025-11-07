# 📚 API Documentation

<div align="center">

![API Documentation](https://img.shields.io/badge/API-Documentation-blue?style=for-the-badge&logo=api)
![Version](https://img.shields.io/badge/Version-4.0.0-green?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Production_Ready-success?style=for-the-badge)
![Format](https://img.shields.io/badge/Format-REST%20%2F%20JSON-orange?style=for-the-badge)

**Complete REST API Reference for the n8n YouTube Video Generator System**

</div>

---

## 📋 Table of Contents

- [🌐 Overview](#-overview)
- [🔑 Authentication](#-authentication)
- [📡 Base URLs](#-base-urls)
- [🎙️ Voice Cloning API](#️-voice-cloning-api)
- [🎬 Video Processing API](#-video-processing-api)
- [📅 Content Calendar API](#-content-calendar-api)
- [📊 Analytics API](#-analytics-api)
- [⚙️ Configuration API](#️-configuration-api)
- [🏥 Health & Monitoring](#-health--monitoring)
- [📝 Response Formats](#-response-formats)
- [🚨 Error Codes](#-error-codes)
- [📖 Examples](#-examples)

---

## 🌐 Overview

The n8n YouTube Video Generator System provides a comprehensive REST API for automated video creation, voice cloning, content scheduling, and analytics management. The API is built with FastAPI and follows RESTful principles.

### 🔑 Key Features

- **🎙️ Voice Synthesis**: Clone voices and generate audio
- **🎬 Video Processing**: Professional video editing and effects
- **📅 Smart Scheduling**: Content calendar integration
- **📊 Analytics**: Performance tracking and insights
- **🔄 Batch Processing**: Handle multiple operations simultaneously
- **🛡️ Security**: JWT authentication and rate limiting

### 🎯 API Design Principles

- **RESTful**: Clean URL structure and HTTP methods
- **JSON Format**: Standard JSON request/response format
- **Versioning**: API versioning for backward compatibility
- **Error Handling**: Comprehensive error responses
- **Documentation**: Auto-generated OpenAPI/Swagger docs

---

## 🔑 Authentication

### 🔐 JWT Authentication

All API endpoints (except health and public endpoints) require JWT authentication.

```bash
# Get access token
POST /api/auth/login
Content-Type: application/json

{
  "username": "admin",
  "password": "your_password"
}

# Use token in subsequent requests
Authorization: Bearer <your_jwt_token>
```

### 📡 API Key Authentication

For programmatic access, you can use API keys:

```bash
# Use API key in header
X-API-Key: your_api_key_here

# Or as query parameter
?api_key=your_api_key_here
```

### 🔑 Authentication Endpoints

#### Login
```http
POST /api/auth/login
Content-Type: application/json

{
  "username": "string",
  "password": "string"
}
```

**Response:**
```json
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "token_type": "bearer",
  "expires_in": 3600,
  "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."
}
```

#### Refresh Token
```http
POST /api/auth/refresh
Authorization: Bearer <refresh_token>
```

#### Logout
```http
POST /api/auth/logout
Authorization: Bearer <access_token>
```

---

## 📡 Base URLs

### 🌍 Environment URLs

| Environment | Base URL |
|-------------|----------|
| **Development** | `http://localhost:8000/api/v1` |
| **Production** | `https://api.pilotwaffle.com/v1` |
| **Staging** | `https://staging-api.pilotwaffle.com/v1` |

### 📡 Interactive Documentation

- **Swagger UI**: `/docs`
- **ReDoc**: `/redoc`
- **OpenAPI JSON**: `/openapi.json`

---

## 🎙️ Voice Cloning API

### 🎤 Generate Voice

Create audio from text using specified voice profile.

```http
POST /api/voice/clone
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Body:**
```json
{
  "text": "Welcome to our YouTube channel!",
  "profile_id": "brand_narrator",
  "language": "en",
  "emotion": "confident",
  "voice_settings": {
    "stability": 0.75,
    "similarity_boost": 0.85,
    "style": 0.5
  },
  "output_format": "mp3"
}
```

**Response:**
```json
{
  "task_id": "voice_task_12345",
  "status": "processing",
  "estimated_time": 30,
  "message": "Voice generation started"
}
```

**Check Status:**
```http
GET /api/voice/status/{task_id}
```

**Response:**
```json
{
  "task_id": "voice_task_12345",
  "status": "completed",
  "progress": 100,
  "audio_url": "/api/voice/download/voice_task_12345",
  "duration": 45,
  "file_size": "1.2MB"
}
```

### 📋 Voice Profiles

#### List Profiles
```http
GET /api/voice/profiles
Authorization: Bearer <token>
```

**Response:**
```json
{
  "profiles": [
    {
      "profile_id": "brand_narrator",
      "name": "Brand Narrator",
      "language": "en",
      "gender": "neutral",
      "description": "Professional voice for brand content"
    }
  ],
  "total": 1
}
```

#### Create Profile
```http
POST /api/voice/profiles
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Body:**
```json
{
  "profile_id": "custom_voice",
  "name": "Custom Voice",
  "language": "en",
  "gender": "female",
  "description": "Custom voice profile",
  "voice_characteristics": {
    "pace": "medium",
    "tone": "professional",
    "clarity": "high"
  },
  "audio_sample_url": "/path/to/sample.mp3"
}
```

#### Update Profile
```http
PUT /api/voice/profiles/{profile_id}
Authorization: Bearer <token>
Content-Type: application/json
```

#### Delete Profile
```http
DELETE /api/voice/profiles/{profile_id}
Authorization: Bearer <token>
```

### 🎵 Batch Voice Generation

Generate multiple voiceovers simultaneously.

```http
POST /api/voice/batch
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Body:**
```json
{
  "tasks": [
    {
      "text": "Introduction text",
      "profile_id": "brand_narrator",
      "output_name": "intro.mp3"
    },
    {
      "text": "Main content",
      "profile_id": "brand_narrator",
      "output_name": "main.mp3"
    }
  ]
}
```

---

## 🎬 Video Processing API

### 🎥 Process Video

Apply effects, transitions, and enhancements to video.

```http
POST /api/video/process
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Body:**
```json
{
  "input_path": "/input/raw_footage.mp4",
  "output_path": "/output/processed_video.mp4",
  "template_id": "professional_tutorial",
  "effects": [
    {
      "type": "color_grading",
      "parameters": {
        "brightness": 1.1,
        "contrast": 1.05,
        "saturation": 1.1
      }
    },
    {
      "type": "audio_enhancement",
      "parameters": {
        "noise_reduction": true,
        "volume_normalization": true
      }
    }
  ],
  "motion_graphics": {
    "intro": {
      "template": "logo_reveal",
      "duration": 3
    },
    "lower_thirds": {
      "text": "Video Title",
      "position": "bottom_left"
    }
  }
}
```

**Response:**
```json
{
  "task_id": "video_task_67890",
  "status": "queued",
  "estimated_time": 120,
  "queue_position": 2
}
```

### 📊 Processing Status

```http
GET /api/video/status/{task_id}
Authorization: Bearer <token>
```

**Response:**
```json
{
  "task_id": "video_task_67890",
  "status": "processing",
  "progress": 45,
  "current_stage": "applying_color_grading",
  "estimated_remaining": 60,
  "output_info": {
    "resolution": "1920x1080",
    "duration": 300,
    "file_size": "150MB"
  }
}
```

### 🎨 Video Templates

#### List Templates
```http
GET /api/video/templates
Authorization: Bearer <token>
```

**Response:**
```json
{
  "templates": [
    {
      "template_id": "professional_tutorial",
      "name": "Professional Tutorial",
      "description": "Clean tutorial format",
      "category": "educational",
      "preview_url": "/previews/professional_tutorial.mp4"
    }
  ]
}
```

#### Create Custom Template
```http
POST /api/video/templates
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Body:**
```json
{
  "template_id": "my_template",
  "name": "My Custom Template",
  "description": "Custom video template",
  "video_settings": {
    "resolution": "1920x1080",
    "frame_rate": 30,
    "codec": "h264"
  },
  "effects_pipeline": [
    {
      "type": "color_grading",
      "parameters": {...}
    }
  ]
}
```

### 📹 Batch Processing

```http
POST /api/video/batch
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Body:**
```json
{
  "videos": [
    {
      "input_path": "/input/video1.mp4",
      "template_id": "professional_tutorial",
      "output_name": "processed_video1.mp4"
    }
  ],
  "parallel_processing": true,
  "max_concurrent": 3
}
```

---

## 📅 Content Calendar API

### 📅 Schedule Content

Manage YouTube video scheduling and Google Calendar integration.

```http
POST /api/calendar/schedule
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Body:**
```json
{
  "action": "schedule",
  "video_id": "video_123",
  "title": "Advanced Python Tutorial",
  "description": "Learn advanced Python concepts",
  "scheduled_time": "2024-01-15T10:00:00Z",
  "strategy_id": "tech_education",
  "tags": ["python", "tutorial", "programming"],
  "privacy": "public",
  "notify_subscribers": true
}
```

**Response:**
```json
{
  "schedule_id": "schedule_456",
  "status": "scheduled",
  "calendar_event_id": "google_event_789",
  "scheduled_time": "2024-01-15T10:00:00Z",
  "video_url": "https://youtube.com/watch?v=video_id",
  "reminders": [
    {
      "type": "email",
      "time": "2024-01-15T09:00:00Z"
    }
  ]
}
```

### 📋 List Scheduled Content

```http
GET /api/calendar/scheduled?start_date=2024-01-01&end_date=2024-01-31
Authorization: Bearer <token>
```

**Response:**
```json
{
  "scheduled_items": [
    {
      "schedule_id": "schedule_456",
      "video_id": "video_123",
      "title": "Advanced Python Tutorial",
      "scheduled_time": "2024-01-15T10:00:00Z",
      "status": "scheduled",
      "strategy": "tech_education"
    }
  ],
  "total": 1,
  "date_range": {
    "start": "2024-01-01",
    "end": "2024-01-31"
  }
}
```

### 📅 Content Strategies

#### List Strategies
```http
GET /api/calendar/strategies
Authorization: Bearer <token>
```

#### Create Strategy
```http
POST /api/calendar/strategies
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Body:**
```json
{
  "strategy_id": "tech_reviews",
  "name": "Tech Reviews Channel",
  "posting_frequency": {
    "videos_per_week": 2,
    "shorts_per_week": 5
  },
  "optimal_posting_times": [
    {"day": "tuesday", "time": "18:00"},
    {"day": "thursday", "time": "19:00"}
  ],
  "content_pillars": ["product_reviews", "comparisons", "news"]
}
```

### 🔄 Sync Calendar

```http
POST /api/calendar/sync
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Body:**
```json
{
  "calendar_id": "primary",
  "sync_direction": "bidirectional",
  "date_range": {
    "start": "2024-01-01",
    "end": "2024-12-31"
  }
}
```

---

## 📊 Analytics API

### 📈 Video Analytics

Get performance data for YouTube videos.

```http
GET /api/analytics/videos/{video_id}?metrics=views,likes,comments&period=30d
Authorization: Bearer <token>
```

**Response:**
```json
{
  "video_id": "video_123",
  "period": "30d",
  "metrics": {
    "views": 15420,
    "likes": 892,
    "comments": 156,
    "shares": 45,
    "watch_time_minutes": 8934,
    "average_view_duration": 58,
    "audience_retention": 0.75
  },
  "growth": {
    "views_change": 15.3,
    "engagement_rate": 5.8
  },
  "demographics": {
    "age_groups": {"18-24": 0.25, "25-34": 0.45},
    "gender": {"male": 0.65, "female": 0.35},
    "countries": {"US": 0.40, "UK": 0.15}
  }
}
```

### 📊 Channel Analytics

```http
GET /api/analytics/channel?period=90d&breakdown=true
Authorization: Bearer <token>
```

**Response:**
```json
{
  "channel_id": "UC_channel_id",
  "period": "90d",
  "overview": {
    "total_subscribers": 12500,
    "subscriber_growth": 523,
    "total_views": 892340,
    "total_watch_time": 4567890,
    "revenue_estimate": 2345.67
  },
  "top_videos": [
    {
      "video_id": "video_123",
      "title": "Popular Video",
      "views": 45230,
      "engagement_rate": 8.2
    }
  ],
  "content_performance": {
    "categories": {
      "tutorial": {"views": 234000, "avg_engagement": 7.1},
      "review": {"views": 189000, "avg_engagement": 6.8}
    }
  }
}
```

### 🎯 Content Recommendations

```http
GET /api/analytics/recommendations?type=topics&limit=10
Authorization: Bearer <token>
```

**Response:**
```json
{
  "recommendations": [
    {
      "topic": "Python Machine Learning",
      "potential_views": 25000,
      "competition_level": "medium",
      "suggested_format": "tutorial",
      "trending_score": 8.5
    }
  ],
  "analysis": {
    "channel_strength": "technology",
    "audience_interests": ["programming", "data_science"],
    "opportunity_gaps": ["blockchain_tutorials"]
  }
}
```

---

## ⚙️ Configuration API

### 🔧 System Configuration

#### Get Configuration
```http
GET /api/config/system
Authorization: Bearer <token>
```

**Response:**
```json
{
  "system": {
    "version": "4.0.0",
    "environment": "production",
    "max_concurrent_videos": 5,
    "gpu_acceleration": true,
    "storage": {
      "total_space": "500GB",
      "used_space": "125GB",
      "available_space": "375GB"
    }
  }
}
```

#### Update Configuration
```http
PUT /api/config/system
Authorization: Bearer <token>
Content-Type: application/json
```

### 🔌 API Keys Management

#### List API Keys
```http
GET /api/config/keys
Authorization: Bearer <token>
```

#### Generate API Key
```http
POST /api/config/keys
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Body:**
```json
{
  "name": "Production API Key",
  "permissions": ["voice:read", "video:write"],
  "rate_limit": 1000,
  "expires_at": "2024-12-31T23:59:59Z"
}
```

---

## 🏥 Health & Monitoring

### ❤️ Health Check

```http
GET /api/health
```

**Response:**
```json
{
  "status": "healthy",
  "version": "4.0.0",
  "timestamp": "2024-01-15T10:30:00Z",
  "services": {
    "database": "healthy",
    "redis": "healthy",
    "elevenlabs": "healthy",
    "google_apis": "healthy"
  },
  "system": {
    "cpu_usage": 45.2,
    "memory_usage": 67.8,
    "disk_usage": 25.0,
    "uptime": 86400
  }
}
```

### 📊 Metrics

```http
GET /api/metrics
```

**Response (Prometheus format):**
```
# HELP api_requests_total Total number of API requests
# TYPE api_requests_total counter
api_requests_total 15234

# HELP video_processing_duration_seconds Time spent processing videos
# TYPE video_processing_duration_seconds histogram
video_processing_duration_seconds_bucket{le="60"} 45
video_processing_duration_seconds_bucket{le="120"} 78
video_processing_duration_seconds_bucket{le="+Inf"} 100
```

### 📋 System Status

```http
GET /api/status
Authorization: Bearer <token>
```

**Response:**
```json
{
  "system": {
    "status": "operational",
    "uptime": 86400,
    "version": "4.0.0"
  },
  "services": {
    "voice_cloning": {
      "status": "operational",
      "queue_size": 2,
      "avg_processing_time": 28
    },
    "video_processing": {
      "status": "operational",
      "active_jobs": 3,
      "avg_processing_time": 115
    },
    "calendar_sync": {
      "status": "operational",
      "last_sync": "2024-01-15T09:00:00Z"
    }
  }
}
```

---

## 📝 Response Formats

### ✅ Success Response

```json
{
  "success": true,
  "data": {
    // Response data here
  },
  "message": "Operation completed successfully",
  "timestamp": "2024-01-15T10:30:00Z",
  "request_id": "req_123456"
}
```

### ❌ Error Response

```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid request parameters",
    "details": {
      "field": "text",
      "reason": "Text cannot be empty"
    }
  },
  "timestamp": "2024-01-15T10:30:00Z",
  "request_id": "req_123456"
}
```

### 📄 Paginated Response

```json
{
  "success": true,
  "data": {
    "items": [...],
    "pagination": {
      "page": 1,
      "per_page": 20,
      "total": 145,
      "total_pages": 8,
      "has_next": true,
      "has_prev": false
    }
  }
}
```

---

## 🚨 Error Codes

### HTTP Status Codes

| Status | Meaning | Description |
|--------|---------|-------------|
| **200** | OK | Request successful |
| **201** | Created | Resource created successfully |
| **202** | Accepted | Request accepted for processing |
| **400** | Bad Request | Invalid request parameters |
| **401** | Unauthorized | Authentication required |
| **403** | Forbidden | Insufficient permissions |
| **404** | Not Found | Resource not found |
| **409** | Conflict | Resource conflict |
| **422** | Unprocessable Entity | Validation error |
| **429** | Too Many Requests | Rate limit exceeded |
| **500** | Internal Server Error | Server error |
| **503** | Service Unavailable | Service temporarily unavailable |

### Application Error Codes

| Code | Description |
|------|-------------|
| **AUTH_001** | Invalid authentication credentials |
| **AUTH_002** | Expired authentication token |
| **AUTH_003** | Insufficient permissions |
| **VOICE_001** | Voice profile not found |
| **VOICE_002** | Text too long for voice generation |
| **VOICE_003** | Unsupported language |
| **VIDEO_001** | Video file not found |
| **VIDEO_002** | Unsupported video format |
| **VIDEO_003** | Processing timeout |
| **CALENDAR_001** | Calendar integration not configured |
| **CALENDAR_002** | Invalid scheduling time |
| **API_001** | Rate limit exceeded |
| **API_002** | Invalid API key |
| **SYSTEM_001** | Service temporarily unavailable |
| **SYSTEM_002** | Disk space insufficient |

---

## 📖 Examples

### 🎙️ Complete Voice Generation Workflow

```bash
# 1. Login and get token
curl -X POST "http://localhost:8000/api/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "password"}'

# 2. Generate voice
curl -X POST "http://localhost:8000/api/voice/clone" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Welcome to our advanced tutorial!",
    "profile_id": "brand_narrator",
    "emotion": "confident",
    "output_format": "mp3"
  }'

# 3. Check status
curl -X GET "http://localhost:8000/api/voice/status/voice_task_123" \
  -H "Authorization: Bearer <token>"

# 4. Download audio
curl -X GET "http://localhost:8000/api/voice/download/voice_task_123" \
  -H "Authorization: Bearer <token>" \
  -o "voice_output.mp3"
```

### 🎬 Complete Video Processing Workflow

```bash
# 1. Upload video file
curl -X POST "http://localhost:8000/api/video/upload" \
  -H "Authorization: Bearer <token>" \
  -F "file=@/path/to/video.mp4"

# 2. Process with effects
curl -X POST "http://localhost:8000/api/video/process" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "input_path": "/uploads/video.mp4",
    "template_id": "professional_tutorial",
    "effects": [{"type": "color_grading"}]
  }'

# 3. Monitor progress
curl -X GET "http://localhost:8000/api/video/status/video_task_456" \
  -H "Authorization: Bearer <token>"

# 4. Download processed video
curl -X GET "http://localhost:8000/api/video/download/video_task_456" \
  -H "Authorization: Bearer <token>" \
  -o "processed_video.mp4"
```

### 📅 Schedule Content

```bash
# 1. Create content strategy
curl -X POST "http://localhost:8000/api/calendar/strategies" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "strategy_id": "tech_tutorials",
    "name": "Tech Tutorials",
    "posting_frequency": {"videos_per_week": 3}
  }'

# 2. Schedule video
curl -X POST "http://localhost:8000/api/calendar/schedule" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "video_id": "video_789",
    "title": "Advanced Python Tutorial",
    "scheduled_time": "2024-01-15T10:00:00Z",
    "strategy_id": "tech_tutorials"
  }'

# 3. Sync with Google Calendar
curl -X POST "http://localhost:8000/api/calendar/sync" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"calendar_id": "primary"}'
```

### 📊 Get Analytics

```bash
# Get video performance
curl -X GET "http://localhost:8000/api/analytics/videos/video_123?period=30d" \
  -H "Authorization: Bearer <token>"

# Get channel overview
curl -X GET "http://localhost:8000/api/analytics/channel?period=90d" \
  -H "Authorization: Bearer <token>"

# Get content recommendations
curl -X GET "http://localhost:8000/api/analytics/recommendations" \
  -H "Authorization: Bearer <token>"
```

### 🐍 Python Client Example

```python
import requests
import json

class YouTubeGeneratorAPI:
    def __init__(self, base_url, username, password):
        self.base_url = base_url
        self.token = self._login(username, password)

    def _login(self, username, password):
        response = requests.post(
            f"{self.base_url}/auth/login",
            json={"username": username, "password": password}
        )
        return response.json()["access_token"]

    def generate_voice(self, text, profile_id):
        response = requests.post(
            f"{self.base_url}/voice/clone",
            headers={"Authorization": f"Bearer {self.token}"},
            json={
                "text": text,
                "profile_id": profile_id,
                "output_format": "mp3"
            }
        )
        return response.json()

    def process_video(self, input_path, template_id):
        response = requests.post(
            f"{self.base_url}/video/process",
            headers={"Authorization": f"Bearer {self.token}"},
            json={
                "input_path": input_path,
                "template_id": template_id
            }
        )
        return response.json()

    def schedule_video(self, video_id, title, scheduled_time):
        response = requests.post(
            f"{self.base_url}/calendar/schedule",
            headers={"Authorization": f"Bearer {self.token}"},
            json={
                "video_id": video_id,
                "title": title,
                "scheduled_time": scheduled_time
            }
        )
        return response.json()

# Usage
api = YouTubeGeneratorAPI("http://localhost:8000/api/v1", "admin", "password")

# Generate voice
voice_result = api.generate_voice(
    "Welcome to our channel!",
    "brand_narrator"
)

# Process video
video_result = api.process_video(
    "/input/raw_footage.mp4",
    "professional_tutorial"
)

# Schedule content
schedule_result = api.schedule_video(
    "video_123",
    "Amazing Tutorial",
    "2024-01-15T10:00:00Z"
)
```

---

## 🚀 Getting Started

### 1. Interactive Documentation

Visit `http://localhost:8000/docs` for interactive API documentation with:

- 🎯 **Try it out** functionality
- 📝 **Auto-generated examples**
- 🔍 **Schema validation**
- 📊 **Real-time testing**

### 2. Postman Collection

Import the Postman collection from `docs/postman_collection.json` for:

- 🎨 **Pre-configured requests**
- 🔐 **Authentication setup**
- 📝 **Environment variables**
- 🧪 **Test suites**

### 3. SDK Libraries

Official SDKs available for:

- **Python**: `pip install youtube-generator-sdk`
- **JavaScript**: `npm install youtube-generator-js`
- **Go**: `go get github.com/pilotwaffle/youtube-generator-go`

---

## 📞 Support

- **Documentation**: [docs/](../docs/)
- **Examples**: [examples/](../examples/)
- **Issues**: [GitHub Issues](https://github.com/pilotwaffle/n8n-YouTube-Video-Generator-system/issues)
- **Community**: [GitHub Discussions](https://github.com/pilotwaffle/n8n-YouTube-Video-Generator-system/discussions)

---

*API Documentation Version: 4.0.0 | Last Updated: November 2024*