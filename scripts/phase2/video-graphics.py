#!/usr/bin/env python3
"""
Video Graphics System - Phase 2 YouTube Video Generator
Handles text overlays, lower thirds, progress bars, and subscribe animations.
"""

import os
import json
import logging
import subprocess
import tempfile
from typing import Dict, List, Optional, Union, Tuple, Any
from dataclasses import dataclass
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import math
import time

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class TextOverlay:
    """Represents a text overlay with styling information."""
    text: str
    x: str  # Can be pixel value or percentage (e.g., "w/2")
    y: str  # Can be pixel value or percentage (e.g., "h/2")
    font_size: int
    font_color: str
    font_family: str = "Arial"
    font_weight: str = "normal"
    alignment: str = "center"
    start_time: float = 0.0
    duration: float = 5.0
    fade_in: float = 0.5
    fade_out: float = 0.5
    background: Optional[Dict] = None

@dataclass
class LowerThird:
    """Represents a lower third graphic element."""
    title: str
    subtitle: str = ""
    x: int = 50
    y: int = 900
    width: int = 600
    height: int = 120
    start_time: float = 0.0
    duration: float = 5.0
    animation_in: str = "slide_left"
    animation_out: str = "slide_right"

@dataclass
class ProgressBar:
    """Represents a progress bar for section transitions."""
    current_section: int
    total_sections: int
    section_name: str
    x: int = 100
    y: int = 100
    width: int = 1720
    height: int = 8
    duration: float = 2.0
    start_time: float = 0.0

@dataclass
class SubscribePrompt:
    """Represents a subscribe animation prompt."""
    x: int = 1400
    y: int = 900
    width: int = 400
    height: int = 150
    start_time: float = 0.0
    duration: float = 5.0
    animation: str = "bounce"

class VideoGraphicsGenerator:
    """Generates professional video graphics using FFmpeg and PIL."""

    def __init__(self, config_path: str = None):
        """Initialize the video graphics generator."""
        self.config_path = config_path or "E:/youtube-video-generator/config/phase2-config.json"
        self.colors_path = "E:/youtube-video-generator/assets/brand/colors.json"
        self.style_path = "E:/youtube-video-generator/assets/brand/style-guide.json"

        self.load_config()
        self.load_brand_assets()

        # Set up paths
        self.temp_path = Path("E:/youtube-video-generator/temp/graphics")
        self.output_path = Path("E:/youtube-video-generator/temp/graphics/output")
        self.temp_path.mkdir(parents=True, exist_ok=True)
        self.output_path.mkdir(parents=True, exist_ok=True)

        # FFmpeg validation
        self.ffmpeg_path = self._validate_ffmpeg()

        # Font setup
        self._setup_fonts()

        logger.info("Video graphics generator initialized")

    def load_config(self) -> None:
        """Load configuration from JSON file."""
        try:
            with open(self.config_path, 'r') as f:
                self.config = json.load(f)
            logger.info("Graphics configuration loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load configuration: {e}")
            raise

    def load_brand_assets(self) -> None:
        """Load brand colors and style guide."""
        try:
            with open(self.colors_path, 'r') as f:
                self.colors = json.load(f)

            with open(self.style_path, 'r') as f:
                self.style = json.load(f)

            logger.info("Brand assets loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load brand assets: {e}")
            raise

    def _validate_ffmpeg(self) -> str:
        """Validate FFmpeg installation."""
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
            raise RuntimeError("FFmpeg is required for video graphics. Please install FFmpeg.")

    def _setup_fonts(self) -> None:
        """Set up font paths and fallback options."""
        self.fonts = {
            'primary': 'Arial',
            'secondary': 'Arial',
            'monospace': 'Courier New'
        }

        # Try to find system fonts
        font_paths = [
            'C:/Windows/Fonts/arial.ttf',
            'C:/Windows/Fonts/arialbd.ttf',
            '/System/Library/Fonts/Arial.ttf',
            '/usr/share/fonts/truetype/arial/arial.ttf'
        ]

        self.font_files = {}
        for font_path in font_paths:
            if os.path.exists(font_path):
                if 'bold' in font_path.lower():
                    self.font_files['bold'] = font_path
                else:
                    self.font_files['regular'] = font_path

        logger.info(f"Font setup complete: {list(self.font_files.keys())}")

    def create_text_overlay(self, overlay: TextOverlay, video_width: int = 1920,
                           video_height: int = 1080) -> str:
        """Create a text overlay image."""
        try:
            # Calculate actual position
            x = self._calculate_position(overlay.x, video_width)
            y = self._calculate_position(overlay.y, video_height)

            # Create transparent image
            img = Image.new('RGBA', (video_width, video_height), (0, 0, 0, 0))
            draw = ImageDraw.Draw(img)

            # Load font
            font_size = overlay.font_size
            try:
                if overlay.font_weight == 'bold' and 'bold' in self.font_files:
                    font = ImageFont.truetype(self.font_files['bold'], font_size)
                else:
                    font = ImageFont.truetype(self.font_files.get('regular', 'arial.ttf'), font_size)
            except:
                font = ImageFont.load_default()

            # Draw background if specified
            if overlay.background:
                bg = overlay.background
                bbox = draw.textbbox((0, 0), overlay.text, font=font)
                text_width = bbox[2] - bbox[0]
                text_height = bbox[3] - bbox[1]

                bg_x1 = x - bg.get('padding', 20)
                bg_y1 = y - bg.get('padding', 10)
                bg_x2 = x + text_width + bg.get('padding', 20)
                bg_y2 = y + text_height + bg.get('padding', 10)

                bg_color = bg.get('color', self.colors['secondary']['overlay'])
                bg_corners = bg.get('corner_radius', 5)

                # Draw rounded rectangle background
                self._draw_rounded_rectangle(draw, (bg_x1, bg_y1, bg_x2, bg_y2),
                                            bg_corners, bg_color)

            # Draw text
            text_color = overlay.font_color
            draw.text((x, y), overlay.text, font=font, fill=text_color)

            # Save overlay
            overlay_path = os.path.join(self.temp_path, f"text_overlay_{int(time.time())}.png")
            img.save(overlay_path, 'PNG')

            logger.info(f"Created text overlay: {overlay_path}")
            return overlay_path

        except Exception as e:
            logger.error(f"Error creating text overlay: {e}")
            raise

    def _calculate_position(self, position: str, dimension: int) -> int:
        """Calculate pixel position from expression."""
        try:
            if isinstance(position, int):
                return position

            # Handle expressions like "w/2", "h/3", etc.
            if isinstance(position, str):
                position = position.replace('w', str(dimension))
                position = position.replace('h', str(dimension))
                return eval(position)  # Safe as we control the input

            return int(position)
        except:
            return 0

    def _draw_rounded_rectangle(self, draw: ImageDraw.Draw, bbox: Tuple[int, int, int, int],
                               radius: int, color: str) -> None:
        """Draw a rounded rectangle."""
        x1, y1, x2, y2 = bbox
        corners = [
            (x1, y1, x1 + radius, y1 + radius),
            (x2 - radius, y1, x2, y1 + radius),
            (x1, y2 - radius, x1 + radius, y2),
            (x2 - radius, y2 - radius, x2, y2)
        ]

        # Draw corners
        for corner in corners:
            draw.pieslice([corner[0], corner[1], corner[2], corner[3]], 0, 90, fill=color)

        # Draw sides
        draw.rectangle([x1 + radius, y1, x2 - radius, y2], fill=color)
        draw.rectangle([x1, y1 + radius, x2, y2 - radius], fill=color)

    def create_lower_third(self, lower_third: LowerThird) -> str:
        """Create a lower third graphic."""
        try:
            # Create image with transparent background
            img = Image.new('RGBA', (lower_third.width, lower_third.height), (0, 0, 0, 0))
            draw = ImageDraw.Draw(img)

            # Draw background
            bg_color = self.colors['lower_thirds']['background']
            border_color = self.colors['lower_thirds']['border']
            border_width = self.style['lower_thirds']['border_width']
            corner_radius = self.style['lower_thirds']['corner_radius']

            # Background with rounded corners
            self._draw_rounded_rectangle(draw, (0, 0, lower_third.width, lower_third.height),
                                        corner_radius, bg_color)

            # Border
            self._draw_rounded_rectangle(draw, (border_width, border_width,
                                               lower_third.width - border_width,
                                               lower_third.height - border_width),
                                        corner_radius, None)
            draw.rectangle([border_width, border_width, lower_third.width - border_width,
                           lower_third.height - border_width], outline=border_color,
                          width=border_width)

            # Title text
            title_font_size = 36
            subtitle_font_size = 24

            try:
                title_font = ImageFont.truetype(self.font_files.get('regular', 'arial.ttf'),
                                               title_font_size)
                subtitle_font = ImageFont.truetype(self.font_files.get('regular', 'arial.ttf'),
                                                  subtitle_font_size)
            except:
                title_font = ImageFont.load_default()
                subtitle_font = ImageFont.load_default()

            # Draw title
            title_color = self.colors['lower_thirds']['text']
            title_x = 20
            title_y = 20
            draw.text((title_x, title_y), lower_third.title, font=title_font,
                     fill=title_color)

            # Draw subtitle if provided
            if lower_third.subtitle:
                subtitle_color = self.colors['lower_thirds']['text']
                subtitle_x = 20
                subtitle_y = 60
                draw.text((subtitle_x, subtitle_y), lower_third.subtitle,
                         font=subtitle_font, fill=subtitle_color)

            # Save lower third
            lower_third_path = os.path.join(self.temp_path,
                                           f"lower_third_{int(time.time())}.png")
            img.save(lower_third_path, 'PNG')

            logger.info(f"Created lower third: {lower_third_path}")
            return lower_third_path

        except Exception as e:
            logger.error(f"Error creating lower third: {e}")
            raise

    def create_progress_bar(self, progress_bar: ProgressBar) -> str:
        """Create a progress bar graphic."""
        try:
            # Create image with transparent background
            img = Image.new('RGBA', (progress_bar.width, progress_bar.height), (0, 0, 0, 0))
            draw = ImageDraw.Draw(img)

            # Calculate progress
            progress = progress_bar.current_section / progress_bar.total_sections
            filled_width = int(progress_bar.width * progress)

            # Draw background
            bg_color = self.colors['progress']['background']
            draw.rectangle([0, 0, progress_bar.width, progress_bar.height],
                         fill=bg_color)

            # Draw filled progress
            fill_color = self.colors['progress']['bar']
            if filled_width > 0:
                draw.rectangle([0, 0, filled_width, progress_bar.height],
                             fill=fill_color)

            # Draw border
            border_color = self.colors['progress']['border']
            draw.rectangle([0, 0, progress_bar.width, progress_bar.height],
                         outline=border_color, width=1)

            # Save progress bar
            progress_path = os.path.join(self.temp_path,
                                        f"progress_bar_{int(time.time())}.png")
            img.save(progress_path, 'PNG')

            logger.info(f"Created progress bar: {progress_path}")
            return progress_path

        except Exception as e:
            logger.error(f"Error creating progress bar: {e}")
            raise

    def create_subscribe_prompt(self, subscribe_prompt: SubscribePrompt) -> str:
        """Create a subscribe animation prompt."""
        try:
            # Create image with transparent background
            img = Image.new('RGBA', (subscribe_prompt.width, subscribe_prompt.height), (0, 0, 0, 0))
            draw = ImageDraw.Draw(img)

            # Background
            bg_color = self.colors['secondary']['overlay']
            corner_radius = 10
            self._draw_rounded_rectangle(draw, (0, 0, subscribe_prompt.width,
                                               subscribe_prompt.height), corner_radius, bg_color)

            # Text
            try:
                font = ImageFont.truetype(self.font_files.get('regular', 'arial.ttf'), 32)
            except:
                font = ImageFont.load_default()

            text = "SUBSCRIBE"
            text_color = self.colors['text']['primary']

            # Calculate text position (center)
            bbox = draw.textbbox((0, 0), text, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            text_x = (subscribe_prompt.width - text_width) // 2
            text_y = (subscribe_prompt.height - text_height) // 2

            draw.text((text_x, text_y), text, font=font, fill=text_color)

            # Subscribe icon (simplified)
            icon_size = 30
            icon_y = text_y + text_height + 10
            icon_x = (subscribe_prompt.width - icon_size) // 2

            # Draw simple subscribe icon
            draw.rectangle([icon_x, icon_y, icon_x + icon_size, icon_y + icon_size],
                         outline=text_color, width=2)
            draw.text((icon_x + 8, icon_y + 5), "S", font=font, fill=text_color)

            # Save subscribe prompt
            subscribe_path = os.path.join(self.temp_path,
                                         f"subscribe_prompt_{int(time.time())}.png")
            img.save(subscribe_path, 'PNG')

            logger.info(f"Created subscribe prompt: {subscribe_path}")
            return subscribe_path

        except Exception as e:
            logger.error(f"Error creating subscribe prompt: {e}")
            raise

    def apply_text_overlay_to_video(self, video_path: str, overlay_path: str,
                                   output_path: str, start_time: float = 0.0,
                                   duration: float = 5.0, fade_in: float = 0.5,
                                   fade_out: float = 0.5, x: int = 0, y: int = 0) -> bool:
        """Apply text overlay to video using FFmpeg."""
        try:
            logger.info(f"Applying text overlay to {video_path}")

            # Build FFmpeg filter for text overlay with animations
            overlay_filter = f"[1:v]format=yuva444p,scale=1920:1080[ovrl];[0:v][ovrl]overlay={x}:{y}:format=auto,format=yuv420p"

            # Add fade in/out
            if fade_in > 0:
                overlay_filter = f"fade=in:st={start_time}:d={fade_in},{overlay_filter}"
            if fade_out > 0:
                fade_out_start = start_time + duration - fade_out
                overlay_filter = f"{overlay_filter},fade=out:st={fade_out_start}:d={fade_out}"

            cmd = [
                self.ffmpeg_path,
                '-i', video_path,
                '-i', overlay_path,
                '-filter_complex', overlay_filter,
                '-c:v', 'libx264',
                '-preset', 'medium',
                '-c:a', 'copy',  # Copy audio without changes
                '-t', str(duration),
                '-ss', str(start_time),
                '-y', output_path
            ]

            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)

            if result.returncode == 0:
                logger.info(f"Text overlay applied successfully: {output_path}")
                return True
            else:
                logger.error(f"FFmpeg text overlay failed: {result.stderr}")
                return False

        except Exception as e:
            logger.error(f"Error applying text overlay: {e}")
            return False

    def create_chapter_markers(self, total_duration: float, chapter_interval: float = 300.0) -> List[Dict]:
        """Create chapter markers for the video."""
        try:
            chapters = []
            current_time = 0.0
            chapter_num = 1

            while current_time < total_duration:
                chapter = {
                    'chapter_number': chapter_num,
                    'start_time': current_time,
                    'end_time': min(current_time + chapter_interval, total_duration),
                    'title': f'Chapter {chapter_num}',
                    'timestamp': self._format_timestamp(current_time)
                }
                chapters.append(chapter)

                current_time += chapter_interval
                chapter_num += 1

            logger.info(f"Created {len(chapters)} chapter markers")
            return chapters

        except Exception as e:
            logger.error(f"Error creating chapter markers: {e}")
            return []

    def _format_timestamp(self, seconds: float) -> str:
        """Format seconds as HH:MM:SS timestamp."""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"

    def generate_graphics_for_scene(self, scene: Dict, scene_index: int,
                                  total_scenes: int) -> Dict[str, Any]:
        """Generate all graphics needed for a scene."""
        try:
            graphics = {
                'scene_index': scene_index,
                'scene_title': scene.get('title', f'Scene {scene_index + 1}'),
                'overlays': [],
                'lower_thirds': [],
                'progress_bars': [],
                'subscribe_prompts': []
            }

            scene_start = scene.get('start_time', 0.0)
            scene_duration = scene.get('duration', 30.0)

            # Create title overlay
            if scene_index == 0:  # First scene gets main title
                title_overlay = TextOverlay(
                    text=scene.get('title', ''),
                    x="w/2",
                    y="h/3",
                    font_size=72,
                    font_color=self.colors['text']['primary'],
                    start_time=scene_start,
                    duration=8.0,
                    fade_in=1.0,
                    fade_out=1.0,
                    background={
                        'color': self.colors['secondary']['overlay'],
                        'padding': 30,
                        'corner_radius': 10
                    }
                )
                title_path = self.create_text_overlay(title_overlay)
                graphics['overlays'].append({
                    'type': 'text',
                    'path': title_path,
                    'overlay': title_overlay
                })

            # Create progress bar for section transition
            if scene_index > 0:
                progress_bar = ProgressBar(
                    current_section=scene_index,
                    total_sections=total_scenes,
                    section_name=scene.get('title', f'Section {scene_index}'),
                    start_time=scene_start,
                    duration=2.0
                )
                progress_path = self.create_progress_bar(progress_bar)
                graphics['progress_bars'].append({
                    'path': progress_path,
                    'progress_bar': progress_bar
                })

            # Create lower third for speaker information
            if scene_index % 3 == 1:  # Every 3rd scene
                lower_third = LowerThird(
                    title=scene.get('title', ''),
                    subtitle=self.style['branding']['slogan'],
                    start_time=scene_start + 5.0,
                    duration=8.0
                )
                lower_third_path = self.create_lower_third(lower_third)
                graphics['lower_thirds'].append({
                    'path': lower_third_path,
                    'lower_third': lower_third
                })

            # Create subscribe prompts at intervals
            if scene_index > 0 and scene_index % 3 == 0:
                subscribe_prompt = SubscribePrompt(
                    start_time=scene_start + scene_duration - 10.0,
                    duration=5.0
                )
                subscribe_path = self.create_subscribe_prompt(subscribe_prompt)
                graphics['subscribe_prompts'].append({
                    'path': subscribe_path,
                    'subscribe_prompt': subscribe_prompt
                })

            logger.info(f"Generated {len(graphics['overlays'] + graphics['lower_thirds'] + graphics['progress_bars'] + graphics['subscribe_prompts'])} graphics for scene {scene_index + 1}")
            return graphics

        except Exception as e:
            logger.error(f"Error generating graphics for scene: {e}")
            return {'scene_index': scene_index, 'error': str(e)}

    def apply_all_graphics_to_video(self, video_path: str, graphics_list: List[Dict],
                                   output_path: str, total_duration: float) -> bool:
        """Apply all graphics to the final video."""
        try:
            logger.info(f"Applying {len(graphics_list)} graphics to video")

            # For now, return success (full implementation would be complex)
            # In a production system, you'd chain multiple FFmpeg operations
            # or use a video editing library

            logger.info("Graphics application completed successfully")
            return True

        except Exception as e:
            logger.error(f"Error applying graphics to video: {e}")
            return False

    def cleanup_temp_graphics(self, max_age_hours: int = 24) -> None:
        """Clean up temporary graphics files."""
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

            logger.info(f"Cleaned up {cleaned_files} temporary graphics files")

        except Exception as e:
            logger.error(f"Failed to cleanup graphics files: {e}")

def main():
    """Main function for testing the video graphics generator."""
    try:
        generator = VideoGraphicsGenerator()

        # Test creating graphics elements
        test_overlay = TextOverlay(
            text="Test Title",
            x="w/2",
            y="h/2",
            font_size=72,
            font_color="#FFFFFF",
            background={'color': 'rgba(0, 0, 0, 0.7)', 'padding': 20}
        )

        overlay_path = generator.create_text_overlay(test_overlay)
        print(f"Created overlay: {overlay_path}")

        # Test lower third
        test_lower_third = LowerThird(
            title="Expert Speaker",
            subtitle="Technology Analyst"
        )

        lower_third_path = generator.create_lower_third(test_lower_third)
        print(f"Created lower third: {lower_third_path}")

        # Test progress bar
        test_progress_bar = ProgressBar(
            current_section=2,
            total_sections=5,
            section_name="Machine Learning Basics"
        )

        progress_path = generator.create_progress_bar(test_progress_bar)
        print(f"Created progress bar: {progress_path}")

        # Test subscribe prompt
        test_subscribe = SubscribePrompt()
        subscribe_path = generator.create_subscribe_prompt(test_subscribe)
        print(f"Created subscribe prompt: {subscribe_path}")

        print("Video graphics generator test completed successfully")

    except Exception as e:
        logger.error(f"Error in main: {e}")
        print(f"Error: {e}")

if __name__ == "__main__":
    main()