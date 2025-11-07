# YouTube Video Generator - n8n Automation System

A comprehensive n8n workflow automation system that generates complete 23-minute YouTube videos from simple topic input using AI-powered script generation, voice synthesis, and automated video assembly.

## 🎯 Overview

This system transforms a single topic into a complete, production-ready YouTube video through the following automated pipeline:

1. **Script Generation** - Claude Sonnet 4.5 creates engaging 3,450-word scripts
2. **Voice Synthesis** - ElevenLabs generates professional narration
3. **Video Assembly** - FFmpeg assembles talking head videos with B-roll
4. **YouTube Upload** - Automated publishing with optimized metadata
5. **Notifications** - Slack alerts on completion

## 🚀 Quick Start

### Prerequisites

- Python 3.11 or higher
- FFmpeg installed and in PATH
- n8n instance (self-hosted or cloud)
- Required API keys (see setup guide)

### Installation

1. **Clone/Download the project:**
   ```bash
   cd E:/youtube-video-generator
   ```

2. **Run the setup script:**
   ```bash
   python scripts/setup-environment.py
   ```

3. **Configure API keys:**
   ```bash
   cp config/.env.example .env
   # Edit .env with your actual API keys
   ```

4. **Test API connections:**
   ```bash
   python scripts/test-apis.py
   ```

5. **Import n8n workflows:**
   - Open n8n interface
   - Import workflows from `n8n-workflows/` directory
   - Configure credentials for each service

## 📁 Project Structure

```
youtube-video-generator/
├── n8n-workflows/                 # n8n workflow definitions
│   ├── main-youtube-generator.json
│   ├── script-generation-subflow.json
│   └── video-publishing-subflow.json
├── config/                        # Configuration files
│   ├── .env.example               # Environment variables template
│   └── api-config.json           # API configuration settings
├── scripts/                       # Utility scripts
│   ├── setup-environment.py       # Environment setup and validation
│   └── test-apis.py              # API connection testing
├── temp/                         # Temporary file storage
│   ├── audio/                    # Generated audio files
│   ├── video/                    # Assembled video files
│   └── assets/                   # Background images, B-roll
├── docs/                         # Documentation
│   ├── README.md                 # This file
│   └── API-setup.md              # API configuration guide
└── output/                       # Final generated videos
```

## 🔧 Configuration

### Environment Variables

Key environment variables in `.env`:

```env
# Anthropic Claude AI
ANTHROPIC_API_KEY=your-api-key-here
CLAUDE_MODEL=claude-3-5-sonnet-20241022

# ElevenLabs Voice Synthesis
ELEVENLABS_API_KEY=your-api-key-here
ELEVENLABS_VOICE_ID=21m00Tcm4TlvDq8ikWAM

# YouTube API
GOOGLE_CLIENT_ID=your-client-id
GOOGLE_CLIENT_SECRET=your-client-secret
GOOGLE_REFRESH_TOKEN=your-refresh-token

# Slack Notifications
SLACK_WEBHOOK_URL=your-webhook-url
```

### API Configuration

Detailed API settings in `config/api-config.json` including:
- Request timeouts
- Retry policies
- Model parameters
- Upload settings

## 🎬 Workflow Overview

### Main Workflow: `main-youtube-generator.json`

**Trigger:** Webhook endpoint accepting POST requests

**Process Flow:**
1. **Input Validation** - Validates topic and job parameters
2. **Script Generation** - Calls script generation subflow
3. **Audio Synthesis** - Generates voice narration with ElevenLabs
4. **Video Assembly** - Uses FFmpeg to create final video
5. **YouTube Upload** - Calls video publishing subflow
6. **Slack Notification** - Sends completion notification
7. **Response** - Returns video URL and job status

### Script Generation Subflow

**Purpose:** Creates engaging, structured scripts optimized for YouTube

**Features:**
- Target word count: 3,450 words (23 minutes)
- Scene breakdown with timestamps
- B-roll suggestions
- Quality validation
- Production complexity assessment

### Video Publishing Subflow

**Purpose:** Handles YouTube upload and metadata management

**Features:**
- Optimized title and description generation
- Category and tag assignment
- Privacy status control
- Upload progress monitoring
- Video verification

## 📊 Usage Examples

### Basic Request

```bash
curl -X POST http://your-n8n-instance/webhook/youtube-video-generator \
  -H "Content-Type: application/json" \
  -d '{
    "topic": "Artificial Intelligence in Healthcare",
    "videoTitle": "How AI is Revolutionizing Healthcare"
  }'
```

### Advanced Request

```bash
curl -X POST http://your-n8n-instance/webhook/youtube-video-generator \
  -H "Content-Type: application/json" \
  -d '{
    "topic": "Quantum Computing Explained",
    "videoTitle": "Quantum Computing for Beginners",
    "targetDuration": 1380,
    "targetWords": 3450,
    "voiceId": "21m00Tcm4TlvDq8ikWAM"
  }'
```

### Response Format

```json
{
  "success": true,
  "jobId": "job_1640995200000_abc123def",
  "videoUrl": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
  "message": "Video generation completed successfully"
}
```

## 🔍 API Requirements

### Anthropic Claude AI
- **API Key:** Required from Anthropic Console
- **Model:** claude-3-5-sonnet-20241022
- **Usage:** Script generation (3,450 words per video)
- **Cost:** ~$0.50 per video

### ElevenLabs
- **API Key:** Required from ElevenLabs Console
- **Voice:** Default Adam voice (ID: 21m00Tcm4TlvDq8ikWAM)
- **Usage:** Text-to-speech conversion
- **Cost:** ~$0.30 per 1,000 characters

### YouTube API
- **OAuth2 Credentials:** Required from Google Cloud Console
- **Scopes:** YouTube upload and partner access
- **Refresh Token:** For automated uploads
- **Cost:** Free (within YouTube API limits)

### Slack (Optional)
- **Webhook URL:** Incoming webhook for notifications
- **Usage:** Completion notifications
- **Cost:** Free

## 🛠️ Troubleshooting

### Common Issues

1. **FFmpeg Not Found**
   ```bash
   # Install FFmpeg
   # Windows: Download from ffmpeg.org
   # macOS: brew install ffmpeg
   # Linux: sudo apt install ffmpeg
   ```

2. **API Connection Failures**
   ```bash
   # Test all API connections
   python scripts/test-apis.py
   ```

3. **Permission Errors**
   ```bash
   # Ensure write permissions for temp directories
   chmod -R 755 temp/
   chmod -R 755 output/
   ```

4. **YouTube Upload Failures**
   - Verify OAuth2 credentials are valid
   - Check refresh token hasn't expired
   - Ensure account has upload permissions

### Debug Mode

Enable detailed logging by setting:
```env
LOG_LEVEL=DEBUG
```

Monitor execution logs in n8n interface and `api-test.log`.

## 📈 Performance Optimization

### Cost Optimization

1. **Claude Model Selection:** Use appropriate model for script complexity
2. **Voice Caching:** Cache frequently used voice segments
3. **Batch Processing:** Process multiple videos sequentially

### Speed Optimization

1. **Parallel Processing:** Enable concurrent job processing
2. **API Timeouts:** Optimize timeout settings
3. **File Cleanup:** Automatic temp file cleanup

### Quality Improvements

1. **Script Validation:** Built-in quality scoring
2. **Voice Selection:** Choose optimal voice for content type
3. **Metadata Optimization:** SEO-friendly titles and descriptions

## 🔒 Security Considerations

- **API Key Management:** Store keys securely in environment variables
- **Input Validation:** Sanitize all user inputs
- **Rate Limiting:** Implement appropriate API rate limits
- **Access Control:** Secure webhook endpoints
- **Data Privacy:** Remove sensitive data from logs

## 📝 Monitoring and Logging

### Logs Location
- Setup logs: `setup.log`
- API test logs: `api-test.log`
- n8n execution logs: n8n interface

### Key Metrics to Monitor
- Job success rate
- API response times
- Processing duration
- Error frequency
- Resource usage

## 🤝 Contributing

1. Fork the repository
2. Create feature branch
3. Make your changes
4. Test thoroughly
5. Submit pull request

## 📄 License

This project is licensed under the MIT License - see LICENSE file for details.

## 🆘 Support

For issues and questions:

1. Check the troubleshooting section
2. Review API test results
3. Consult n8n workflow execution logs
4. Create an issue in the repository

## 🔄 Version History

### v1.0.0 (Current)
- Basic MVP functionality
- Script generation with Claude
- Voice synthesis with ElevenLabs
- Video assembly with FFmpeg
- YouTube upload integration
- Slack notifications

---

**Note:** This is Phase 1 of the YouTube Video Generator system. Future phases will include advanced video editing, automated B-roll selection, thumbnail generation, and enhanced metadata optimization.