# API Setup Guide

This guide helps you set up all the required API keys and services for the YouTube Video Generator system.

## 🚋 Required APIs

### 1. Anthropic Claude AI

1. Go to [Anthropic Console](https://console.anthropic.com/)
2. Sign up or log in
3. Navigate to API Keys
4. Create new API key
5. Copy the key (starts with `sk-ant-api03-`)

### 2. ElevenLabs Voice Synthesis

1. Go to [ElevenLabs](https://elevenlabs.io/)
2. Sign up for an account
3. Navigate to Profile → API Key
4. Copy your API key
5. (Optional) Clone your voice for custom voice synthesis

### 3. YouTube API

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create new project or select existing
3. Enable YouTube Data API v3
4. Create OAuth 2.0 credentials
5. Download JSON file with client ID and secret
6. Use the OAuth 2.0 Playground to get refresh token

### 4. Slack (Optional)

1. Create Slack workspace if you don't have one
2. Go to Apps → Manage Apps → Custom Integrations
3. Create "Incoming Webhooks"
4. Choose channel and copy webhook URL

## ⚙️ Configuration

1. Copy the example environment file:
   ```bash
   cp config/.env.example .env
   ```

2. Edit `.env` with your actual API keys:
   ```bash
   nano .env  # or use your preferred editor
   ```

3. Replace placeholder values with your real API keys

## 🔐 Security Best Practices

- Never commit your `.env` file to version control
- Use different API keys for development and production
- Regularly rotate your API keys
- Enable API key usage alerts
- Store keys securely using environment variables or secret management

## 📊 Monitoring Usage

Monitor your API usage to avoid unexpected charges:

- **Anthropic**: Check usage in Claude Console
- **ElevenLabs**: Monitor character usage in dashboard
- **YouTube API**: Check quota usage in Google Cloud Console
- **Slack**: Monitor message limits

## 🚀 Testing APIs

Run the test script to verify all APIs are working:

```bash
python scripts/test_api_connections.py
```

This will test each API connection and report any issues.