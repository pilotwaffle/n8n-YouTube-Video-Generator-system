# 🛠️ Development Guide

<div align="center">

![Development Guide](https://img.shields.io/badge/Development-Guide-yellow?style=for-the-badge&logo=code)
![Level](https://img.shields.io/badge/Level-Advanced-red?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Active_Development-orange?style=for-the-badge)

**Comprehensive guide for contributing to the n8n YouTube Video Generator System**

</div>

---

## 📋 Table of Contents

- [🎯 Getting Started](#-getting-started)
- [🏗️ Architecture Overview](#️-architecture-overview)
- [🔧 Development Environment](#-development-environment)
- [📝 Code Standards](#-code-standards)
- [🧪 Testing](#-testing)
- [📚 Documentation](#-documentation)
- [🚀 Build & Deployment](#-build--deployment)
- [🔄 Contribution Workflow](#-contribution-workflow)
- [🐛 Debugging](#-debugging)
- [📊 Performance](#-performance)

---

## 🎯 Getting Started

### 📋 Prerequisites

Before you start developing, ensure you have:

- **Python 3.9+** with development headers
- **Node.js 16+** for n8n development
- **Git** for version control
- **Docker** for containerized development
- **PostgreSQL** (for production database testing)
- **Redis** for caching and queue management

### 🚀 Quick Setup

```bash
# 1. Fork and clone the repository
git clone https://github.com/YOUR_USERNAME/n8n-YouTube-Video-Generator-system.git
cd n8n-YouTube-Video-Generator-system

# 2. Create development environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 3. Install development dependencies
pip install -r requirements.txt
pip install -r requirements-phase4.txt
pip install -r requirements-dev.txt

# 4. Install pre-commit hooks
pre-commit install

# 5. Setup development database
cp config/database.example.yml config/database.yml
python scripts/setup-dev-db.py

# 6. Start development services
docker-compose -f docker-compose.dev.yml up -d

# 7. Run initial tests
python scripts/test-phase4-complete.py
```

### 🏗️ Project Structure

```
youtube-video-generator/
├── 📁 src/                        # Main source code
│   ├── api/                      # API endpoints
│   ├── core/                     # Core business logic
│   ├── models/                   # Database models
│   ├── services/                 # Service layer
│   └── utils/                    # Utility functions
├── 📁 voice-cloning/              # Voice synthesis system
│   ├── src/                      # Voice cloning source
│   ├── models/                   # ML models
│   └── profiles/                 # Voice profiles
├── 📁 advanced-editing/            # Video processing
│   ├── src/                      # Video editing source
│   ├── effects/                  # Visual effects
│   └── templates/                # Processing templates
├── 📁 content-calendar/            # Scheduling system
│   ├── src/                      # Calendar source
│   ├── strategies/               # Content strategies
│   └── integrations/             # Calendar integrations
├── 📁 intelligence/                # AI and automation
│   ├── workflows/                # n8n workflows
│   ├── nodes/                    # Custom n8n nodes
│   └── integrations/             # External integrations
├── 📁 web-dashboard/               # Frontend application
│   ├── src/                      # React/Next.js source
│   ├── components/               # UI components
│   └── pages/                    # Page components
├── 📁 scripts/                    # Development scripts
│   ├── tests/                    # Test scripts
│   ├── utilities/                # Helper scripts
│   └── deployment/               # Deployment scripts
├── 📁 tests/                      # Test suites
│   ├── unit/                     # Unit tests
│   ├── integration/              # Integration tests
│   └── e2e/                      # End-to-end tests
└── 📁 docs/                       # Documentation
```

---

## 🏗️ Architecture Overview

### 🎯 System Architecture

The system follows a **microservices architecture** with clear separation of concerns:

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Web Dashboard │    │   REST API      │    │   n8n Workflows │
│   (React/Next)  │◄──►│   (FastAPI)     │◄──►│   (Automation)  │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │
                                ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│  Voice Service  │    │  Video Service  │    │ Calendar Service│
│ (ElevenLabs)    │    │ (MoviePy/FFmpeg)│    │ (Google Calendar)│
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │
                                ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   PostgreSQL    │    │     Redis       │    │   File Storage  │
│   (Database)    │    │     (Cache)     │    │   (Local/S3)    │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

### 🔧 Core Components

#### 1. API Layer (`src/api/`)
- **FastAPI** application with automatic OpenAPI docs
- **Middleware** for authentication, logging, and CORS
- **Endpoint routing** with versioning support
- **Request/Response models** with Pydantic validation

#### 2. Service Layer (`src/services/`)
- **Business logic** separated from API concerns
- **External service integration** (ElevenLabs, Google APIs)
- **Data processing** and transformation
- **Error handling** and retry mechanisms

#### 3. Database Layer (`src/models/`)
- **SQLAlchemy ORM** with support for PostgreSQL
- **Alembic migrations** for database versioning
- **Relationships** between entities
- **Query optimization** and indexing

#### 4. Integration Layer (`intelligence/`)
- **n8n workflows** for automation
- **Custom nodes** for specialized operations
- **Third-party integrations** (YouTube, Google Calendar)
- **Event-driven architecture**

---

## 🔧 Development Environment

### 🐳 Docker Development Setup

Use Docker Compose for consistent development environments:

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
    volumes:
      - .:/app
      - /app/venv
    environment:
      - ENVIRONMENT=development
      - DEBUG=true
      - DATABASE_URL=postgresql://postgres:password@db:5432/youtube_generator_dev
      - REDIS_URL=redis://redis:6379
    depends_on:
      - db
      - redis
    command: python main.py --reload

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

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"

  n8n:
    image: n8nio/n8n:latest
    ports:
      - "5678:5678"
    environment:
      - N8N_BASIC_AUTH_ACTIVE=false
      - N8N_HOST=localhost
      - N8N_PORT=5678
    volumes:
      - n8n_dev_data:/home/node/.n8n

volumes:
  postgres_dev_data:
  n8n_dev_data:
```

### 🛠️ Development Commands

```bash
# Start development environment
docker-compose -f docker-compose.dev.yml up -d

# Run API server with hot reload
python main.py --reload --debug

# Run tests in watch mode
python -m pytest --watch

# Start n8n in development mode
n8n start --dev

# Run database migrations
alembic upgrade head

# Generate API documentation
python scripts/generate-api-docs.py

# Run linting and formatting
pre-commit run --all-files

# Monitor application logs
tail -f logs/application.log
```

### 🔍 IDE Configuration

#### VSCode Settings (.vscode/settings.json)

```json
{
  "python.defaultInterpreterPath": "./venv/bin/python",
  "python.linting.enabled": true,
  "python.linting.flake8Enabled": true,
  "python.linting.mypyEnabled": true,
  "python.formatting.provider": "black",
  "python.sortImports.args": ["--profile", "black"],
  "editor.formatOnSave": true,
  "editor.codeActionsOnSave": {
    "source.organizeImports": true
  },
  "files.exclude": {
    "**/__pycache__": true,
    "**/venv": true,
    "**/node_modules": true,
    ".pytest_cache": true,
    ".mypy_cache": true
  }
}
```

#### VSCode Extensions

```json
{
  "recommendations": [
    "ms-python.python",
    "ms-python.flake8",
    "ms-python.black-formatter",
    "ms-python.isort",
    "ms-python.mypy-type-checker",
    "bradlc.vscode-tailwindcss",
    "esbenp.prettier-vscode",
    "ms-vscode.vscode-json",
    "redhat.vscode-yaml",
    "ms-azuretools.vscode-docker"
  ]
}
```

---

## 📝 Code Standards

### 🐍 Python Standards

Follow **PEP 8** and additional project conventions:

#### Code Style

```python
# Use Black formatting
# Use isort for imports
# Use type hints consistently
# Maximum line length: 88 characters

# Good example:
from typing import List, Optional, Dict, Any
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class VideoProcessor:
    """Process videos with professional editing effects."""

    def __init__(
        self,
        template_id: str,
        quality_preset: str = "high",
        effects: Optional[List[str]] = None
    ) -> None:
        self.template_id = template_id
        self.quality_preset = quality_preset
        self.effects = effects or []
        self._load_template()

    async def process_video(
        self,
        input_path: str,
        output_path: str,
        progress_callback: Optional[callable] = None
    ) -> Dict[str, Any]:
        """Process video with applied effects.

        Args:
            input_path: Path to input video file
            output_path: Path for processed video output
            progress_callback: Optional callback for progress updates

        Returns:
            Processing results and metadata

        Raises:
            ProcessingError: If video processing fails
        """
        try:
            # Implementation here
            result = await self._apply_effects(input_path, output_path)
            if progress_callback:
                await progress_callback(100)
            return result
        except Exception as e:
            logger.error(f"Video processing failed: {e}")
            raise ProcessingError(f"Failed to process video: {e}")
```

#### Naming Conventions

```python
# Variables and functions: snake_case
user_profile = get_user_data(user_id)

# Classes: PascalCase
class VideoProcessor:
    pass

# Constants: UPPER_SNAKE_CASE
MAX_VIDEO_DURATION = 1800
DEFAULT_QUALITY_PRESET = "high"

# Private methods: underscore prefix
def _internal_method(self):
    pass

# Type aliases: PascalCase
VideoMetadata = Dict[str, Any]
ProcessingResult = Dict[str, Union[str, int, float]]
```

### 📝 Documentation Standards

#### Docstring Format (Google Style)

```python
def generate_voice(
    text: str,
    profile_id: str,
    emotion: str = "neutral",
    language: str = "en",
    output_format: str = "mp3"
) -> VoiceGenerationResult:
    """Generate voice audio from text using specified voice profile.

    This function converts text to speech using AI voice synthesis,
    applying emotion and language settings from the specified profile.

    Args:
        text: The text to convert to speech (max 5000 characters)
        profile_id: ID of the voice profile to use
        emotion: Emotional tone for the voice (happy, sad, neutral)
        language: Language code (en, es, fr, de, etc.)
        output_format: Audio output format (mp3, wav, flac)

    Returns:
        VoiceGenerationResult containing:
        - audio_url: URL to generated audio file
        - duration: Audio duration in seconds
        - file_size: File size in bytes

    Raises:
        ValueError: If text is empty or too long
        ProfileNotFoundError: If voice profile doesn't exist
        VoiceGenerationError: If audio generation fails

    Example:
        >>> result = generate_voice(
        ...     text="Hello, world!",
        ...     profile_id="brand_voice",
        ...     emotion="friendly"
        ... )
        >>> print(f"Generated audio: {result.audio_url}")
    """
```

### 🧪 Testing Standards

#### Test Structure

```python
import pytest
from unittest.mock import Mock, patch
from src.services.voice_service import VoiceService
from src.models.voice_profile import VoiceProfile

class TestVoiceService:
    """Test cases for VoiceService."""

    @pytest.fixture
    def voice_service(self):
        """Create VoiceService instance for testing."""
        return VoiceService()

    @pytest.fixture
    def sample_profile(self):
        """Create sample voice profile for testing."""
        return VoiceProfile(
            profile_id="test_profile",
            name="Test Voice",
            language="en",
            gender="neutral"
        )

    async def test_generate_voice_success(
        self,
        voice_service,
        sample_profile
    ):
        """Test successful voice generation."""
        # Arrange
        text = "Hello, world!"
        expected_duration = 2.5

        # Act
        result = await voice_service.generate_voice(
            text=text,
            profile_id=sample_profile.profile_id
        )

        # Assert
        assert result.audio_url is not None
        assert result.duration > 0
        assert result.text == text

    async def test_generate_voice_empty_text(
        self,
        voice_service
    ):
        """Test voice generation with empty text raises ValueError."""
        # Arrange & Act & Assert
        with pytest.raises(ValueError, match="Text cannot be empty"):
            await voice_service.generate_voice(text="", profile_id="test")

    @patch('src.services.voice_service.elevenlabs_client')
    async def test_generate_voice_api_error(
        self,
        mock_client,
        voice_service
    ):
        """Test handling of API errors during voice generation."""
        # Arrange
        mock_client.generate.return_value.raise_for_status.side_effect = (
            Exception("API Error")
        )

        # Act & Assert
        with pytest.raises(VoiceGenerationError):
            await voice_service.generate_voice(
                text="Test",
                profile_id="test"
            )
```

---

## 🧪 Testing

### 🏃 Running Tests

```bash
# Run all tests
python -m pytest

# Run specific test file
python -m pytest tests/test_voice_service.py

# Run with coverage
python -m pytest --cov=src --cov-report=html

# Run integration tests
python -m pytest tests/integration/

# Run performance tests
python -m pytest tests/performance/ -v

# Run tests in parallel
python -m pytest -n auto
```

### 📊 Test Categories

#### 1. Unit Tests
- **Purpose**: Test individual functions and classes
- **Location**: `tests/unit/`
- **Coverage**: Aim for 90%+ code coverage

#### 2. Integration Tests
- **Purpose**: Test component interactions
- **Location**: `tests/integration/`
- **Database**: Use test database with fixtures

#### 3. End-to-End Tests
- **Purpose**: Test complete user workflows
- **Location**: `tests/e2e/`
- **Environment**: Use staging environment

#### 4. Performance Tests
- **Purpose**: Test system performance under load
- **Location**: `tests/performance/`
- **Tools**: Locust, pytest-benchmark

### 🔧 Test Configuration

#### pytest.ini

```ini
[tool:pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*
addopts =
    --verbose
    --tb=short
    --strict-markers
    --disable-warnings
    --cov=src
    --cov-report=term-missing
    --cov-report=html:htmlcov
    --cov-fail-under=80
markers =
    unit: Unit tests
    integration: Integration tests
    e2e: End-to-end tests
    slow: Slow running tests
    performance: Performance tests
```

---

## 📚 Documentation

### ✍️ Writing Documentation

#### Documentation Types

1. **API Documentation** - Auto-generated from OpenAPI
2. **User Guides** - Step-by-step usage instructions
3. **Developer Docs** - Architecture and contribution guides
4. **Code Comments** - Inline documentation for complex logic

#### Documentation Standards

```markdown
# Use clear headings and subheadings
# Include code examples with syntax highlighting
# Provide command-line and API examples
# Add screenshots and diagrams where helpful
# Keep documentation up-to-date with code changes
```

### 🔧 Documentation Tools

```bash
# Generate API docs
python scripts/generate-api-docs.py

# Build documentation site
mkdocs build

# Serve documentation locally
mkdocs serve

# Check documentation coverage
python scripts/check-doc-coverage.py
```

---

## 🚀 Build & Deployment

### 🏗️ Build Process

```bash
# Build for development
python scripts/build-dev.py

# Build for production
python scripts/build-prod.py

# Create Docker image
docker build -t youtube-generator:latest .

# Build frontend assets
cd web-dashboard
npm run build

# Package application
python scripts/package.py
```

### 🚢 Deployment Pipeline

1. **Pre-deployment Checks**
   - Run all tests
   - Security scan
   - Performance benchmark
   - Documentation generation

2. **Build Stage**
   - Compile application
   - Build Docker images
   - Run quality gates
   - Tag releases

3. **Deploy Stage**
   - Deploy to staging
   - Run smoke tests
   - Deploy to production
   - Monitor health

---

## 🔄 Contribution Workflow

### 🌟 Making Changes

1. **Create Issue**
   - Describe the feature or bug
   - Include acceptance criteria
   - Assign labels and milestone

2. **Create Branch**
   ```bash
   git checkout -b feature/your-feature-name
   # or
   git checkout -b fix/your-bug-fix
   ```

3. **Make Changes**
   - Follow code standards
   - Add tests
   - Update documentation

4. **Test Changes**
   ```bash
   # Run linting
   pre-commit run --all-files

   # Run tests
   python -m pytest

   # Check type hints
   mypy src/
   ```

5. **Commit Changes**
   ```bash
   # Use conventional commits
   git commit -m "feat: add voice cloning feature"

   # Examples:
   # feat: new feature
   # fix: bug fix
   # docs: documentation changes
   # style: formatting changes
   # refactor: code refactoring
   # test: adding tests
   # chore: maintenance changes
   ```

6. **Push and PR**
   ```bash
   git push origin feature/your-feature-name
   # Create Pull Request on GitHub
   ```

### 📝 Pull Request Template

```markdown
## Description
Brief description of changes made.

## Type of Change
- [ ] Bug fix (non-breaking change that fixes an issue)
- [ ] New feature (non-breaking change that adds functionality)
- [ ] Breaking change (fix or feature that would cause existing functionality to not work as expected)
- [ ] Documentation update

## Testing
- [ ] Unit tests pass
- [ ] Integration tests pass
- [ ] Manual testing completed
- [ ] Performance tests pass

## Checklist
- [ ] Code follows project style guidelines
- [ ] Self-review completed
- [ ] Documentation updated
- [ ] Tests added/updated
- [ ] Ready for review
```

---

## 🐛 Debugging

### 🔍 Common Debugging Scenarios

#### 1. API Issues

```bash
# Check API logs
tail -f logs/api.log

# Test API endpoints
curl -X GET http://localhost:8000/api/health

# Debug with pdb
python -m pdb -c continue src/main.py
```

#### 2. Database Issues

```bash
# Check database connection
python scripts/test-db-connection.py

# Run database migrations
alembic upgrade head

# Reset database
python scripts/reset-database.py
```

#### 3. Performance Issues

```bash
# Profile application
python -m cProfile -o profile.stats src/main.py

# Monitor memory usage
python -m memory_profiler src/main.py

# Check system resources
htop
```

### 🛠️ Debugging Tools

```bash
# Python debugging
import pdb; pdb.set_trace()

# Logging
import logging
logger = logging.getLogger(__name__)
logger.info("Debug message")

# Performance profiling
import cProfile
import pstats

profiler = cProfile.Profile()
profiler.enable()
# ... code to profile ...
profiler.disable()
stats = pstats.Stats(profiler)
stats.sort_stats('cumulative').print_stats(20)
```

---

## 📊 Performance

### ⚡ Performance Guidelines

#### 1. Database Optimization

```python
# Use indexes for frequent queries
class Video(Base):
    __tablename__ = "videos"

    id = Column(Integer, primary_key=True)
    created_at = Column(DateTime, index=True)  # Add index
    user_id = Column(Integer, ForeignKey("users.id"), index=True)  # Add index

# Use connection pooling
engine = create_engine(
    DATABASE_URL,
    pool_size=20,
    max_overflow=30,
    pool_pre_ping=True
)

# Use select_related/prefetch_related
videos = session.query(Video).options(
    selectinload(Video.user),
    selectinload(Video.voice_profile)
).all()
```

#### 2. Async/Await Patterns

```python
import asyncio
import aiofiles

async def process_multiple_videos(video_paths: List[str]):
    """Process multiple videos concurrently."""
    tasks = [process_video(path) for path in video_paths]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    return results

# Use async context managers
async def generate_voice_async(text: str):
    async with aiofiles.open('output.mp3', 'wb') as f:
        audio_data = await voice_client.generate(text)
        await f.write(audio_data)
```

#### 3. Caching Strategies

```python
import redis
from functools import wraps

redis_client = redis.Redis(host='localhost', port=6379, db=0)

def cache_result(expiration=3600):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            cache_key = f"{func.__name__}:{hash(str(args) + str(kwargs))}"

            # Try to get from cache
            cached_result = redis_client.get(cache_key)
            if cached_result:
                return json.loads(cached_result)

            # Execute function and cache result
            result = await func(*args, **kwargs)
            redis_client.setex(
                cache_key,
                expiration,
                json.dumps(result)
            )
            return result
        return wrapper
    return decorator

@cache_result(expiration=1800)
async def get_voice_profile(profile_id: str):
    # Database query or API call
    pass
```

### 📈 Monitoring and Metrics

```python
from prometheus_client import Counter, Histogram, Gauge
import time

# Define metrics
video_processing_counter = Counter(
    'video_processing_total',
    'Total number of videos processed',
    ['status', 'template']
)

video_processing_duration = Histogram(
    'video_processing_seconds',
    'Time spent processing videos'
)

active_tasks_gauge = Gauge(
    'active_processing_tasks',
    'Number of currently active tasks'
)

# Use metrics
@video_processing_duration.time()
def process_video_with_metrics(video_path: str):
    active_tasks_gauge.inc()
    start_time = time.time()

    try:
        result = process_video(video_path)
        video_processing_counter.labels(
            status='success',
            template=result.template
        ).inc()
        return result
    except Exception as e:
        video_processing_counter.labels(
            status='error',
            template='unknown'
        ).inc()
        raise
    finally:
        active_tasks_gauge.dec()
```

---

## 🎉 Contributing

Thank you for contributing to the n8n YouTube Video Generator System!

### 📞 Getting Help

- **Discord**: Join our development community
- **GitHub Issues**: Report bugs and request features
- **Documentation**: Check existing docs first
- **Email**: development@pilotwaffle.com

### 🏆 Recognition

Contributors are recognized through:
- GitHub contributor statistics
- Release notes acknowledgments
- Community spotlights
- Contribution badges

---

*Development Guide Version: 4.0.0 | Last Updated: November 2024*