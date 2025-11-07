# 🤝 Contributing to n8n YouTube Video Generator

<div align="center">

![Contributing](https://img.shields.io/badge/Contributing-Welcome-brightgreen?style=for-the-badge&logo=github)
![License](https://img.shields.io/badge/License-MIT-blue?style=for-the-badge)
![PRs](https://img.shields.io/badge/PRs-Welcome-success?style=for-the-badge)

**Guidelines for contributing to the n8n YouTube Video Generator System**

</div>

---

## 📋 Table of Contents

- [🎯 How to Contribute](#-how-to-contribute)
- [🛠️ Development Setup](#️-development-setup)
- [📝 Coding Standards](#-coding-standards)
- [🧪 Testing Guidelines](#-testing-guidelines)
- [📚 Documentation Standards](#-documentation-standards)
- [🔍 Pull Request Process](#-pull-request-process)
- [🐛 Bug Reports](#-bug-reports)
- [💡 Feature Requests](#-feature-requests)
- [📋 Code of Conduct](#-code-of-conduct)

---

## 🎯 How to Contribute

We welcome all forms of contributions! Here are ways you can help:

### 🛠️ Code Contributions

- **Bug fixes** - Help us squash bugs
- **New features** - Add exciting new capabilities
- **Performance improvements** - Make the system faster
- **Code refactoring** - Improve code quality
- **Testing** - Increase test coverage

### 📚 Documentation

- **User guides** - Help users understand the system
- **API documentation** - Improve developer experience
- **Tutorials** - Create step-by-step guides
- **Examples** - Provide code samples
- **Translations** - Help internationalize the project

### 🎨 Design & UX

- **UI improvements** - Enhance the web dashboard
- **User experience** - Improve usability
- **Visual design** - Better graphics and templates
- **Accessibility** - Make the system more inclusive

### 🌐 Community

- **Support** - Help other users in discussions
- **Feedback** - Provide constructive suggestions
- **Promotion** - Share the project with others
- **Testing** - Test features and report issues

---

## 🛠️ Development Setup

### 📋 Prerequisites

Before you start, make sure you have:

- **Python 3.9+** - Core development language
- **Node.js 16+** - For n8n integration
- **Git** - Version control
- **Docker** - (Optional) For containerized development
- **FFmpeg** - Video processing library

### 🔧 Step-by-Step Setup

#### 1. Fork and Clone

```bash
# Fork the repository on GitHub
# Then clone your fork
git clone https://github.com/YOUR_USERNAME/n8n-YouTube-Video-Generator-system.git
cd n8n-YouTube-Video-Generator-system

# Add upstream remote
git remote add upstream https://github.com/pilotwaffle/n8n-YouTube-Video-Generator-system.git
```

#### 2. Create Virtual Environment

```bash
# Create Python virtual environment
python -m venv venv

# Activate it
# Linux/macOS:
source venv/bin/activate
# Windows:
venv\Scripts\activate

# Upgrade pip
pip install --upgrade pip
```

#### 3. Install Dependencies

```bash
# Install production dependencies
pip install -r requirements.txt
pip install -r requirements-phase4.txt

# Install development dependencies
pip install -r requirements-dev.txt

# Install n8n globally
npm install -g n8n
```

#### 4. Set Up Environment

```bash
# Copy environment template
cp .env.example .env

# Edit with your development settings
nano .env

# Generate development keys
python scripts/generate-dev-keys.py
```

#### 5. Initialize Database

```bash
# Set up development database
python scripts/init_database.py --dev

# Run migrations
python scripts/migrate_database.py --dev
```

#### 6. Verify Installation

```bash
# Run all tests
python scripts/test-phase4-complete.py

# Check system health
python scripts/system-check.py
```

### 🌿 Development Workflow

#### Branch Strategy

We use a simplified Git flow:

```
main                 # Production-ready code
├── develop          # Development integration
├── feature/*        # New features
├── bugfix/*         # Bug fixes
├── hotfix/*         # Critical fixes
└── release/*        # Release preparation
```

#### Creating a Feature Branch

```bash
# Sync with upstream
git fetch upstream
git checkout main
git merge upstream/main

# Create feature branch
git checkout -b feature/your-feature-name

# Start developing...
```

#### Commit Messages

We follow [Conventional Commits](https://www.conventionalcommits.org/):

```bash
# Feature
git commit -m "feat: add voice cloning with emotion control"

# Bug fix
git commit -m "fix: resolve video processing memory leak"

# Documentation
git commit -m "docs: update API documentation"

# Performance
git commit -m "perf: optimize video rendering speed"

# Breaking change
git commit -m "feat!: redesign voice profile API"
```

---

## 📝 Coding Standards

### 🐍 Python Code Style

We follow **PEP 8** with some additional guidelines:

#### Formatting

```python
# Use Black for formatting
black --line-length 88 .

# Use isort for imports
isort .

# Use flake8 for linting
flake8 --max-line-length 88 .
```

#### Type Hints

```python
from typing import Optional, List, Dict, Union
import asyncio

def process_video(
    input_path: str,
    template_id: str,
    output_path: Optional[str] = None,
    effects: Optional[List[Dict]] = None
) -> Dict[str, Union[str, int]]:
    """Process a video with specified effects and template.

    Args:
        input_path: Path to input video file
        template_id: ID of video template to use
        output_path: Optional output path
        effects: Optional list of effects to apply

    Returns:
        Dictionary containing processing results
    """
    # Implementation here
    pass
```

#### Docstrings

```python
def generate_voice(
    text: str,
    profile_id: str,
    emotion: str = "neutral"
) -> str:
    """Generate voice audio from text using specified profile.

    This function uses the ElevenLabs API to synthesize speech
    from the provided text, applying the specified emotion
    and voice profile characteristics.

    Args:
        text: Text to convert to speech
        profile_id: Voice profile identifier
        emotion: Emotion to apply (default: neutral)

    Returns:
        Path to generated audio file

    Raises:
        ValueError: If text is empty or profile_id is invalid
        APIError: If voice generation fails

    Example:
        >>> audio_path = generate_voice(
        ...     "Hello world",
        ...     "brand_narrator",
        ...     "friendly"
        ... )
        >>> print(f"Audio saved to: {audio_path}")
    """
    # Implementation
    pass
```

#### Error Handling

```python
import logging
from typing import Optional

logger = logging.getLogger(__name__)

class VoiceGenerationError(Exception):
    """Custom exception for voice generation errors."""
    pass

def generate_voice_safe(
    text: str,
    profile_id: str,
    retries: int = 3
) -> Optional[str]:
    """Generate voice with error handling and retries."""
    for attempt in range(retries):
        try:
            # Attempt voice generation
            result = _generate_voice_impl(text, profile_id)
            return result

        except APIError as e:
            logger.warning(f"Voice generation attempt {attempt + 1} failed: {e}")
            if attempt == retries - 1:
                raise VoiceGenerationError(f"Failed after {retries} attempts") from e

        except Exception as e:
            logger.error(f"Unexpected error in voice generation: {e}")
            raise

    return None
```

### 🌐 JavaScript/Node.js Code

For n8n workflows and web components:

```javascript
// Use ES6+ syntax
const generateVoice = async (text, profileId, options = {}) => {
  try {
    const response = await fetch('/api/voice/clone', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`
      },
      body: JSON.stringify({
        text,
        profile_id: profileId,
        ...options
      })
    });

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    return await response.json();

  } catch (error) {
    console.error('Voice generation failed:', error);
    throw error;
  }
};

// Use JSDoc for documentation
/**
 * Generates voice audio from text
 * @param {string} text - Text to convert to speech
 * @param {string} profileId - Voice profile identifier
 * @param {Object} [options={}] - Additional options
 * @returns {Promise<Object>} Promise that resolves to generation result
 */
```

### 📁 File Organization

```
project/
├── src/                    # Main source code
│   ├── voice/             # Voice cloning module
│   ├── video/             # Video processing module
│   ├── calendar/          # Calendar integration
│   └── api/               # API endpoints
├── tests/                 # Test files
├── docs/                  # Documentation
├── scripts/               # Utility scripts
├── config/                # Configuration files
└── examples/              # Example usage
```

---

## 🧪 Testing Guidelines

### 📊 Test Coverage Requirements

- **Overall Coverage**: Minimum 75%
- **Critical Paths**: Minimum 90%
- **New Features**: Must have tests before merge

### 🧪 Test Types

#### Unit Tests

```python
import pytest
from unittest.mock import Mock, patch
from voice.voice_cloner import VoiceCloner

class TestVoiceCloner:
    """Test suite for VoiceCloner class."""

    def setup_method(self):
        """Set up test fixtures."""
        self.cloner = VoiceCloner(api_key="test_key")

    def test_generate_voice_success(self):
        """Test successful voice generation."""
        # Arrange
        text = "Hello world"
        profile_id = "test_profile"

        # Act
        result = self.cloner.generate(text, profile_id)

        # Assert
        assert result is not None
        assert result["status"] == "success"

    @patch('voice.voice_cloner.requests.post')
    def test_generate_voice_api_error(self, mock_post):
        """Test handling of API errors."""
        # Arrange
        mock_post.side_effect = requests.RequestException("API Error")

        # Act & Assert
        with pytest.raises(VoiceGenerationError):
            self.cloner.generate("test", "profile")
```

#### Integration Tests

```python
import pytest
from fastapi.testclient import TestClient
from main import app

class TestVoiceAPI:
    """Integration tests for voice API."""

    def setup_method(self):
        """Set up test client."""
        self.client = TestClient(app)
        self.token = "test_token"

    def test_voice_generation_endpoint(self):
        """Test voice generation API endpoint."""
        response = self.client.post(
            "/api/voice/clone",
            json={
                "text": "Test text",
                "profile_id": "test_profile"
            },
            headers={"Authorization": f"Bearer {self.token}"}
        )

        assert response.status_code == 202
        assert "task_id" in response.json()
```

#### Performance Tests

```python
import time
import pytest
from voice.voice_cloner import VoiceCloner

class TestPerformance:
    """Performance test suite."""

    def test_voice_generation_speed(self):
        """Test voice generation meets speed requirements."""
        cloner = VoiceCloner(api_key="test_key")

        start_time = time.time()
        result = cloner.generate("Short text", "profile")
        end_time = time.time()

        processing_time = end_time - start_time
        assert processing_time < 30  # Should complete within 30 seconds

    @pytest.mark.parametrize("text_length", [100, 500, 1000, 2000])
    def test_processing_time_vs_length(self, text_length):
        """Test processing time scales appropriately with text length."""
        cloner = VoiceCloner(api_key="test_key")
        text = "Test " * text_length

        start_time = time.time()
        cloner.generate(text, "profile")
        end_time = time.time()

        processing_time = end_time - start_time

        # Processing time should scale linearly, not exponentially
        assert processing_time < text_length * 0.05  # 50ms per character
```

### 🧪 Running Tests

```bash
# Run all tests
python -m pytest

# Run with coverage
python -m pytest --cov=src --cov-report=html

# Run specific test file
python -m pytest tests/test_voice_cloner.py

# Run with verbose output
python -m pytest -v

# Run performance tests
python -m pytest tests/performance/ -m slow
```

### 📝 Test Data

```python
# Use fixtures for test data
@pytest.fixture
def sample_voice_profile():
    """Sample voice profile for testing."""
    return {
        "profile_id": "test_profile",
        "name": "Test Voice",
        "language": "en",
        "gender": "neutral"
    }

@pytest.fixture
def mock_api_response():
    """Mock API response for testing."""
    return {
        "task_id": "test_task_123",
        "status": "completed",
        "audio_url": "/api/voice/download/test_task_123"
    }
```

---

## 📚 Documentation Standards

### 📖 Markdown Guidelines

#### Document Structure

```markdown
# Document Title

Brief description of what this document covers.

## Table of Contents
- [Section 1](#section-1)
- [Section 2](#section-2)

## Section 1

Content with proper headings, code blocks, and examples.

### Subsection

More detailed content.

#### Code Examples

```python
# Include runnable code examples
def example_function():
    return "This is an example"
```

#### Tables

| Feature | Description | Status |
|---------|-------------|--------|
| Feature 1 | Description | ✅ Done |
| Feature 2 | Description | 🚧 In Progress |

> **Note:** Important information and warnings
```

#### Code Documentation

```python
def generate_voice(
    text: str,
    profile_id: str,
    options: Optional[Dict[str, Any]] = None
) -> VoiceGenerationResult:
    """
    Generate voice audio from text using AI voice synthesis.

    Args:
        text: The text to convert to speech (max 5000 characters)
        profile_id: Voice profile identifier
        options: Additional generation options

    Returns:
        VoiceGenerationResult: Contains generation status and results

    Raises:
        VoiceGenerationError: If generation fails
        InvalidTextError: If text is invalid

    Example:
        >>> result = generate_voice(
        ...     "Hello, world!",
        ...     "brand_narrator",
        ...     {"emotion": "friendly"}
        ... )
        >>> print(result.audio_url)
        '/api/voice/download/12345'
    """
    pass
```

### 📸 Screenshots and Diagrams

#### Including Screenshots

```markdown
### Dashboard Overview

![Dashboard Screenshot](../images/dashboard-overview.png)

*The main dashboard shows system status and quick actions.*
```

#### Creating Diagrams

Use Mermaid for diagrams:

```markdown
### Voice Generation Workflow

```mermaid
graph TD
    A[Text Input] --> B[Validate Text]
    B --> C[Select Voice Profile]
    C --> D[Call ElevenLabs API]
    D --> E[Process Audio]
    E --> F[Save Result]
    F --> G[Return Audio URL]
```

### 🔄 Documentation Updates

When updating code, also update:

- **API Documentation** - Update OpenAPI specs
- **User Guide** - Update usage instructions
- **README** - Update feature list
- **Changelog** - Record breaking changes

---

## 🔍 Pull Request Process

### 📋 Before Submitting

#### 1. Complete Your Work

```bash
# Ensure all tests pass
python -m pytest

# Check code quality
flake8 src/
black --check src/
isort --check-only src/

# Run full system test
python scripts/test-phase4-complete.py
```

#### 2. Update Documentation

```bash
# Update API docs
python scripts/generate-api-docs.py

# Update user guide examples
python scripts/update-examples.py

# Update changelog
echo "## [Unreleased]" >> CHANGELOG.md
echo "- Added new feature description" >> CHANGELOG.md
```

#### 3. Clean Up

```bash
# Remove temporary files
find . -name "*.pyc" -delete
find . -name "__pycache__" -type d -exec rm -rf {} +

# Format code
black src/
isort src/
```

### 📝 Pull Request Template

Use this template for your PR:

```markdown
## 🎯 Description
Brief description of what this PR does.

## 🛠️ Changes Made
- [ ] Bug fix
- [ ] New feature
- [ ] Breaking change
- [ ] Documentation update

## 🧪 Testing
- [ ] Unit tests pass
- [ ] Integration tests pass
- [ ] Manual testing completed
- [ ] Performance tests run

## 📚 Documentation
- [ ] API documentation updated
- [ ] User guide updated
- [ ] Examples provided
- [ ] Changelog updated

## 🔗 Related Issues
Closes #issue_number

## 📸 Screenshots
(If applicable, include screenshots)

## 🧪 Checklist
- [ ] Code follows project style guidelines
- [ ] Self-review completed
- [ ] All tests passing
- [ ] Documentation updated
- [ ] No breaking changes (or documented)
```

### 🔄 Review Process

#### What Reviewers Look For

1. **Code Quality**
   - Follows coding standards
   - Clear, readable code
   - Appropriate comments

2. **Functionality**
   - Works as expected
   - Handles edge cases
   - Proper error handling

3. **Testing**
   - Adequate test coverage
   - Tests are meaningful
   - No test failures

4. **Documentation**
   - Updated and accurate
   - Includes examples
   - Clear explanations

#### Responding to Feedback

```bash
# Make requested changes
git checkout feature/your-branch
# Make changes...

# Commit changes
git commit -m "fix: address reviewer feedback"

# Push updates
git push origin feature/your-branch
```

---

## 🐛 Bug Reports

### 📝 Bug Report Template

```markdown
## 🐛 Bug Description
Clear description of the bug

## 🔄 Reproduction Steps
1. Go to '...'
2. Click on '....'
3. Scroll down to '....'
4. See error

## 🎯 Expected Behavior
What you expected to happen

## 📸 Screenshots
Add screenshots to help explain your problem

## 🖥️ Environment
- OS: [e.g. Ubuntu 20.04]
- Python version: [e.g. 3.9.0]
- Browser: [e.g. Chrome, Firefox]
- Version: [e.g. v4.0.0]

## 📋 Additional Context
Add any other context about the problem here

## 🔍 Possible Solution
(If you have a solution, please describe it)
```

### 🔍 Debugging Information

When reporting bugs, include:

```bash
# System information
python scripts/system-info.py

# Application logs
tail -n 100 logs/application.log

# Error logs
tail -n 100 logs/error.log

# Configuration
cat .env | grep -v "API_KEY\|PASSWORD\|SECRET"
```

---

## 💡 Feature Requests

### 📝 Feature Request Template

```markdown
## 🚀 Feature Description
Clear description of the feature

## 💡 Problem Statement
What problem does this feature solve?

## 🎯 Proposed Solution
How would you like to solve it?

## 🔄 Alternatives Considered
What other approaches have you considered?

## 📈 Benefits
What benefits would this feature provide?

## 🔄 Implementation Ideas
(If you have ideas for implementation)

## 📚 Additional Context
Add any other context or screenshots
```

### 🌟 Feature Categories

- **Core Features** - Essential functionality
- **Enhancements** - Improvements to existing features
- **Integrations** - New service integrations
- **Performance** - Speed and efficiency improvements
- **User Experience** - UI/UX improvements
- **Documentation** - Better documentation and examples

---

## 📋 Code of Conduct

### 🌟 Our Pledge

We are committed to providing a welcoming and inclusive environment for everyone, regardless of:

- **Background** - Education, experience level
- **Identity** - Gender, sexual orientation, disability
- **Culture** - Ethnicity, nationality, religion
- **Opinions** - Technical preferences, viewpoints

### 🤝 Expected Behavior

- **Be Respectful** - Treat others with courtesy
- **Be Constructive** - Provide helpful feedback
- **Be Inclusive** - Welcome newcomers and help them learn
- **Be Professional** - Maintain professional conduct
- **Be Collaborative** - Work together toward shared goals

### 🚫 Unacceptable Behavior

- **Harassment** - Unwelcome conduct or comments
- **Discrimination** - Prejudiced behavior or language
- **Spam** - Unrelated or promotional content
- **Trolling** - Disruptive or inflammatory behavior
- **Privacy Violations** - Sharing private information

### 📞 Reporting Issues

If you experience or witness unacceptable behavior:

1. **Email**: conduct@pilotwaffle.com
2. **GitHub**: Report to project maintainers
3. **Private Message**: Contact maintainers directly

All reports will be handled confidentially and investigated promptly.

---

## 🏆 Recognition

### 🌟 Contributor Recognition

We recognize and appreciate all contributions:

- **Contributor List** - All contributors are listed in README
- **Release Notes** - Major contributors mentioned in releases
- **Special Thanks** - Outstanding contributors highlighted
- **Community Awards** - Annual recognition for top contributors

### 📊 Contribution Metrics

```bash
# Generate contributor report
python scripts/generate-contributor-report.py

# View contribution statistics
git shortlog --summary --numbered --all
```

### 🎉 Achievement Badges

Contributors can earn badges for:

- 🐛 **Bug Hunter** - 5+ bug fixes
- ✨ **Feature Champion** - 3+ major features
- 📚 **Documentation Guru** - 10+ documentation improvements
- 🧪 **Testing Master** - 90%+ test coverage contributions
- 🚀 **Performance Hero** - Significant performance improvements

---

## 📞 Getting Help

### 💬 Community Support

- **GitHub Discussions**: General questions and ideas
- **Discord Server**: Real-time chat and support
- **Stack Overflow**: Technical questions with tag `n8n-youtube-generator`

### 📧 Direct Support

For maintainer-only questions:

- **Email**: maintainers@pilotwaffle.com
- **GitHub Issues**: Bugs and feature requests
- **Private Channels**: Security issues and sensitive matters

### 📚 Learning Resources

- **[API Documentation](docs/API_DOCUMENTATION.md)** - Complete API reference
- **[User Guide](docs/USER_GUIDE.md)** - Step-by-step usage
- **[Installation Guide](docs/INSTALLATION.md)** - Setup instructions
- **[Examples](examples/)** - Code examples and templates

---

## 🎉 Thank You!

Thank you for considering contributing to the n8n YouTube Video Generator System! Your contributions help make this project better for everyone.

### 🚀 Ready to Start?

1. **Fork the repository** - Create your copy
2. **Set up development** - Follow the setup guide
3. **Find an issue** - Look for good first issues
4. **Make your changes** - Follow the guidelines
5. **Submit a PR** - We'll review and merge!

### 📊 Project Statistics

- **Contributors**: [![Contributors](https://contrib.rocks/image?repo=pilotwaffle/n8n-YouTube-Video-Generator-system)](https://github.com/pilotwaffle/n8n-YouTube-Video-Generator-system/graphs/contributors)
- **Issues**: Open issues and PRs welcome
- **Community**: Active and growing

---

*Contributing Guidelines Version: 4.0.0 | Last Updated: November 2024*