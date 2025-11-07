#!/usr/bin/env python3
"""
Video Graphics Generator - Phase 2 YouTube Video Generator (Fixed Version)
Handles text overlays, lower thirds, progress bars, and animations.
Designed to handle missing dependencies gracefully.
"""

import os
import json
import logging
import subprocess
import tempfile
import time
from typing import Dict, List, Optional, Union, Tuple
from dataclasses import dataclass
from pathlib import Path
from abc import ABC, abstractmethod

# Try to import optional dependencies
try:
    from PIL import Image, ImageDraw, ImageFont, ImageEnhance
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

try:
    import cv2
    OPENCV_AVAILABLE = True
except ImportError:
    OPENCV_AVAILABLE = False

try:
    import numpy as np
    NUMPY_AVAILABLE = True
except ImportError:
    NUMPY_AVAILABLE = False

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class TextOverlay:
    """Represents a text overlay configuration."""
    text: str
    position: Tuple[int, int]  # (x, y)
    font_size: int = 36
    color: str = "#FFFFFF"
    font_family: str = "Arial"
    background_color: str = None
    padding: int = 10
    opacity: float = 1.0
    animation: str = "none"  # fade_in, slide_up, typewriter
    duration: float = 5.0

@dataclass
class GraphicsElement:
    """Represents a graphics element (lower third, progress bar, etc.)."""
    element_id: str
    element_type: str  # lower_third, progress_bar, subscribe_button
    position: Tuple[int, int]
    size: Tuple[int, int]
    style: Dict
    content: Dict
    animation: str = "none"
    timing: Dict = None

    def __post_init__(self):
        if self.timing is None:
            self.timing = {"start": 0.0, "duration": 5.0}

class VideoGraphicsGenerator:
    """Professional video graphics generation system."""

    def __init__(self, config_path: str = None):
        """Initialize the graphics generator with configuration."""
        self.config_path = config_path or "E:/youtube-video-generator/config/phase2-config.json"
        self.load_config()

        # Set up paths
        self.temp_path = Path("E:/youtube-video-generator/temp/graphics")
        self.output_path = Path("E:/youtube-video-generator/temp/graphics/output")
        self.templates_path = Path("E:/youtube-video-generator/assets/templates")
        self.brand_path = Path("E:/youtube-video-generator/assets/brand")

        # Create directories
        self.temp_path.mkdir(parents=True, exist_ok=True)
        self.output_path.mkdir(parents=True, exist_ok=True)

        # Load brand assets
        self.load_brand_assets()

        # FFmpeg validation
        self.ffmpeg_path = self._validate_ffmpeg()

        logger.info("Video graphics generator initialized")

    def load_config(self) -> None:
        """Load configuration from JSON file."""
        try:
            with open(self.config_path, 'r') as f:
                self.config = json.load(f)
            self.graphics_config = self.config.get('video_graphics', self._get_default_graphics_config())
            logger.info("Graphics configuration loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load configuration: {e}")
            self.graphics_config = self._get_default_graphics_config()
            logger.info("Using default graphics configuration")

    def _get_default_graphics_config(self) -> Dict:
        """Get default graphics configuration."""
        return {
            "resolution": {
                "width": 1920,
                "height": 1080
            },
            "frame_rate": 30,
            "text_overlay": {
                "font_size": {
                    "title": 72,
                    "subtitle": 48,
                    "body": 36
                },
                "position": {
                    "title": {"x": 960, "y": 360},
                    "subtitle": {"x": 960, "y": 540},
                    "body": {"x": 960, "y": 720}
                }
            }
        }

    def _validate_ffmpeg(self) -> str:
        """Validate FFmpeg installation and return path."""
        try:
            result = subprocess.run(['ffmpeg', '-version'],
                                  capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                logger.info("FFmpeg is available")
                return 'ffmpeg'
            else:
                raise Exception("FFmpeg not found")
        except Exception as e:
            logger.error(f"FFmpeg validation failed: {e}")
            logger.warning("FFmpeg is required for video graphics. Some features will be limited.")
            return None

    def load_brand_assets(self) -> None:
        """Load brand colors and style guide."""
        try:
            # Load colors
            colors_path = self.brand_path / "colors.json"
            if colors_path.exists():
                with open(colors_path, 'r') as f:
                    self.brand_colors = json.load(f)
            else:
                self.brand_colors = self._get_default_colors()

            # Load style guide
            style_path = self.brand_path / "style-guide.json"
            if style_path.exists():
                with open(style_path, 'r') as f:
                    self.style_guide = json.load(f)
            else:
                self.style_guide = self._get_default_style_guide()

            logger.info("Brand assets loaded successfully")

        except Exception as e:
            logger.error(f"Failed to load brand assets: {e}")
            self.brand_colors = self._get_default_colors()
            self.style_guide = self._get_default_style_guide()

    def _get_default_colors(self) -> Dict:
        """Get default brand colors."""
        return {
            "primary": "#FF6B6B",
            "secondary": "#4ECDC4",
            "accent": "#45B7D1",
            "text": "#FFFFFF",
            "background": "#000000",
            "overlay": "rgba(0, 0, 0, 0.7)"
        }

    def _get_default_style_guide(self) -> Dict:
        """Get default style guide."""
        return {
            "typography": {
                "font_family": "Arial",
                "font_weight": "bold",
                "line_height": 1.2,
                "letter_spacing": 0
            },
            "spacing": {
                "margin": 20,
                "padding": 15
            },
            "border_radius": 8
        }

    def hex_to_rgb(self, hex_color: str) -> Tuple[int, int, int]:
        """Convert hex color to RGB tuple."""
        try:
            hex_color = hex_color.lstrip('#')
            return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        except:
            return (255, 255, 255)  # Default to white

    def create_text_overlay(self, text: str, position: Tuple[int, int],
                           font_size: int = 36, color: str = "#FFFFFF",
                           background_color: str = None, animation: str = "none") -> str:
        """Create a text overlay image."""
        try:
            if not PIL_AVAILABLE:
                logger.error("PIL not available for text overlay creation")
                return self._create_mock_text_overlay(text, position, font_size)

            # Create image
            img_width, img_height = self.graphics_config["resolution"]["width"], self.graphics_config["resolution"]["height"]
            image = Image.new('RGBA', (img_width, img_height), (0, 0, 0, 0))

            draw = ImageDraw.Draw(image)

            # Convert colors
            text_color = self.hex_to_rgb(color) + (255,)

            # Draw text (simplified - in production you'd use proper font loading)
            try:
                # Try to load a font, fallback to default
                font = ImageFont.load_default()
                font = font.font_variant(size=font_size)
            except:
                font = ImageFont.load_default()

            # Calculate text position (center text at position)
            bbox = draw.textbbox((0, 0), text, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]

            # Adjust position to center text
            actual_x = position[0] - text_width // 2
            actual_y = position[1] - text_height // 2

            # Draw background if specified
            if background_color:
                bg_color = self.hex_to_rgb(background_color) + (180,)  # Semi-transparent
                padding = 15
                draw.rectangle([
                    (actual_x - padding, actual_y - padding),
                    (actual_x + text_width + padding, actual_y + text_height + padding)
                ], fill=bg_color, radius=self.style_guide["border_radius"])

            # Draw text
            draw.text((actual_x, actual_y), text, font=font, fill=text_color)

            # Save the overlay
            output_path = os.path.join(self.temp_path, f"text_overlay_{int(time.time())}.png")
            image.save(output_path, 'PNG')

            logger.info(f"Text overlay created: {output_path}")
            return output_path

        except Exception as e:
            logger.error(f"Error creating text overlay: {e}")
            return self._create_mock_text_overlay(text, position, font_size)

    def _create_mock_text_overlay(self, text: str, position: Tuple[int, int], font_size: int) -> str:
        """Create a mock text overlay file path for testing."""
        mock_path = os.path.join(self.temp_path, f"mock_text_overlay_{int(time.time())}.png")

        # Create a simple text file as mock output
        with open(mock_path, 'w') as f:
            f.write(f"Mock Text Overlay:\nText: {text}\nPosition: {position}\nFont Size: {font_size}")

        logger.info(f"Mock text overlay created: {mock_path}")
        return mock_path

    def create_lower_third(self, title: str, subtitle: str = None, duration: float = 5.0) -> str:
        """Create a lower third graphic."""
        try:
            if not PIL_AVAILABLE:
                return self._create_mock_lower_third(title, subtitle, duration)

            # Create lower third image
            width = 800  # Lower third width
            height = 200  # Lower third height
            image = Image.new('RGBA', (width, height), (0, 0, 0, 200))  # Semi-transparent black

            draw = ImageDraw.Draw(image)

            # Create gradient background (simplified)
            primary_color = self.hex_to_rgb(self.brand_colors["primary"])
            secondary_color = self.hex_to_rgb(self.brand_colors["secondary"])

            # Draw background rectangle with gradient effect (simplified)
            draw.rectangle([0, 0, width, height], fill=primary_color + (200,))

            # Add title
            title_font_size = self.graphics_config["text_overlay"]["font_size"]["subtitle"]
            try:
                font = ImageFont.load_default()
                title_font = font.font_variant(size=title_font_size, weight="bold")
                subtitle_font = font.font_variant(size=title_font_size - 12)
            except:
                title_font = ImageFont.load_default()
                subtitle_font = ImageFont.load_default()

            # Draw title
            title_y = 30
            title_x = 40
            draw.text((title_x, title_y), title, font=title_font, fill=(255, 255, 255, 255))

            # Draw subtitle if provided
            if subtitle:
                subtitle_y = title_y + title_font_size + 10
                draw.text((title_x, subtitle_y), subtitle, font=subtitle_font, fill=(200, 200, 200, 255))

            # Save the lower third
            output_path = os.path.join(self.temp_path, f"lower_third_{int(time.time())}.png")
            image.save(output_path, 'PNG')

            logger.info(f"Lower third created: {output_path}")
            return output_path

        except Exception as e:
            logger.error(f"Error creating lower third: {e}")
            return self._create_mock_lower_third(title, subtitle, duration)

    def _create_mock_lower_third(self, title: str, subtitle: str = None, duration: float = 5.0) -> str:
        """Create a mock lower third file path for testing."""
        mock_path = os.path.join(self.temp_path, f"mock_lower_third_{int(time.time())}.png")

        with open(mock_path, 'w') as f:
            f.write(f"Mock Lower Third:\nTitle: {title}\nSubtitle: {subtitle}\nDuration: {duration}s")

        logger.info(f"Mock lower third created: {mock_path}")
        return mock_path

    def create_progress_bar(self, progress: float, total: float, position: Tuple[int, int],
                          size: Tuple[int, int] = (600, 20)) -> str:
        """Create a progress bar graphic."""
        try:
            if not PIL_AVAILABLE:
                return self._create_mock_progress_bar(progress, total, position, size)

            # Create progress bar image
            width, height = size
            image = Image.new('RGBA', (width, height), (0, 0, 0, 0))
            draw = ImageDraw.Draw(image)

            # Background
            bg_color = (100, 100, 100, 180)
            draw.rectangle([0, 0, width, height], fill=bg_color, radius=10)

            # Progress fill
            if total > 0:
                progress_percent = min(1.0, progress / total)
                fill_width = int(width * progress_percent)
                fill_color = self.hex_to_rgb(self.brand_colors["primary"]) + (255,)
                draw.rectangle([0, 0, fill_width, height], fill=fill_color, radius=10)

            # Border
            border_color = (255, 255, 255, 255)
            draw.rectangle([0, 0, width, height], outline=border_color, width=2, radius=10)

            # Progress text
            try:
                font = ImageFont.load_default()
                small_font = font.font_variant(size=12)
            except:
                small_font = ImageFont.load_default()

            progress_text = f"{progress}/{total}"
            text_bbox = draw.textbbox((0, 0), progress_text, font=small_font)
            text_width = text_bbox[2] - text_bbox[0]
            text_x = (width - text_width) // 2
            text_y = (height - 14) // 2

            draw.text((text_x, text_y), progress_text, font=small_font, fill=(255, 255, 255, 255))

            # Save the progress bar
            output_path = os.path.join(self.temp_path, f"progress_bar_{int(time.time())}.png")
            image.save(output_path, 'PNG')

            logger.info(f"Progress bar created: {output_path}")
            return output_path

        except Exception as e:
            logger.error(f"Error creating progress bar: {e}")
            return self._create_mock_progress_bar(progress, total, position, size)

    def _create_mock_progress_bar(self, progress: float, total: float, position: Tuple[int, int],
                                 size: Tuple[int, int] = (600, 20)) -> str:
        """Create a mock progress bar file path for testing."""
        mock_path = os.path.join(self.temp_path, f"mock_progress_bar_{int(time.time())}.png")

        with open(mock_path, 'w') as f:
            f.write(f"Mock Progress Bar:\nProgress: {progress}/{total}\nPosition: {position}\nSize: {size}")

        logger.info(f"Mock progress bar created: {mock_path}")
        return mock_path

    def create_subscribe_animation(self, position: Tuple[int, int] = (1650, 900),
                                 size: Tuple[int, int] = (200, 60)) -> str:
        """Create a subscribe button animation."""
        try:
            if not PIL_AVAILABLE:
                return self._create_mock_subscribe_animation(position, size)

            # Create subscribe button
            width, height = size
            image = Image.new('RGBA', (width, height), (0, 0, 0, 0))
            draw = ImageDraw.Draw(image)

            # Button background with brand colors
            button_color = self.hex_to_rgb(self.brand_colors["secondary"]) + (200,)
            draw.rectangle([0, 0, width, height], fill=button_color, radius=15)

            # Subscribe text
            try:
                font = ImageFont.load_default()
                button_font = font.font_variant(size=24, weight="bold")
            except:
                button_font = ImageFont.load_default()

            text = "SUBSCRIBE"
            text_bbox = draw.textbbox((0, 0), text, font=button_font)
            text_width = text_bbox[2] - text_bbox[0]
            text_height = text_bbox[3] - text_bbox[1]

            text_x = (width - text_width) // 2
            text_y = (height - text_height) // 2

            draw.text((text_x, text_y), text, font=button_font, fill=(255, 255, 255, 255))

            # Add bell icon (simplified as text)
            try:
                icon_font = font.font_variant(size=16)
            except:
                icon_font = ImageFont.load_default()

            icon_text = "🔔"
            icon_x = text_x + text_width + 10
            if icon_x < width - 20:
                draw.text((icon_x, text_y + 2), icon_text, font=icon_font)

            # Save the subscribe button
            output_path = os.path.join(self.temp_path, f"subscribe_button_{int(time.time())}.png")
            image.save(output_path, 'PNG')

            logger.info(f"Subscribe button created: {output_path}")
            return output_path

        except Exception as e:
            logger.error(f"Error creating subscribe animation: {e}")
            return self._create_mock_subscribe_animation(position, size)

    def _create_mock_subscribe_animation(self, position: Tuple[int, int],
                                       size: Tuple[int, int] = (200, 60)) -> str:
        """Create a mock subscribe animation file path for testing."""
        mock_path = os.path.join(self.temp_path, f"mock_subscribe_button_{int(time.time())}.png")

        with open(mock_path, 'w') as f:
            f.write(f"Mock Subscribe Button:\nPosition: {position}\nSize: {size}")

        logger.info(f"Mock subscribe button created: {mock_path}")
        return mock_path

    def apply_graphics_to_video(self, video_path: str, graphics_elements: List[Dict],
                              output_path: str) -> bool:
        """Apply graphics overlays to a video using FFmpeg."""
        try:
            if not self.ffmpeg_path:
                logger.error("FFmpeg not available for video graphics application")
                return False

            if not os.path.exists(video_path):
                logger.error(f"Input video not found: {video_path}")
                return False

            logger.info(f"Applying graphics to video: {video_path}")

            # Build FFmpeg command with filter complex
            cmd = [self.ffmpeg_path, '-i', video_path]

            # Add graphics inputs
            filter_inputs = []
            for i, element in enumerate(graphics_elements):
                if 'overlay_path' in element and os.path.exists(element['overlay_path']):
                    cmd.extend(['-i', element['overlay_path']])
                    filter_inputs.append(f"[{i+1}:v]")

            if not filter_inputs:
                logger.warning("No valid graphics elements to apply")
                return False

            # Build filter complex
            filters = []
            current_input = "[0:v]"

            for i, element in enumerate(graphics_elements):
                if 'overlay_path' in element and os.path.exists(element['overlay_path']):
                    # Get position and timing
                    x = element.get('x', 0)
                    y = element.get('y', 0)
                    start_time = element.get('start_time', 0)
                    duration = element.get('duration', 5)

                    # Add overlay filter
                    enable_expr = f"between(t,{start_time},{start_time + duration})"
                    overlay_filter = f"{current_input}{filter_inputs[i]}overlay={x}:{y}:enable='{enable_expr}'[out{i}]"
                    filters.append(overlay_filter)
                    current_input = f"[out{i}]"

            # Combine all filters
            if filters:
                filter_complex = ";".join(filters)
                cmd.extend(['-filter_complex', filter_complex])

            # Map final output
            cmd.extend(['-map', f'{current_input}'])
            cmd.extend(['-map', '0:a'])  # Include original audio
            cmd.extend(['-c:v', 'libx264', '-c:a', 'aac', '-y', output_path])

            # Execute FFmpeg command
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)

            if result.returncode == 0:
                logger.info(f"Graphics applied successfully: {output_path}")
                return True
            else:
                logger.error(f"FFmpeg graphics application failed: {result.stderr}")
                return False

        except Exception as e:
            logger.error(f"Error applying graphics to video: {e}")
            return False

    def generate_graphics_package(self, video_data: Dict) -> Dict:
        """Generate a complete graphics package for a video."""
        try:
            graphics_package = {
                'job_id': video_data.get('job_id', str(int(time.time()))),
                'graphics': []
            }

            # Create title overlay
            if 'title' in video_data:
                title_overlay = self.create_text_overlay(
                    video_data['title'],
                    position=(960, 200),  # Top center
                    font_size=72,
                    color=self.brand_colors["primary"]
                )

                graphics_package['graphics'].append({
                    'type': 'title',
                    'path': title_overlay,
                    'position': (960, 200),
                    'start_time': 0,
                    'duration': 5.0
                })

            # Create lower thirds for chapters
            if 'chapters' in video_data:
                for i, chapter in enumerate(video_data['chapters']):
                    if i > 0:  # Skip first chapter (already covered by title)
                        lower_third = self.create_lower_third(
                            chapter.get('title', ''),
                            chapter.get('description', ''),
                            duration=3.0
                        )

                        graphics_package['graphics'].append({
                            'type': 'lower_third',
                            'path': lower_third,
                            'position': (40, 880),  # Bottom left
                            'start_time': chapter.get('timestamp', i * 30),
                            'duration': 3.0
                        })

            # Create progress bar (if chapters exist)
            if 'chapters' in video_data:
                total_chapters = len(video_data['chapters'])
                progress_bar = self.create_progress_bar(1, total_chapters, (50, 100))

                graphics_package['graphics'].append({
                    'type': 'progress_bar',
                    'path': progress_bar,
                    'position': (50, 100),
                    'start_time': 10,
                    'duration': video_data.get('duration', 300) - 20
                })

            # Create subscribe button
            subscribe_button = self.create_subscribe_animation()
            graphics_package['graphics'].append({
                'type': 'subscribe_button',
                'path': subscribe_button,
                'position': (1650, 900),
                'start_time': 20,
                'duration': 10.0
            })

            logger.info(f"Graphics package generated: {len(graphics_package['graphics'])} elements")
            return graphics_package

        except Exception as e:
            logger.error(f"Error generating graphics package: {e}")
            return {'job_id': 'error', 'graphics': []}

def main():
    """Main function for testing the video graphics generator."""
    try:
        generator = VideoGraphicsGenerator()

        print("Video graphics generator initialized successfully")
        print(f"PIL available: {PIL_AVAILABLE}")
        print(f"FFmpeg available: {generator.ffmpeg_path is not None}")
        print(f"Brand colors: {generator.brand_colors}")

        # Test graphics creation
        test_text = generator.create_text_overlay(
            "Test Video Title",
            position=(960, 360),
            font_size=72,
            color="#FF6B6B"
        )
        print(f"Text overlay: {test_text}")

        test_lower_third = generator.create_lower_third(
            "Chapter 1",
            "Introduction to the topic"
        )
        print(f"Lower third: {test_lower_third}")

        test_progress = generator.create_progress_bar(3, 5, (50, 100))
        print(f"Progress bar: {test_progress}")

        test_subscribe = generator.create_subscribe_animation()
        print(f"Subscribe button: {test_subscribe}")

        # Test graphics package generation
        video_data = {
            'job_id': 'test123',
            'title': 'Test Video: Machine Learning Basics',
            'chapters': [
                {'title': 'Introduction', 'timestamp': 0, 'description': 'Welcome to the video'},
                {'title': 'What is ML?', 'timestamp': 60, 'description': 'Understanding the basics'},
                {'title': 'Types of ML', 'timestamp': 120, 'description': 'Supervised, unsupervised, etc.'}
            ],
            'duration': 300
        }

        graphics_package = generator.generate_graphics_package(video_data)
        print(f"Graphics package generated with {len(graphics_package['graphics'])} elements")

    except Exception as e:
        logger.error(f"Error in main: {e}")
        print(f"Error: {e}")

if __name__ == "__main__":
    main()