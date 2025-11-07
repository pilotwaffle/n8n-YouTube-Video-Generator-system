#!/usr/bin/env python3
"""
Environment Validation Script (Fixed Version)

This script validates the environment for the YouTube Video Generator system,
without unicode characters that cause encoding issues on Windows.
"""

import os
import sys
import json
import logging
import subprocess
from pathlib import Path
from typing import Dict, Tuple

def setup_logging():
    """Configure logging with proper encoding for Windows."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler('validation.log', mode='w')
        ]
    )
    return logging.getLogger(__name__)

def validate_python_version(logger) -> bool:
    """Validate that Python 3.11+ is installed."""
    python_version = sys.version_info
    required_python_version = (3, 11)

    logger.info(f"Python version detected: {python_version}")

    if python_version < required_python_version:
        logger.error(
            f"Python {required_python_version[0]}.{required_python_version[1]}+ "
            f"is required. Found {python_version[0]}.{python_version[1]}"
        )
        return False

    logger.info("Python version validation passed")
    return True

def validate_directories(project_root: str, logger) -> bool:
    """Validate required directories exist."""
    required_dirs = [
        "n8n-workflows",
        "config",
        "scripts",
        "temp/audio",
        "temp/video",
        "temp/assets",
        "temp/logs",
        "docs",
        "output"
    ]

    logger.info("Validating directory structure...")

    all_exist = True
    for dir_path in required_dirs:
        full_path = Path(project_root) / dir_path
        if full_path.exists() and full_path.is_dir():
            logger.info(f"Directory exists: {dir_path}")
        else:
            logger.error(f"Directory missing: {dir_path}")
            all_exist = False

    return all_exist

def validate_env_file(project_root: str, logger) -> bool:
    """Validate .env file structure."""
    env_path = Path(project_root) / ".env"

    if not env_path.exists():
        logger.error(".env file not found")
        return False

    logger.info("Validating .env file structure...")

    # Check for required environment variables (without validating actual values)
    required_vars = [
        "ANTHROPIC_API_KEY",
        "GOOGLE_API_KEY",
        "GOOGLE_CHANNEL_ID",
        "YOUTUBE_API_KEY",
        "ELEVENLABS_API_KEY"
    ]

    try:
        with open(env_path, 'r') as f:
            content = f.read()

        missing_vars = []
        for var in required_vars:
            if var not in content:
                missing_vars.append(var)

        if missing_vars:
            logger.warning(f"Missing environment variables: {', '.join(missing_vars)}")
            # Don't fail for missing API keys since they might be added later
            return True
        else:
            logger.info("All required environment variables found in .env file")
            return True

    except Exception as e:
        logger.error(f"Error reading .env file: {e}")
        return False

def validate_ffmpeg(logger) -> bool:
    """Check FFmpeg availability."""
    logger.info("Checking FFmpeg installation...")

    try:
        result = subprocess.run(['ffmpeg', '-version'],
                              capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            logger.info("FFmpeg is installed and accessible")
            return True
        else:
            logger.warning("FFmpeg found but returned an error")
            return False
    except FileNotFoundError:
        logger.warning("FFmpeg not found. Please install FFmpeg and ensure it's in your PATH")
        return False
    except subprocess.TimeoutExpired:
        logger.warning("FFmpeg check timed out")
        return False
    except Exception as e:
        logger.warning(f"FFmpeg check failed: {e}")
        return False

def validate_dependencies(logger) -> bool:
    """Validate Python dependencies are installed."""
    logger.info("Validating Python dependencies...")

    required_packages = [
        "requests",
        "python-dotenv",
        "anthropic",
        "google-api-python-client",
        "google-auth-httplib2",
        "google-auth-oauthlib",
        "ffmpeg-python",
        "pillow",
        "pydantic"
    ]

    missing_packages = []

    for package in required_packages:
        try:
            if package == "python-dotenv":
                import dotenv
            elif package == "ffmpeg-python":
                import ffmpeg
            elif package == "google-api-python-client":
                from googleapiclient import discovery
            elif package == "google-auth-httplib2":
                import google.auth.transport
            elif package == "google-auth-oauthlib":
                import google_auth_oauthlib
            elif package == "anthropic":
                import anthropic
            elif package == "pillow":
                from PIL import Image
            elif package == "pydantic":
                import pydantic
            elif package == "requests":
                import requests
            else:
                __import__(package.replace("-", "_"))
            logger.info(f"Package {package} is installed")
        except ImportError:
            missing_packages.append(package)
            logger.error(f"Package {package} is missing")

    if missing_packages:
        logger.error(f"Missing packages: {', '.join(missing_packages)}")
        return False
    else:
        logger.info("All required packages are installed")
        return True

def main():
    """Main validation function."""
    logger = setup_logging()

    logger.info("=" * 60)
    logger.info("YOUTUBE VIDEO GENERATOR - ENVIRONMENT VALIDATION")
    logger.info("=" * 60)

    # Get project root (script is in scripts/ subdirectory)
    project_root = Path(__file__).parent.parent.absolute()
    logger.info(f"Project root: {project_root}")

    # Run validation checks
    validation_results = {}

    validation_results["python_version"] = validate_python_version(logger)
    validation_results["directories"] = validate_directories(project_root, logger)
    validation_results["env_file"] = validate_env_file(project_root, logger)
    validation_results["dependencies"] = validate_dependencies(logger)
    validation_results["ffmpeg"] = validate_ffmpeg(logger)

    # Report results
    logger.info("\n" + "=" * 60)
    logger.info("VALIDATION RESULTS:")
    logger.info("=" * 60)

    for check, passed in validation_results.items():
        status = "[PASS]" if passed else "[FAIL]"
        logger.info(f"  {check}: {status}")

    overall_success = all(validation_results.values())

    logger.info("\n" + "=" * 60)
    if overall_success:
        logger.info("*** ENVIRONMENT VALIDATION PASSED ***")
        logger.info("Ready to proceed with API testing and n8n workflow validation.")
    else:
        logger.info("*** ENVIRONMENT VALIDATION FAILED ***")
        logger.info("Please fix the issues above before proceeding.")
    logger.info("=" * 60)

    return overall_success

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)