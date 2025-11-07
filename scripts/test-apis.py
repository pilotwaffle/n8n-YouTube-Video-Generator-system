#!/usr/bin/env python3
"""
API Connection Testing Script for YouTube Video Generator

This script tests all API connections required for the YouTube Video Generator system:
- Anthropic Claude AI
- ElevenLabs Voice Synthesis
- YouTube API
- Slack Notifications
- FFmpeg functionality
"""

import os
import sys
import json
import time
import logging
import requests
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime
from dataclasses import dataclass
from dotenv import load_dotenv

try:
    import anthropic
    import google.oauth2.credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaIoBaseDownload, MediaIoBaseUpload
    import ffmpeg
except ImportError as e:
    print(f"Missing required package: {e}")
    print("Please run: python scripts/setup-environment.py")
    sys.exit(1)


@dataclass
class APITestResult:
    """Result of an API test."""
    name: str
    success: bool
    message: str
    response_time: float
    details: Optional[Dict[str, Any]] = None


class APITester:
    """Tests all required API connections for the YouTube Video Generator."""

    def __init__(self, project_root: str):
        self.project_root = Path(project_root).absolute()
        self.env_path = self.project_root / ".env"

        # Load environment variables
        if not self.env_path.exists():
            raise FileNotFoundError(f".env file not found at {self.env_path}")

        load_dotenv(self.env_path)

        # Setup logging
        self.setup_logging()

        # Test results storage
        self.test_results: List[APITestResult] = []

    def setup_logging(self) -> None:
        """Configure logging for the API testing process."""
        log_format = '%(asctime)s - %(levelname)s - %(message)s'
        logging.basicConfig(
            level=logging.INFO,
            format=log_format,
            handlers=[
                logging.StreamHandler(sys.stdout),
                logging.FileHandler('api-test.log', mode='w')
            ]
        )
        self.logger = logging.getLogger(__name__)

    def measure_response_time(self, func) -> Tuple[Any, float]:
        """Measure the response time of a function call."""
        start_time = time.time()
        try:
            result = func()
            end_time = time.time()
            return result, end_time - start_time
        except Exception as e:
            end_time = time.time()
            raise e

    def test_anthropic_api(self) -> APITestResult:
        """Test Anthropic Claude API connection."""
        self.logger.info("Testing Anthropic Claude API...")

        api_key = os.getenv("ANTHROPIC_API_KEY")
        model = os.getenv("CLAUDE_MODEL", "claude-3-5-sonnet-20241022")

        if not api_key:
            return APITestResult(
                name="Anthropic Claude API",
                success=False,
                message="ANTHROPIC_API_KEY not found in environment",
                response_time=0.0
            )

        try:
            client = anthropic.Anthropic(api_key=api_key)

            def make_request():
                return client.messages.create(
                    model=model,
                    max_tokens=100,
                    temperature=0.7,
                    messages=[
                        {
                            "role": "user",
                            "content": "Respond with 'API test successful' if you receive this message."
                        }
                    ]
                )

            response, response_time = self.measure_response_time(make_request)

            # Verify response
            if response.content[0].text.strip() == "API test successful":
                return APITestResult(
                    name="Anthropic Claude API",
                    success=True,
                    message="API connection successful",
                    response_time=response_time,
                    details={
                        "model": model,
                        "response_length": len(response.content[0].text),
                        "usage": {
                            "input_tokens": response.usage.input_tokens,
                            "output_tokens": response.usage.output_tokens
                        }
                    }
                )
            else:
                return APITestResult(
                    name="Anthropic Claude API",
                    success=False,
                    message="Unexpected response from API",
                    response_time=response_time,
                    details={"response": response.content[0].text[:100]}
                )

        except Exception as e:
            return APITestResult(
                name="Anthropic Claude API",
                success=False,
                message=f"API connection failed: {str(e)}",
                response_time=0.0
            )

    def test_elevenlabs_api(self) -> APITestResult:
        """Test ElevenLabs API connection."""
        self.logger.info("Testing ElevenLabs API...")

        api_key = os.getenv("ELEVENLABS_API_KEY")
        voice_id = os.getenv("ELEVENLABS_VOICE_ID", "21m00Tcm4TlvDq8ikWAM")

        if not api_key:
            return APITestResult(
                name="ElevenLabs API",
                success=False,
                message="ELEVENLABS_API_KEY not found in environment",
                response_time=0.0
            )

        try:
            headers = {
                "xi-api-key": api_key,
                "Content-Type": "application/json"
            }

            def make_request():
                return requests.get(
                    f"https://api.elevenlabs.io/v1/voices/{voice_id}",
                    headers=headers,
                    timeout=30
                )

            response, response_time = self.measure_response_time(make_request)

            if response.status_code == 200:
                voice_data = response.json()
                return APITestResult(
                    name="ElevenLabs API",
                    success=True,
                    message="API connection successful",
                    response_time=response_time,
                    details={
                        "voice_id": voice_id,
                        "voice_name": voice_data.get("name", "Unknown"),
                        "category": voice_data.get("category", "Unknown")
                    }
                )
            else:
                return APITestResult(
                    name="ElevenLabs API",
                    success=False,
                    message=f"HTTP {response.status_code}: {response.text}",
                    response_time=response_time
                )

        except Exception as e:
            return APITestResult(
                name="ElevenLabs API",
                success=False,
                message=f"API connection failed: {str(e)}",
                response_time=0.0
            )

    def test_youtube_api_credentials(self) -> APITestResult:
        """Test YouTube API credentials."""
        self.logger.info("Testing YouTube API credentials...")

        client_id = os.getenv("GOOGLE_CLIENT_ID")
        client_secret = os.getenv("GOOGLE_CLIENT_SECRET")
        refresh_token = os.getenv("GOOGLE_REFRESH_TOKEN")

        if not all([client_id, client_secret, refresh_token]):
            return APITestResult(
                name="YouTube API",
                success=False,
                message="YouTube API credentials not found in environment",
                response_time=0.0
            )

        try:
            # Test by creating a YouTube service object
            def make_request():
                credentials = google.oauth2.credentials.Credentials(
                    token=None,
                    refresh_token=refresh_token,
                    token_uri="https://oauth2.googleapis.com/token",
                    client_id=client_id,
                    client_secret=client_secret,
                    scopes=[
                        "https://www.googleapis.com/auth/youtube.upload",
                        "https://www.googleapis.com/auth/youtubepartner"
                    ]
                )

                return build("youtube", "v3", credentials=credentials)

            youtube_service, response_time = self.measure_response_time(make_request)

            # Test API call to get channel info
            try:
                def channel_request():
                    return youtube_service.channels().list(
                        part="snippet",
                        mine=True
                    ).execute()

                channel_response, channel_time = self.measure_response_time(channel_request)

                if "items" in channel_response and len(channel_response["items"]) > 0:
                    channel_name = channel_response["items"][0]["snippet"]["title"]
                    return APITestResult(
                        name="YouTube API",
                        success=True,
                        message="API connection successful",
                        response_time=response_time + channel_time,
                        details={
                            "channel_name": channel_name,
                            "channel_id": channel_response["items"][0]["id"]
                        }
                    )
                else:
                    return APITestResult(
                        name="YouTube API",
                        success=False,
                        message="No channel found for the authenticated user",
                        response_time=response_time + channel_time
                    )

            except Exception as e:
                return APITestResult(
                    name="YouTube API",
                    success=False,
                    message=f"YouTube API call failed: {str(e)}",
                    response_time=response_time
                )

        except Exception as e:
            return APITestResult(
                name="YouTube API",
                success=False,
                message=f"YouTube API setup failed: {str(e)}",
                response_time=0.0
            )

    def test_slack_webhook(self) -> APITestResult:
        """Test Slack webhook connection."""
        self.logger.info("Testing Slack webhook...")

        webhook_url = os.getenv("SLACK_WEBHOOK_URL")

        if not webhook_url:
            return APITestResult(
                name="Slack Webhook",
                success=False,
                message="SLACK_WEBHOOK_URL not found in environment",
                response_time=0.0
            )

        try:
            test_payload = {
                "text": "🧪 YouTube Video Generator API Test",
                "attachments": [
                    {
                        "color": "good",
                        "fields": [
                            {
                                "title": "Test Message",
                                "value": "This is a test message from the YouTube Video Generator API testing script."
                            },
                            {
                                "title": "Timestamp",
                                "value": datetime.now().isoformat()
                            }
                        ]
                    }
                ]
            }

            def make_request():
                return requests.post(
                    webhook_url,
                    json=test_payload,
                    timeout=30
                )

            response, response_time = self.measure_response_time(make_request)

            if response.status_code == 200:
                return APITestResult(
                    name="Slack Webhook",
                    success=True,
                    message="Webhook connection successful",
                    response_time=response_time,
                    details={"response_text": response.text}
                )
            else:
                return APITestResult(
                    name="Slack Webhook",
                    success=False,
                    message=f"HTTP {response.status_code}: {response.text}",
                    response_time=response_time
                )

        except Exception as e:
            return APITestResult(
                name="Slack Webhook",
                success=False,
                message=f"Slack webhook failed: {str(e)}",
                response_time=0.0
            )

    def test_ffmpeg_functionality(self) -> APITestResult:
        """Test FFmpeg installation and basic functionality."""
        self.logger.info("Testing FFmpeg functionality...")

        try:
            # Test FFmpeg version
            def version_check():
                probe = ffmpeg.probe("version")
                return probe

            # Create a simple test audio file
            temp_dir = self.project_root / "temp" / "test"
            temp_dir.mkdir(exist_ok=True)

            test_audio_path = temp_dir / "test_audio.wav"

            # Generate a 1-second test tone
            def create_test_audio():
                (
                    ffmpeg
                    .input('anullsrc=r=44100:cl=mono', f='lavfi')
                    .output(str(test_audio_path), duration=1)
                    .overwrite_output()
                    .run(capture_stdout=True, capture_stderr=True)
                )

            try:
                _, response_time = self.measure_response_time(create_test_audio)

                if test_audio_path.exists():
                    # Verify the file was created and has content
                    file_size = test_audio_path.stat().st_size

                    # Clean up
                    test_audio_path.unlink()

                    return APITestResult(
                        name="FFmpeg",
                        success=True,
                        message="FFmpeg functionality test successful",
                        response_time=response_time,
                        details={
                            "test_file_size": file_size,
                            "test_duration": "1 second"
                        }
                    )
                else:
                    return APITestResult(
                        name="FFmpeg",
                        success=False,
                        message="FFmpeg did not create test audio file",
                        response_time=response_time
                    )

            except ffmpeg.Error as e:
                return APITestResult(
                    name="FFmpeg",
                    success=False,
                    message=f"FFmpeg error: {e.stderr.decode() if e.stderr else 'Unknown error'}",
                    response_time=response_time
                )

        except Exception as e:
            return APITestResult(
                name="FFmpeg",
                success=False,
                message=f"FFmpeg test failed: {str(e)}",
                response_time=0.0
            )

    def test_file_permissions(self) -> APITestResult:
        """Test file system permissions for required directories."""
        self.logger.info("Testing file system permissions...")

        try:
            test_dirs = [
                "temp/audio",
                "temp/video",
                "temp/assets",
                "output"
            ]

            permissions_ok = True
            details = {}

            for dir_path in test_dirs:
                full_path = self.project_root / dir_path
                full_path.mkdir(parents=True, exist_ok=True)

                # Test write permission
                test_file = full_path / ".permission_test"
                try:
                    test_file.write_text("test")
                    test_file.unlink()
                    details[dir_path] = "OK"
                except Exception as e:
                    details[dir_path] = f"FAILED: {e}"
                    permissions_ok = False

            return APITestResult(
                name="File Permissions",
                success=permissions_ok,
                message="File permissions test completed" if permissions_ok else "Some directory permissions failed",
                response_time=0.0,
                details=details
            )

        except Exception as e:
            return APITestResult(
                name="File Permissions",
                success=False,
                message=f"File permissions test failed: {str(e)}",
                response_time=0.0
            )

    def run_all_tests(self) -> Dict[str, APITestResult]:
        """Run all API tests and return results."""
        self.logger.info("Starting comprehensive API testing...")

        tests = [
            self.test_anthropic_api,
            self.test_elevenlabs_api,
            self.test_youtube_api_credentials,
            self.test_slack_webhook,
            self.test_ffmpeg_functionality,
            self.test_file_permissions
        ]

        results = {}

        for test_func in tests:
            try:
                result = test_func()
                results[result.name] = result
                self.test_results.append(result)

                status = "✓ PASS" if result.success else "✗ FAIL"
                self.logger.info(f"{status} {result.name}: {result.message}")

                if result.details:
                    self.logger.debug(f"Details: {json.dumps(result.details, indent=2)}")

            except Exception as e:
                self.logger.error(f"Test {test_func.__name__} failed with exception: {e}")
                results[test_func.__name__] = APITestResult(
                    name=test_func.__name__,
                    success=False,
                    message=f"Test failed with exception: {str(e)}",
                    response_time=0.0
                )

        return results

    def generate_report(self) -> str:
        """Generate a comprehensive test report."""
        total_tests = len(self.test_results)
        passed_tests = sum(1 for result in self.test_results if result.success)
        failed_tests = total_tests - passed_tests

        report = f"""
# API Connection Test Report
Generated: {datetime.now().isoformat()}

## Summary
- Total Tests: {total_tests}
- Passed: {passed_tests}
- Failed: {failed_tests}
- Success Rate: {(passed_tests/total_tests)*100:.1f}%

## Test Results

"""

        for result in self.test_results:
            status_icon = "✅" if result.success else "❌"
            report += f"### {status_icon} {result.name}\n"
            report += f"**Status**: {'PASS' if result.success else 'FAIL'}\n"
            report += f"**Message**: {result.message}\n"
            report += f"**Response Time**: {result.response_time:.3f}s\n"

            if result.details:
                report += f"**Details**:\n```json\n{json.dumps(result.details, indent=2)}\n```\n"

            report += "\n---\n\n"

        if failed_tests > 0:
            report += """
## Troubleshooting Failed Tests

1. **Anthropic Claude API**:
   - Verify API key is correct
   - Check if you have sufficient credits
   - Ensure model name is correct

2. **ElevenLabs API**:
   - Verify API key is correct
   - Check if voice ID exists
   - Ensure account has sufficient character credits

3. **YouTube API**:
   - Verify OAuth credentials
   - Check if refresh token is valid
   - Ensure proper API scopes are granted

4. **Slack Webhook**:
   - Verify webhook URL is correct
   - Check if webhook is still active
   - Test webhook manually

5. **FFmpeg**:
   - Ensure FFmpeg is installed and in PATH
   - Test FFmpeg manually: `ffmpeg -version`

6. **File Permissions**:
   - Ensure script has write access to directories
   - Check if directories exist and are writable

"""

        return report

    def save_report(self, report: str) -> None:
        """Save the test report to a file."""
        report_path = self.project_root / "api-test-report.md"
        report_path.write_text(report)
        self.logger.info(f"Test report saved to: {report_path}")


def main():
    """Main entry point for the API testing script."""
    if len(sys.argv) > 1:
        project_root = sys.argv[1]
    else:
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    try:
        tester = APITester(project_root)
        results = tester.run_all_tests()

        # Generate and save report
        report = tester.generate_report()
        tester.save_report(report)

        # Print summary
        print("\n" + "="*60)
        print("API TESTING SUMMARY")
        print("="*60)

        for result in tester.test_results:
            status = "✓ PASS" if result.success else "✗ FAIL"
            print(f"{status} {result.name}: {result.message}")

        print(f"\nDetailed report saved to: {project_root}/api-test-report.md")

        # Exit with error code if any tests failed
        failed_tests = any(not result.success for result in tester.test_results)
        sys.exit(1 if failed_tests else 0)

    except Exception as e:
        print(f"API testing failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()