#!/usr/bin/env python3
"""
Asset Downloader - Phase 2 YouTube Video Generator
Handles downloading and management of stock videos, images, and music assets.
"""

import os
import json
import logging
import requests
import asyncio
from typing import Dict, List, Optional, Union, Tuple
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse
import time
import hashlib

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class Asset:
    """Represents a downloaded asset with metadata."""
    asset_id: str
    source: str  # 'pexels', 'unsplash', 'epidemic_sound'
    type: str    # 'video', 'image', 'audio'
    url: str
    local_path: str
    filename: str
    file_size: int
    duration: Optional[float] = None  # For video/audio
    resolution: Optional[Tuple[int, int]] = None  # For video/image
    tags: List[str] = None
    license: str = None
    attribution: str = None
    downloaded_at: str = None

class CircuitBreaker:
    """Circuit breaker pattern for API calls."""

    def __init__(self, failure_threshold: int = 5, recovery_timeout: int = 60):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.failure_count = 0
        self.last_failure_time = None
        self.state = 'CLOSED'  # CLOSED, OPEN, HALF_OPEN

    def __enter__(self):
        if self.state == 'OPEN':
            if time.time() - self.last_failure_time > self.recovery_timeout:
                self.state = 'HALF_OPEN'
                logger.info("Circuit breaker transitioning to HALF_OPEN")
            else:
                raise Exception("Circuit breaker is OPEN")
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            self.failure_count += 1
            self.last_failure_time = time.time()
            if self.failure_count >= self.failure_threshold:
                self.state = 'OPEN'
                logger.warning(f"Circuit breaker opened after {self.failure_count} failures")
        else:
            if self.state == 'HALF_OPEN':
                self.state = 'CLOSED'
                self.failure_count = 0
                logger.info("Circuit breaker closed after successful call")

class AssetDownloader:
    """Main asset downloader class with support for multiple stock media APIs."""

    def __init__(self, config_path: str = None):
        """Initialize the asset downloader with configuration."""
        self.config_path = config_path or "E:/youtube-video-generator/config/phase2-config.json"
        self.load_config()

        # Set up asset storage paths
        self.base_path = Path("E:/youtube-video-generator/assets")
        self.temp_path = Path("E:/youtube-video-generator/temp/assets")
        self.temp_path.mkdir(parents=True, exist_ok=True)

        # Circuit breakers for different APIs
        self.circuit_breakers = {
            'pexels': CircuitBreaker(),
            'unsplash': CircuitBreaker(),
            'epidemic_sound': CircuitBreaker()
        }

        # Rate limiting
        self.last_request_time = {
            'pexels': 0,
            'unsplash': 0,
            'epidemic_sound': 0
        }

        logger.info("Asset downloader initialized")

    def load_config(self) -> None:
        """Load configuration from JSON file."""
        try:
            with open(self.config_path, 'r') as f:
                self.config = json.load(f)
            logger.info("Configuration loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load configuration: {e}")
            raise

    def download_file(self, url: str, local_path: str) -> Dict[str, Union[str, bool]]:
        """Download a file from URL to local path with retry logic."""
        max_retries = 3
        backoff_factor = 2

        for attempt in range(max_retries):
            try:
                logger.info(f"Downloading file from {url} (attempt {attempt + 1})")

                response = requests.get(url, stream=True, timeout=60)
                response.raise_for_status()

                # Create directory if it doesn't exist
                os.makedirs(os.path.dirname(local_path), exist_ok=True)

                # Download file with progress tracking
                total_size = int(response.headers.get('content-length', 0))
                downloaded_size = 0

                with open(local_path, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)
                            downloaded_size += len(chunk)

                logger.info(f"Successfully downloaded {downloaded_size} bytes to {local_path}")
                return {
                    'success': True,
                    'path': local_path,
                    'size': downloaded_size
                }

            except Exception as e:
                wait_time = backoff_factor ** attempt
                logger.warning(f"Download attempt {attempt + 1} failed: {e}. Retrying in {wait_time} seconds...")
                if attempt < max_retries - 1:
                    time.sleep(wait_time)
                else:
                    return {
                        'success': False,
                        'error': str(e)
                    }

    def search_pexels_videos(self, query: str, per_page: int = 10) -> List[Dict]:
        """Search for videos on Pexels API."""
        with self.circuit_breakers['pexels']:
            try:
                # Rate limiting
                current_time = time.time()
                time_since_last = current_time - self.last_request_time['pexels']
                if time_since_last < 1.0:  # 1 request per second
                    time.sleep(1.0 - time_since_last)
                self.last_request_time['pexels'] = time.time()

                api_key = os.getenv('PEXELS_API_KEY')
                if not api_key:
                    raise ValueError("PEXELS_API_KEY not found in environment variables")

                headers = {
                    'Authorization': api_key
                }

                params = {
                    'query': query,
                    'per_page': per_page,
                    'orientation': 'landscape',
                    'size': 'large'
                }

                url = f"{self.config['pexels']['base_url']}/videos/search"
                response = requests.get(url, headers=headers, params=params, timeout=30)
                response.raise_for_status()

                data = response.json()
                logger.info(f"Found {len(data.get('videos', []))} videos on Pexels for query: {query}")

                return data.get('videos', [])

            except Exception as e:
                logger.error(f"Failed to search Pexels videos: {e}")
                raise

    def search_unsplash_images(self, query: str, per_page: int = 10) -> List[Dict]:
        """Search for images on Unsplash API."""
        with self.circuit_breakers['unsplash']:
            try:
                # Rate limiting
                current_time = time.time()
                time_since_last = current_time - self.last_request_time['unsplash']
                if time_since_last < 1.0:  # 1 request per second
                    time.sleep(1.0 - time_since_last)
                self.last_request_time['unsplash'] = time.time()

                access_key = os.getenv('UNSPLASH_ACCESS_KEY')
                if not access_key:
                    raise ValueError("UNSPLASH_ACCESS_KEY not found in environment variables")

                headers = {
                    'Authorization': f'Client-ID {access_key}'
                }

                params = {
                    'query': query,
                    'per_page': per_page,
                    'orientation': 'landscape'
                }

                url = f"{self.config['unsplash']['base_url']}/search/photos"
                response = requests.get(url, headers=headers, params=params, timeout=30)
                response.raise_for_status()

                data = response.json()
                logger.info(f"Found {len(data.get('results', []))} images on Unsplash for query: {query}")

                return data.get('results', [])

            except Exception as e:
                logger.error(f"Failed to search Unsplash images: {e}")
                raise

    def search_epidemic_sound_music(self, query: str, duration: int = 30) -> List[Dict]:
        """Search for background music on Epidemic Sound API."""
        with self.circuit_breakers['epidemic_sound']:
            try:
                # This would require actual Epidemic Sound API integration
                # For now, return mock data
                logger.info(f"Searching Epidemic Sound for: {query} (duration: {duration}s)")

                # Mock response - replace with actual API integration
                mock_results = [
                    {
                        'id': 'mock_music_1',
                        'title': f'Corporate Background Music - {query}',
                        'url': 'https://example.com/music1.mp3',
                        'duration': duration,
                        'mood': 'uplifting'
                    }
                ]

                return mock_results

            except Exception as e:
                logger.error(f"Failed to search Epidemic Sound music: {e}")
                raise

    def download_pexels_video(self, video_data: Dict, local_path: str) -> Optional[Asset]:
        """Download a specific video from Pexels."""
        try:
            # Get the best quality video file
            video_files = video_data.get('video_files', [])
            if not video_files:
                raise ValueError("No video files found in Pexels response")

            # Select the highest quality file
            best_file = max(video_files, key=lambda x: int(x.get('width', 0)) * int(x.get('height', 0)))
            download_url = best_file['file_url']

            # Generate filename
            video_id = video_data['id']
            filename = f"pexels_{video_id}_{int(time.time())}.mp4"
            full_path = os.path.join(local_path, filename)

            # Download the video
            result = self.download_file(download_url, full_path)

            if result['success']:
                # Create asset metadata
                asset = Asset(
                    asset_id=str(video_id),
                    source='pexels',
                    type='video',
                    url=download_url,
                    local_path=full_path,
                    filename=filename,
                    file_size=result['size'],
                    duration=video_data.get('duration'),
                    resolution=(best_file.get('width'), best_file.get('height')),
                    tags=[video_data.get('alt_text', '')],
                    license='Pexels License',
                    attribution=f"Video by {video_data['user']['name']} on Pexels",
                    downloaded_at=time.strftime('%Y-%m-%d %H:%M:%S')
                )

                logger.info(f"Successfully downloaded Pexels video: {filename}")
                return asset
            else:
                logger.error(f"Failed to download Pexels video: {result['error']}")
                return None

        except Exception as e:
            logger.error(f"Error downloading Pexels video: {e}")
            return None

    def download_unsplash_image(self, image_data: Dict, local_path: str) -> Optional[Asset]:
        """Download a specific image from Unsplash."""
        try:
            # Get the regular quality image URL
            download_url = image_data['urls']['regular']

            # Generate filename
            image_id = image_data['id']
            filename = f"unsplash_{image_id}_{int(time.time())}.jpg"
            full_path = os.path.join(local_path, filename)

            # Download the image
            result = self.download_file(download_url, full_path)

            if result['success']:
                # Create asset metadata
                asset = Asset(
                    asset_id=image_id,
                    source='unsplash',
                    type='image',
                    url=download_url,
                    local_path=full_path,
                    filename=filename,
                    file_size=result['size'],
                    resolution=(image_data['width'], image_data['height']),
                    tags=[tag.lower() for tag in image_data.get('tags', []) if isinstance(tag, dict)],
                    license='Unsplash License',
                    attribution=f"Photo by {image_data['user']['name']} on Unsplash",
                    downloaded_at=time.strftime('%Y-%m-%d %H:%M:%S')
                )

                logger.info(f"Successfully downloaded Unsplash image: {filename}")
                return asset
            else:
                logger.error(f"Failed to download Unsplash image: {result['error']}")
                return None

        except Exception as e:
            logger.error(f"Error downloading Unsplash image: {e}")
            return None

    def get_assets_for_scene(self, scene: Dict, asset_type: str = 'video') -> List[Asset]:
        """Download assets for a specific scene based on its content."""
        assets = []

        try:
            # Extract keywords from scene
            scene_content = scene.get('content', '')
            scene_title = scene.get('title', '')

            # Generate search query
            search_query = f"{scene_title} {scene_content}"
            # Limit to first 100 characters for API efficiency
            search_query = search_query[:100]

            logger.info(f"Searching for {asset_type} assets for scene: {scene_title}")

            if asset_type == 'video':
                # Search Pexels
                videos = self.search_pexels_videos(search_query, per_page=5)

                for video_data in videos[:3]:  # Download top 3
                    asset = self.download_pexels_video(video_data, str(self.temp_path))
                    if asset:
                        assets.append(asset)

            elif asset_type == 'image':
                # Search Unsplash
                images = self.search_unsplash_images(search_query, per_page=5)

                for image_data in images[:3]:  # Download top 3
                    asset = self.download_unsplash_image(image_data, str(self.temp_path))
                    if asset:
                        assets.append(asset)

            logger.info(f"Downloaded {len(assets)} assets for scene: {scene_title}")
            return assets

        except Exception as e:
            logger.error(f"Failed to get assets for scene: {e}")
            return []

    def get_background_music(self, mood: str = 'corporate', duration: int = 30) -> Optional[Asset]:
        """Get background music for the video."""
        try:
            # Search Epidemic Sound
            music_results = self.search_epidemic_sound_music(mood, duration)

            if not music_results:
                logger.warning(f"No music found for mood: {mood}")
                return None

            # For now, return a mock asset (replace with actual download)
            music_data = music_results[0]

            asset = Asset(
                asset_id=music_data['id'],
                source='epidemic_sound',
                type='audio',
                url=music_data['url'],
                local_path='',  # Would be populated after actual download
                filename=f"background_music_{int(time.time())}.mp3",
                file_size=0,
                duration=music_data['duration'],
                tags=['background', 'music', mood],
                license='Epidemic Sound License',
                attribution='Epidemic Sound',
                downloaded_at=time.strftime('%Y-%m-%d %H:%M:%S')
            )

            logger.info(f"Found background music: {music_data['title']}")
            return asset

        except Exception as e:
            logger.error(f"Failed to get background music: {e}")
            return None

    def save_asset_metadata(self, assets: List[Asset], metadata_file: str) -> None:
        """Save asset metadata to JSON file."""
        try:
            metadata = {
                'generated_at': time.strftime('%Y-%m-%d %H:%M:%S'),
                'total_assets': len(assets),
                'assets': []
            }

            for asset in assets:
                asset_dict = {
                    'asset_id': asset.asset_id,
                    'source': asset.source,
                    'type': asset.type,
                    'url': asset.url,
                    'local_path': asset.local_path,
                    'filename': asset.filename,
                    'file_size': asset.file_size,
                    'duration': asset.duration,
                    'resolution': asset.resolution,
                    'tags': asset.tags or [],
                    'license': asset.license,
                    'attribution': asset.attribution,
                    'downloaded_at': asset.downloaded_at
                }
                metadata['assets'].append(asset_dict)

            with open(metadata_file, 'w') as f:
                json.dump(metadata, f, indent=2)

            logger.info(f"Saved metadata for {len(assets)} assets to {metadata_file}")

        except Exception as e:
            logger.error(f"Failed to save asset metadata: {e}")

    def cleanup_temp_files(self, max_age_hours: int = 24) -> None:
        """Clean up temporary asset files older than specified hours."""
        try:
            current_time = time.time()
            max_age_seconds = max_age_hours * 3600
            cleaned_files = 0

            for file_path in self.temp_path.rglob('*'):
                if file_path.is_file():
                    file_age = current_time - file_path.stat().st_mtime
                    if file_age > max_age_seconds:
                        file_path.unlink()
                        cleaned_files += 1

            logger.info(f"Cleaned up {cleaned_files} temporary files older than {max_age_hours} hours")

        except Exception as e:
            logger.error(f"Failed to cleanup temp files: {e}")

def main():
    """Main function for testing the asset downloader."""
    try:
        downloader = AssetDownloader()

        # Test scene data
        test_scene = {
            'title': 'Introduction to Machine Learning',
            'content': 'Machine learning is a subset of artificial intelligence that enables computers to learn and improve from experience.',
            'duration': 45
        }

        # Get assets for test scene
        video_assets = downloader.get_assets_for_scene(test_scene, 'video')
        image_assets = downloader.get_assets_for_scene(test_scene, 'image')

        # Get background music
        bg_music = downloader.get_background_music('corporate', 60)

        # Save metadata
        all_assets = video_assets + image_assets
        if bg_music:
            all_assets.append(bg_music)

        metadata_file = str(downloader.temp_path / 'asset_metadata.json')
        downloader.save_asset_metadata(all_assets, metadata_file)

        print(f"Successfully downloaded {len(all_assets)} assets")
        print(f"Metadata saved to: {metadata_file}")

    except Exception as e:
        logger.error(f"Error in main: {e}")
        print(f"Error: {e}")

if __name__ == "__main__":
    main()