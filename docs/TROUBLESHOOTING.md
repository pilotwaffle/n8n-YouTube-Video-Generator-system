# 🆘 Troubleshooting Guide

<div align="center">

![Troubleshooting](https://img.shields.io/badge/Troubleshooting-Guide-red?style=for-the-badge&logo=wrench)
![Status](https://img.shields.io/badge/Status-Comprehensive-orange?style=for-the-badge)
![Level](https://img.shields.io/badge/Level-All_Levels-yellow?style=for-the-badge)

**Solutions to common issues and problems in the n8n YouTube Video Generator System**

</div>

---

## 📋 Table of Contents

- [🔧 Quick Diagnostics](#-quick-diagnostics)
- [🎙️ Voice Cloning Issues](#️-voice-cloning-issues)
- [🎬 Video Processing Problems](#-video-processing-problems)
- [📅 Content Calendar Issues](#-content-calendar-issues)
- [🤖 n8n Workflow Problems](#-n8n-workflow-problems)
- [📊 API and Connection Issues](#-api-and-connection-issues)
- [💾 Database and Storage Problems](#-database-and-storage-problems)
- [🔐 Authentication and Security Issues](#-authentication-and-security-issues)
- [⚡ Performance Issues](#-performance-issues)
- [🖥️ System and Environment Issues](#️-system-and-environment-issues)

---

## 🔧 Quick Diagnostics

### 🏥 System Health Check

Run this comprehensive diagnostic to identify issues:

```bash
# Run complete system check
python scripts/diagnostics.py

# Check individual components
python scripts/test-system-health.py
python scripts/check-dependencies.py
python scripts/validate-configuration.py
```

### 📊 Common Issue Categories

| Category | Common Issues | Quick Fix |
|----------|---------------|-----------|
| **Installation** | Dependencies missing | `pip install -r requirements.txt` |
| **Authentication** | API key errors | Verify `.env` configuration |
| **Performance** | Slow processing | Enable GPU acceleration |
| **Storage** | Disk space full | Clean temp files |
| **Network** | Connection timeouts | Check internet connection |

---

## 🎙️ Voice Cloning Issues

### 🔇 Problem: No Audio Output

#### Symptoms
- Voice generation completes but no audio file
- Empty or corrupted audio files
- Download links return 404 errors

#### Solutions

**Step 1: Check Audio Settings**
```bash
# Verify audio output directory
ls -la output/voice/

# Check permissions
chmod 755 output/voice/
```

**Step 2: Validate Voice Profile**
```bash
# Test voice profile
curl -X GET "http://localhost:8000/api/voice/profiles" \
  -H "Authorization: Bearer <token>"

# Verify profile exists and is active
```

**Step 3: Check API Keys**
```bash
# Test ElevenLabs API key
python scripts/test-api-keys.py --service elevenlabs

# Expected output: ✅ ElevenLabs API key valid
```

**Step 4: Verify Text Input**
```bash
# Check for empty or invalid text
echo "Welcome to our channel!" | python scripts/validate-text.py
```

### 🤖 Problem: Voice Sounds Robotic or Unnatural

#### Symptoms
- Voice lacks emotion or natural flow
- Pronunciation errors
- Inconsistent audio quality

#### Solutions

**Step 1: Improve Voice Profile**
```json
{
  "voice_characteristics": {
    "pace": "medium",
    "tone": "conversational",
    "clarity": "high"
  },
  "synthesis_settings": {
    "stability": 0.75,
    "similarity_boost": 0.85,
    "style": 0.5
  }
}
```

**Step 2: Use Quality Voice Samples**
```bash
# Record high-quality voice sample
# Requirements:
# - Sample rate: 44100 Hz
# - Bit depth: 16-bit
# - Format: WAV
# - Duration: 30-60 seconds
# - Content: Diverse sentences
```

**Step 3: Optimize Text Input**
```bash
# Natural Language Processing
python scripts/optimize-text.py --input "script.txt"

# Add punctuation and formatting
# Break long sentences
# Use phonetic spelling for difficult words
```

### ⏱️ Problem: Slow Voice Generation

#### Symptoms
- Voice generation takes >5 minutes
- Queue processing is slow
- Frequent timeouts

#### Solutions

**Step 1: Check Internet Connection**
```bash
# Test connection to ElevenLabs
ping api.elevenlabs.io

# Check bandwidth
python scripts/test-bandwidth.py
```

**Step 2: Optimize API Usage**
```bash
# Reduce text length
python scripts/split-long-text.py --input "long_script.txt"

# Batch smaller requests
curl -X POST "http://localhost:8000/api/voice/batch" \
  -H "Authorization: Bearer <token>" \
  -d '{"batch_size": 3}'
```

**Step 3: Check API Limits**
```bash
# Verify ElevenLabs quota
curl -X GET "https://api.elevenlabs.io/v1/user/subscription" \
  -H "xi-api-key: YOUR_API_KEY"
```

---

## 🎬 Video Processing Problems

### 🎥 Problem: Video Fails to Process

#### Symptoms
- Processing starts but never completes
- "Processing failed" error messages
- Corrupted output files

#### Solutions

**Step 1: Verify Input Video**
```bash
# Check video file integrity
ffmpeg -i input_video.mp4

# Validate supported format
python scripts/validate-video.py --input "input_video.mp4"
```

**Step 2: Check System Resources**
```bash
# Monitor system resources
htop
df -h

# Check FFmpeg installation
ffmpeg -version
```

**Step 3: Reduce Processing Load**
```bash
# Lower quality settings
export QUALITY_PRESET=medium
export MAX_VIDEO_DURATION=600

# Use GPU acceleration
export GPU_ACCELERATION=true
```

### 🎨 Problem: Poor Video Quality Output

#### Symptoms
- Low resolution output
- Compression artifacts
- Color issues

#### Solutions

**Step 1: Check Template Settings**
```json
{
  "video_settings": {
    "resolution": "1920x1080",
    "frame_rate": 30,
    "bitrate": "8000k",
    "codec": "h264"
  }
}
```

**Step 2: Optimize Effects Pipeline**
```bash
# Remove heavy effects
python scripts/optimize-effects.py --template "professional_tutorial"

# Test individual effects
python scripts/test-effect.py --effect "color_grading"
```

**Step 3: Enable GPU Processing**
```bash
# Check CUDA availability
nvidia-smi

# Configure GPU processing
export CUDA_DEVICE=0
export FFMPEG_GPU=true
```

### 💾 Problem: Out of Storage Space

#### Symptoms
- Processing fails with disk space errors
- System slows down during processing
- Temporary files not cleaned up

#### Solutions

**Step 1: Clean Temporary Files**
```bash
# Remove temporary files
python scripts/cleanup-temp.py

# Clear old processed videos
find output/ -name "*.mp4" -mtime +7 -delete
```

**Step 2: Configure Storage Paths**
```bash
# Update storage locations in .env
TEMP_DIR=/mnt/fast_storage/temp
OUTPUT_DIR=/mnt/large_storage/output
```

**Step 3: Implement Automatic Cleanup**
```bash
# Set up cron job for cleanup
0 2 * * * /path/to/python /path/to/cleanup-temp.py

# Configure retention policies
export CLEANUP_INTERVAL=3600
export MAX_FILE_AGE=7  # days
```

---

## 📅 Content Calendar Issues

### 📅 Problem: Google Calendar Sync Fails

#### Symptoms
- Calendar integration not working
- Sync errors in logs
- Events not created/updated

#### Solutions

**Step 1: Verify Google Credentials**
```bash
# Check credentials file
ls -la config/google-credentials.json

# Test Google Calendar API
python scripts/test-google-api.py --service calendar
```

**Step 2: Reauthorize Google Account**
```bash
# Clear existing tokens
rm -f config/token.json

# Reauthorize application
python scripts/authorize-google.py
```

**Step 3: Check Calendar Permissions**
```bash
# Verify calendar ID
python scripts/list-calendars.py

# Check calendar permissions
python scripts/test-calendar-permissions.py --calendar_id "primary"
```

### ⏰ Problem: Scheduling Conflicts

#### Symptoms
- Multiple videos scheduled at same time
- Calendar shows overlapping events
- Publishing delays

#### Solutions

**Step 1: Check Scheduling Logic**
```bash
# Review scheduling algorithm
python scripts/debug-scheduling.py

# Validate time zone settings
python scripts/check-timezone.py
```

**Step 2: Configure Conflict Resolution**
```json
{
  "conflict_resolution": {
    "auto_reschedule": true,
    "buffer_minutes": 30,
    "priority_strategy": "high_first"
  }
}
```

**Step 3: Manual Conflict Resolution**
```bash
# List scheduled content
curl -X GET "http://localhost:8000/api/calendar/scheduled" \
  -H "Authorization: Bearer <token>"

# Reschedule conflicting items
curl -X PUT "http://localhost:8000/api/calendar/reschedule/{schedule_id}" \
  -H "Authorization: Bearer <token>"
```

---

## 🤖 n8n Workflow Problems

### ⚙️ Problem: n8n Workflows Not Starting

#### Symptoms
- Workflows don't trigger
- n8n interface not accessible
- Connection errors

#### Solutions

**Step 1: Check n8n Service**
```bash
# Check if n8n is running
ps aux | grep n8n

# Restart n8n service
pm2 restart n8n

# Check n8n logs
pm2 logs n8n
```

**Step 2: Verify n8n Configuration**
```bash
# Check n8n settings
cat .env | grep N8N_

# Test n8n connection
curl http://localhost:5678/healthz
```

**Step 3: Validate Workflow Files**
```bash
# Check workflow syntax
python scripts/validate-workflows.py

# Test workflow manually
n8n execute --file workflows/voice-generation.json
```

### 🔗 Problem: Workflow Integration Issues

#### Symptoms
- Workflows can't access system APIs
- Authentication failures
- Data not passing between steps

#### Solutions

**Step 1: Check API Credentials**
```bash
# Verify API credentials in n8n
python scripts/export-n8n-credentials.py

# Test API endpoints from n8n
curl -X POST "http://localhost:8000/api/health"
```

**Step 2: Update Workflow Configuration**
```json
{
  "nodes": [
    {
      "name": "HTTP Request",
      "type": "n8n-nodes-base.httpRequest",
      "parameters": {
        "url": "http://localhost:8000/api/voice/clone",
        "authentication": "genericCredentialType",
        "genericAuthType": "httpHeaderAuth"
      }
    }
  ]
}
```

**Step 3: Debug Data Flow**
```bash
# Enable debug logging
export N8N_LOG_LEVEL=debug

# Execute workflow with debug
n8n execute --id workflow_id --debug
```

---

## 📊 API and Connection Issues

### 🌐 Problem: API Connection Failures

#### Symptoms
- API endpoints return connection errors
- Timeouts on API requests
- Authentication failures

#### Solutions

**Step 1: Check API Service Status**
```bash
# Test local API
curl http://localhost:8000/api/health

# Check external services
curl -I https://api.elevenlabs.io/v1
curl -I https://www.googleapis.com
```

**Step 2: Verify Network Connectivity**
```bash
# Test DNS resolution
nslookup api.elevenlabs.io

# Test internet connection
ping 8.8.8.8
python scripts/test-connectivity.py
```

**Step 3: Check Firewall/Proxy Settings**
```bash
# Check firewall rules
sudo ufw status

# Test proxy settings (if applicable)
export HTTP_PROXY=http://proxy.example.com:8080
export HTTPS_PROXY=http://proxy.example.com:8080
```

### 🔑 Problem: API Key Authentication Issues

#### Symptoms
- 401 Unauthorized errors
- Invalid API key messages
- Rate limiting errors

#### Solutions

**Step 1: Verify API Key Format**
```bash
# Check API key format
python scripts/validate-api-keys.py

# Test each service individually
python scripts/test-api-keys.py --service elevenlabs
python scripts/test-api-keys.py --service openai
python scripts/test-api-keys.py --service google
```

**Step 2: Check API Key Permissions**
```bash
# Verify ElevenLabs permissions
curl -X GET "https://api.elevenlabs.io/v1/user" \
  -H "xi-api-key: YOUR_API_KEY"

# Check Google API quota
gcloud auth application-default print-access-token
```

**Step 3: Refresh API Keys**
```bash
# Generate new API keys if needed
# Update .env file with new keys
python scripts/update-api-keys.py

# Restart services
pm2 restart all
```

---

## 💾 Database and Storage Problems

### 🗄️ Problem: Database Connection Issues

#### Symptoms
- Database connection errors
- Lost data or corrupted entries
- Slow database queries

#### Solutions

**Step 1: Check Database Service**
```bash
# Test SQLite database
python scripts/test-database.py

# Check database file integrity
sqlite3 youtube_generator.db "PRAGMA integrity_check;"
```

**Step 2: Verify Redis Connection**
```bash
# Test Redis connection
redis-cli ping

# Check Redis status
systemctl status redis
```

**Step 3: Repair Database**
```bash
# Backup current database
cp youtube_generator.db youtube_generator.db.backup

# Create new database
python scripts/init_database.py --force

# Restore critical data (if needed)
python scripts/restore-database.py --backup youtube_generator.db.backup
```

### 💾 Problem: Insufficient Storage

#### Symptoms
- Disk space warnings
- Failed uploads/processing
- System slowdown

#### Solutions

**Step 1: Check Disk Usage**
```bash
# Analyze disk usage
df -h
du -sh /path/to/project

# Find large files
find . -type f -size +100M -exec ls -lh {} \;
```

**Step 2: Clean Up Storage**
```bash
# Remove temporary files
python scripts/cleanup-temp.py

# Compress old files
python scripts/compress-old-files.py

# Archive completed projects
python scripts/archive-projects.py
```

**Step 3: Optimize Storage Settings**
```bash
# Update storage paths in .env
TEMP_DIR=/tmp/youtube_generator
OUTPUT_DIR=/var/lib/youtube_generator/output
BACKUP_DIR=/var/lib/youtube_generator/backups
```

---

## 🔐 Authentication and Security Issues

### 🔑 Problem: Login Failures

#### Symptoms
- Cannot login to dashboard
- JWT token errors
- Session timeout issues

#### Solutions

**Step 1: Check Authentication Service**
```bash
# Test login endpoint
curl -X POST "http://localhost:8000/api/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "your_password"}'
```

**Step 2: Verify User Configuration**
```bash
# Check user database
sqlite3 youtube_generator.db "SELECT * FROM users;"

# Reset admin password
python scripts/reset-admin-password.py
```

**Step 3: Check JWT Configuration**
```bash
# Verify JWT secret
cat .env | grep JWT_SECRET

# Generate new JWT secret
python scripts/generate-jwt-secret.py
```

### 🛡️ Problem: Permission Issues

#### Symptoms
- Access denied errors
- File permission failures
- Service start failures

#### Solutions

**Step 1: Check File Permissions**
```bash
# Fix file permissions
chmod -R 755 /path/to/project
chown -R $USER:$USER /path/to/project

# Check specific permissions
ls -la logs/
ls -la output/
```

**Step 2: Verify Service Permissions**
```bash
# Check user running services
ps aux | grep python
ps aux | grep n8n

# Fix service user permissions
sudo usermod -a -G $USER www-data
```

---

## ⚡ Performance Issues

### 🐌 Problem: Slow System Response

#### Symptoms
- API responses take >10 seconds
- UI is slow and unresponsive
- Processing queues back up

#### Solutions

**Step 1: Monitor System Resources**
```bash
# Check CPU usage
top
htop

# Check memory usage
free -h
python scripts/memory-monitor.py

# Check disk I/O
iotop
```

**Step 2: Optimize Configuration**
```bash
# Increase worker processes
export WORKER_PROCESSES=4

# Enable caching
export REDIS_CACHE_TTL=3600

# Optimize database
python scripts/optimize-database.py
```

**Step 3: Enable Performance Features**
```bash
# Enable GPU acceleration
export GPU_ACCELERATION=true

# Use Redis caching
export USE_REDIS_CACHE=true

# Optimize batch processing
export BATCH_SIZE=5
```

### 🔄 Problem: High CPU Usage

#### Symptoms
- CPU usage consistently >90%
- System overheating
- Fan running constantly

#### Solutions

**Step 1: Identify Resource-Hungry Processes**
```bash
# Find CPU-intensive processes
ps aux --sort=-%cpu | head

# Monitor specific processes
top -p $(pgrep -f "python")
```

**Step 2: Optimize Processing**
```bash
# Limit concurrent processes
export MAX_CONCURRENT_VIDEOS=3

# Reduce quality settings temporarily
export QUALITY_PRESET=medium

# Enable GPU for video processing
export FFMPEG_GPU=true
```

---

## 🖥️ System and Environment Issues

### 💻 Problem: Python Environment Issues

#### Symptoms
- Import errors
- Module not found
- Version conflicts

#### Solutions

**Step 1: Check Python Environment**
```bash
# Verify Python version
python --version
python -m pip list

# Check virtual environment
which python
echo $VIRTUAL_ENV
```

**Step 2: Fix Dependencies**
```bash
# Reinstall dependencies
pip uninstall -r requirements.txt -y
pip install -r requirements.txt

# Fix specific module issues
pip install --upgrade moviepy
pip install --upgrade opencv-python
```

**Step 3: Recreate Virtual Environment**
```bash
# Create new virtual environment
python -m venv venv_new
source venv_new/bin/activate

# Install requirements
pip install -r requirements.txt
pip install -r requirements-phase4.txt
```

### 🐧 Problem: OS-Specific Issues

#### Windows Issues

**Symptom**: Path errors, permission issues
```powershell
# Use PowerShell with admin privileges
# Update PATH environment variable
# Install Visual Studio Build Tools
```

**Solution**:
```powershell
# Install missing dependencies
pip install pywin32

# Fix Windows-specific path issues
python scripts/fix-windows-paths.py
```

#### macOS Issues

**Symptom**: Permission denied, Homebrew issues
```bash
# Fix macOS permissions
sudo chown -R $(whoami) /usr/local/

# Install missing tools
brew install ffmpeg
brew install redis
```

#### Linux Issues

**Symptom**: Missing system libraries
```bash
# Ubuntu/Debian
sudo apt update
sudo apt install python3-dev build-essential

# CentOS/RHEL
sudo yum install python3-devel gcc
```

---

## 🆘 Emergency Procedures

### 🚨 System Recovery

#### Complete System Reset
```bash
# Backup current data
python scripts/emergency-backup.py

# Reset to defaults
python scripts/factory-reset.py

# Restore from backup
python scripts/emergency-restore.py --backup backup_file.tar.gz
```

#### Service Recovery
```bash
# Restart all services
pm2 restart all

# Check service status
pm2 status

# View service logs
pm2 logs --lines 100
```

### 📞 Getting Professional Help

#### When to Contact Support

1. **Critical System Failures**
   - Complete system downtime
   - Data loss or corruption
   - Security breaches

2. **Persistent Issues**
   - Problems not solved by troubleshooting
   - Recurring errors
   - Performance degradation

3. **Custom Integration Needs**
   - Special workflow requirements
   - Third-party service integration
   - Custom feature development

#### Support Channels

```bash
# Generate support ticket information
python scripts/generate-support-ticket.py

# Export system logs for support
python scripts/export-logs.py --days 7

# Create system report
python scripts/system-report.py
```

### 📋 Prevention Checklist

#### Daily Maintenance
- [ ] Check system health
- [ ] Monitor disk space
- [ ] Review error logs
- [ ] Verify backups

#### Weekly Maintenance
- [ ] Clean temporary files
- [ ] Update dependencies
- [ ] Review performance metrics
- [ ] Test critical workflows

#### Monthly Maintenance
- [ ] Full system backup
- [ ] Security audit
- [ ] Performance optimization
- [ ] Update documentation

---

## 📚 Additional Resources

### 📖 Documentation

- **[Installation Guide](INSTALLATION.md)** - Setup and configuration
- **[API Documentation](API_DOCUMENTATION.md)** - Complete API reference
- **[User Guide](USER_GUIDE.md)** - Step-by-step usage

### 🛠️ Diagnostic Tools

```bash
# Run all diagnostics
python scripts/full-system-check.py

# Generate system report
python scripts/system-report.py --output report.html

# Monitor system performance
python scripts/performance-monitor.py
```

### 🌐 Community Support

- **GitHub Issues**: Report bugs and request features
- **Discord Community**: Real-time help and discussion
- **Stack Overflow**: Tag questions with `n8n-youtube-generator`
- **Reddit**: r/youtubegenerator for community support

---

*Troubleshooting Guide Version: 4.0.0 | Last Updated: November 2024*