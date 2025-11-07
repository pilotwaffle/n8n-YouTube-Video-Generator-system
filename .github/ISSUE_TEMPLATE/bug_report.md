---
name: Bug Report
about: Create a report to help us improve
title: '[BUG] '
labels: 'bug'
assignees: ''

---

## 🐛 Bug Description
A clear and concise description of what the bug is.

## 🔄 Reproduction Steps
Detailed steps to reproduce the behavior:

1. Go to '...'
2. Click on '....'
3. Scroll down to '....'
4. See error

## 🎯 Expected Behavior
A clear and concise description of what you expected to happen.

## 📸 Screenshots
If applicable, add screenshots to help explain your problem.

## 🖥️ Environment Information
Please complete the following information:

### System Information
- **OS**: [e.g. Ubuntu 20.04, Windows 11, macOS 13.0]
- **Python Version**: [e.g. 3.9.0]
- **Node.js Version**: [e.g. 18.0.0]
- **FFmpeg Version**: [e.g. 4.4.0]

### Application Information
- **Version**: [e.g. 4.0.0]
- **Installation Method**: [e.g. Docker, pip, source]
- **Database**: [e.g. SQLite, PostgreSQL]
- **Redis**: [e.g. Yes/No]

### API Services (if applicable)
- **ElevenLabs**: [e.g. API Key configured, working]
- **OpenAI**: [e.g. API Key configured, working]
- **Google APIs**: [e.g. Credentials configured, working]

## 📋 Logs
Please provide relevant logs:

### Application Logs
```
Paste application logs here
```

### Error Logs
```
Paste error logs here
```

### Debug Information
```bash
# System information output
python scripts/system-info.py

# Configuration (remove sensitive data)
cat .env | grep -v "API_KEY\|PASSWORD\|SECRET"
```

## 🔍 Additional Context
Add any other context about the problem here.

## 💡 Possible Solution
If you have a solution or suggestion, please describe it here.

## 📊 Severity
- [ ] Critical - Blocks all functionality
- [ ] High - Major feature broken
- [ ] Medium - Feature partially broken
- [ ] Low - Minor issue or cosmetic

## ✅ Checklist
- [ ] I have searched existing issues for similar problems
- [ ] I have provided all relevant information
- [ ] I have included necessary logs
- [ ] I have checked that this is not a duplicate issue