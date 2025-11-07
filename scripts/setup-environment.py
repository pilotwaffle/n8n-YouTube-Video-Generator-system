#!/usr/bin/env python3
"""
YouTube Video Generator Environment Setup Script

This script sets up the environment for the YouTube Video Generator system,
including creating necessary directories, validating Python version,
installing dependencies, and setting up configuration files.
"""

import os
import sys
import json
import shutil
import logging
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from datetime import datetime


class EnvironmentSetup:
    """Handles the complete environment setup for the YouTube Video Generator."""

    def __init__(self, project_root: str):
        self.project_root = Path(project_root).absolute()
        self.python_version = sys.version_info
        self.required_python_version = (3, 11)

        # Configure logging
        self.setup_logging()

        # Project structure definition
        self.directory_structure = {
            "n8n-workflows": "n8n workflow files",
            "config": "configuration files",
            "scripts": "utility and setup scripts",
            "temp/audio": "temporary audio files",
            "temp/video": "temporary video files",
            "temp/assets": "temporary asset files",
            "temp/logs": "application logs",
            "docs": "documentation",
            "output": "final video outputs"
        }

        self.required_packages = [
            "requests>=2.31.0",
            "python-dotenv>=1.0.0",
            "anthropic>=0.7.8",
            "google-api-python-client>=2.100.0",
            "google-auth-httplib2>=0.1.1",
            "google-auth-oauthlib>=1.0.0",
            "ffmpeg-python>=0.2.0",
            "pillow>=10.0.0",
            "pydantic>=2.0.0"
        ]

    def setup_logging(self) -> None:
        """Configure logging for the setup process."""
        log_format = '%(asctime)s - %(levelname)s - %(message)s'
        logging.basicConfig(
            level=logging.INFO,
            format=log_format,
            handlers=[
                logging.StreamHandler(sys.stdout),
                logging.FileHandler('setup.log', mode='w')
            ]
        )
        self.logger = logging.getLogger(__name__)

    def validate_python_version(self) -> bool:
        """Validate that Python 3.11+ is installed."""
        self.logger.info(f"Python version detected: {self.python_version}")

        if self.python_version < self.required_python_version:
            self.logger.error(
                f"Python {self.required_python_version[0]}.{self.required_python_version[1]}+ "
                f"is required. Found {self.python_version[0]}.{self.python_version[1]}"
            )
            return False

        self.logger.info("Python version validation passed")
        return True

    def create_directories(self) -> bool:
        """Create the required directory structure."""
        self.logger.info("Creating directory structure...")

        try:
            for dir_path, description in self.directory_structure.items():
                full_path = self.project_root / dir_path
                full_path.mkdir(parents=True, exist_ok=True)
                self.logger.info(f"Created directory: {full_path} ({description})")

            self.logger.info("Directory structure created successfully")
            return True

        except Exception as e:
            self.logger.error(f"Failed to create directories: {e}")
            return False

    def setup_environment_file(self) -> bool:
        """Setup the .env file from template."""
        env_example_path = self.project_root / "config" / ".env.example"
        env_path = self.project_root / ".env"

        try:
            if env_path.exists():
                self.logger.warning(".env file already exists. Skipping creation.")
                return True

            if env_example_path.exists():
                shutil.copy2(env_example_path, env_path)
                self.logger.info("Created .env file from template")
                self.logger.warning("Please edit .env file with your actual API keys")
                return True
            else:
                self.logger.error(".env.example template not found")
                return False

        except Exception as e:
            self.logger.error(f"Failed to setup .env file: {e}")
            return False

    def install_dependencies(self) -> bool:
        """Install required Python packages."""
        self.logger.info("Installing Python dependencies...")

        try:
            # Upgrade pip first
            subprocess.run([
                sys.executable, "-m", "pip", "install", "--upgrade", "pip"
            ], check=True, capture_output=True)

            # Install packages
            for package in self.required_packages:
                self.logger.info(f"Installing {package}...")
                result = subprocess.run([
                    sys.executable, "-m", "pip", "install", package
                ], check=True, capture_output=True, text=True)

                if result.returncode == 0:
                    self.logger.info(f"Successfully installed {package}")
                else:
                    self.logger.error(f"Failed to install {package}: {result.stderr}")
                    return False

            self.logger.info("All dependencies installed successfully")
            return True

        except subprocess.CalledProcessError as e:
            self.logger.error(f"Failed to install dependencies: {e}")
            return False

    def check_ffmpeg_installation(self) -> bool:
        """Check if FFmpeg is installed and accessible."""
        self.logger.info("Checking FFmpeg installation...")

        try:
            result = subprocess.run(
                ["ffmpeg", "-version"],
                capture_output=True,
                text=True,
                timeout=10
            )

            if result.returncode == 0:
                version_line = result.stdout.split('\n')[0]
                self.logger.info(f"FFmpeg found: {version_line}")
                return True
            else:
                self.logger.warning("FFmpeg command failed")
                return False

        except FileNotFoundError:
            self.logger.error(
                "FFmpeg not found. Please install FFmpeg and ensure it's in your PATH"
            )
            return False
        except subprocess.TimeoutExpired:
            self.logger.error("FFmpeg command timed out")
            return False
        except Exception as e:
            self.logger.error(f"Error checking FFmpeg: {e}")
            return False

    def create_gitignore(self) -> bool:
        """Create .gitignore file."""
        gitignore_path = self.project_root / ".gitignore"

        gitignore_content = """
# Environment variables
.env
.env.local
.env.production

# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg

# Virtual environments
venv/
env/
ENV/

# IDE
.vscode/
.idea/
*.swp
*.swo

# Logs
logs/
*.log
setup.log

# Temporary files
temp/
output/
*.tmp
*.temp

# API keys and secrets
secrets/
credentials.json
token.json

# OS
.DS_Store
Thumbs.db
"""

        try:
            gitignore_path.write_text(gitignore_content.strip())
            self.logger.info("Created .gitignore file")
            return True
        except Exception as e:
            self.logger.error(f"Failed to create .gitignore: {e}")
            return False

    def validate_setup(self) -> Dict[str, bool]:
        """Validate the complete setup."""
        validation_results = {
            "python_version": False,
            "directories_created": False,
            "env_file_setup": False,
            "dependencies_installed": False,
            "ffmpeg_available": False,
            "gitignore_created": False
        }

        # Validate Python version
        validation_results["python_version"] = self.validate_python_version()

        # Validate directories
        all_dirs_exist = all(
            (self.project_root / dir_path).exists()
            for dir_path in self.directory_structure.keys()
        )
        validation_results["directories_created"] = all_dirs_exist

        # Validate .env file
        env_path = self.project_root / ".env"
        validation_results["env_file_setup"] = env_path.exists()

        # Validate dependencies (check imports)
        try:
            import requests
            import dotenv
            import anthropic
            import googleapiclient
            validation_results["dependencies_installed"] = True
        except ImportError as e:
            self.logger.error(f"Missing dependency: {e}")
            validation_results["dependencies_installed"] = False

        # Validate FFmpeg
        validation_results["ffmpeg_available"] = self.check_ffmpeg_installation()

        # Validate .gitignore
        gitignore_path = self.project_root / ".gitignore"
        validation_results["gitignore_created"] = gitignore_path.exists()

        return validation_results

    def run_setup(self) -> Tuple[bool, Dict[str, bool]]:
        """Run the complete setup process."""
        self.logger.info("Starting YouTube Video Generator environment setup...")
        self.logger.info(f"Project root: {self.project_root}")

        setup_steps = [
            ("Python version validation", self.validate_python_version),
            ("Directory creation", self.create_directories),
            ("Environment file setup", self.setup_environment_file),
            ("Dependency installation", self.install_dependencies),
            ("FFmpeg check", self.check_ffmpeg_installation),
            ("Gitignore creation", self.create_gitignore)
        ]

        all_successful = True

        for step_name, step_func in setup_steps:
            self.logger.info(f"Executing: {step_name}")
            try:
                success = step_func()
                if not success:
                    all_successful = False
                    self.logger.error(f"Step failed: {step_name}")
                else:
                    self.logger.info(f"Step completed: {step_name}")
            except Exception as e:
                self.logger.error(f"Step '{step_name}' threw exception: {e}")
                all_successful = False

        # Final validation
        self.logger.info("Running final validation...")
        validation_results = self.validate_setup()

        # Report results
        self.logger.info("\n" + "="*50)
        self.logger.info("SETUP VALIDATION RESULTS:")
        for check, passed in validation_results.items():
            status = "✓ PASS" if passed else "✗ FAIL"
            self.logger.info(f"  {check}: {status}")

        overall_success = all(validation_results.values())

        if overall_success:
            self.logger.info("\n🎉 Setup completed successfully!")
            self.logger.info("Next steps:")
            self.logger.info("1. Edit .env file with your API keys")
            self.logger.info("2. Run python scripts/test-apis.py to test API connections")
            self.logger.info("3. Import the n8n workflows from n8n-workflows/")
        else:
            self.logger.error("\n❌ Setup completed with errors!")
            self.logger.error("Please review the validation results above and fix any issues.")

        return overall_success, validation_results


def main():
    """Main entry point for the setup script."""
    if len(sys.argv) > 1:
        project_root = sys.argv[1]
    else:
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    setup = EnvironmentSetup(project_root)
    success, validation_results = setup.run_setup()

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()