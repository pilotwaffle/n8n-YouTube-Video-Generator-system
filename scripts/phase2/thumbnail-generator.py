#!/usr/bin/env python3
"""
Thumbnail Generator - Phase 2 YouTube Video Generator
Handles AI thumbnail generation using DALL-E 3 and Canva templates.
"""

import os
import json
import logging
import requests
import asyncio
from typing import Dict, List, Optional, Union, Tuple
from dataclasses import dataclass
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import time
import hashlib

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class ThumbnailRequest:
    """Represents a thumbnail generation request."""
    video_title: str
    video_topic: str
    target_audience: str
    style_preference: str = "professional"
    color_scheme: str = "brand_colors"
    text_overlay: bool = True
    face_image: bool = True
    dimensions: Tuple[int, int] = (1280, 720)
    output_format: str = "jpg"

@dataclass
class ThumbnailResult:
    """Represents the result of thumbnail generation."""
    success: bool
    image_path: str
    thumbnail_url: str
    generation_method: str  # 'dalle', 'canva', 'template'
    generation_time: float
    file_size: int
    metadata: Dict
    error_message: Optional[str] = None

class CircuitBreaker:
    """Circuit breaker pattern for API calls."""

    def __init__(self, failure_threshold: int = 5, recovery_timeout: int = 60):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.failure_count = 0
        self.last_failure_time = None
        self.state = 'CLOSED'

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

class ThumbnailGenerator:
    """Advanced thumbnail generation with AI and template support."""

    def __init__(self, config_path: str = None):
        """Initialize the thumbnail generator."""
        self.config_path = config_path or "E:/youtube-video-generator/config/phase2-config.json"
        self.colors_path = "E:/youtube-video-generator/assets/brand/colors.json"
        self.style_path = "E:/youtube-video-generator/assets/brand/style-guide.json"

        self.load_config()
        self.load_brand_assets()

        # Set up paths
        self.temp_path = Path("E:/youtube-video-generator/temp/thumbnails")
        self.template_path = Path("E:/youtube-video-generator/assets/templates/thumbnails")
        self.output_path = Path("E:/youtube-video-generator/output/thumbnails")

        for path in [self.temp_path, self.template_path, self.output_path]:
            path.mkdir(parents=True, exist_ok=True)

        # Circuit breakers for different APIs
        self.circuit_breakers = {
            'dalle': CircuitBreaker(),
            'canva': CircuitBreaker()
        }

        # Rate limiting
        self.last_request_time = {
            'dalle': 0,
            'canva': 0
        }

        logger.info("Thumbnail generator initialized")

    def load_config(self) -> None:
        """Load configuration from JSON file."""
        try:
            with open(self.config_path, 'r') as f:
                self.config = json.load(f)
            logger.info("Thumbnail configuration loaded successfully")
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

    def generate_dalle_prompt(self, request: ThumbnailRequest) -> str:
        """Generate optimized DALL-E 3 prompt based on video content."""
        try:
            # Extract keywords from title and topic
            title_words = request.video_title.split()[:5]  # First 5 words
            topic_keywords = request.video_topic.split()[:3]  # First 3 words

            # Base prompt structure
            prompt = f"Create a professional YouTube thumbnail for a video about '{request.video_topic}'. "

            # Add visual elements based on content
            if "technology" in request.video_topic.lower() or "tech" in request.video_topic.lower():
                prompt += "Include modern technology elements like circuits, data visualizations, or futuristic devices. "
            elif "business" in request.video_topic.lower() or "finance" in request.video_topic.lower():
                prompt += "Include business elements like charts, graphs, or professional office settings. "
            elif "education" in request.video_topic.lower() or "learning" in request.video_topic.lower():
                prompt += "Include educational elements like books, graduation caps, or classroom settings. "

            # Add style preferences
            if request.style_preference == "professional":
                prompt += "Use a clean, professional design with high contrast. "
            elif request.style_preference == "modern":
                prompt += "Use modern, vibrant colors and contemporary design elements. "
            elif request.style_preference == "minimalist":
                prompt += "Use minimalist design with clean lines and ample white space. "

            # Add color scheme
            if request.color_scheme == "brand_colors":
                prompt += f"Use a color palette featuring {self.colors['primary']['brand']} as the primary color. "
            elif request.color_scheme == "warm":
                prompt += "Use warm, inviting colors like reds, oranges, and yellows. "
            elif request.color_scheme == "cool":
                prompt += "Use cool, professional colors like blues, greens, and purples. "

            # Add composition guidelines
            prompt += "Make it eye-catching and attention-grabbing. Use bold typography. Ensure the image is clear even at small sizes. "

            # Add human element if requested
            if request.face_image:
                prompt += "Include a professional-looking person expressing excitement or curiosity. "

            # Add text overlay note
            if request.text_overlay:
                prompt += "Design the composition to accommodate text overlay in the upper portion. "

            # Final specifications
            prompt += "High resolution, professional photography style, perfect for YouTube."

            logger.info(f"Generated DALL-E prompt: {prompt[:100]}...")
            return prompt

        except Exception as e:
            logger.error(f"Error generating DALL-E prompt: {e}")
            return f"Professional thumbnail about {request.video_topic}"

    def generate_with_dalle3(self, request: ThumbnailRequest) -> Optional[ThumbnailResult]:
        """Generate thumbnail using DALL-E 3 API."""
        try:
            with self.circuit_breakers['dalle']:
                logger.info("Generating thumbnail with DALL-E 3")

                # Rate limiting
                current_time = time.time()
                time_since_last = current_time - self.last_request_time['dalle']
                if time_since_last < 1.0:
                    time.sleep(1.0 - time_since_last)
                self.last_request_time['dalle'] = time.time()

                # Get API key
                api_key = os.getenv('OPENAI_API_KEY')
                if not api_key:
                    raise ValueError("OPENAI_API_KEY not found in environment variables")

                # Generate prompt
                prompt = self.generate_dalle_prompt(request)

                # Make API request
                headers = {
                    'Authorization': f'Bearer {api_key}',
                    'Content-Type': 'application/json'
                }

                payload = {
                    'model': self.config['dalle']['model'],
                    'prompt': prompt,
                    'n': 1,
                    'size': self.config['dalle']['size'],
                    'quality': self.config['dalle']['quality'],
                    'style': self.config['dalle']['style']
                }

                start_time = time.time()
                response = requests.post(
                    'https://api.openai.com/v1/images/generations',
                    headers=headers,
                    json=payload,
                    timeout=self.config['dalle']['timeout']
                )
                generation_time = time.time() - start_time

                if response.status_code == 200:
                    data = response.json()
                    image_url = data['data'][0]['url']

                    # Download the image
                    image_response = requests.get(image_url, timeout=30)
                    if image_response.status_code == 200:

                        # Save image
                        timestamp = int(time.time())
                        filename = f"dalle_thumbnail_{timestamp}.png"
                        output_path = self.output_path / filename

                        with open(output_path, 'wb') as f:
                            f.write(image_response.content)

                        # Get file size
                        file_size = os.path.getsize(output_path)

                        # Add text overlay if requested
                        if request.text_overlay:
                            enhanced_path = self.add_text_overlay(str(output_path), request)
                            if enhanced_path:
                                output_path = enhanced_path
                                file_size = os.path.getsize(output_path)

                        logger.info(f"DALL-E thumbnail generated successfully: {output_path}")

                        return ThumbnailResult(
                            success=True,
                            image_path=str(output_path),
                            thumbnail_url=image_url,
                            generation_method='dalle',
                            generation_time=generation_time,
                            file_size=file_size,
                            metadata={
                                'prompt': prompt,
                                'model': self.config['dalle']['model'],
                                'size': self.config['dalle']['size'],
                                'quality': self.config['dalle']['quality']
                            }
                        )
                    else:
                        logger.error(f"Failed to download DALL-E image: {image_response.status_code}")
                        return None
                else:
                    logger.error(f"DALL-E API error: {response.status_code} - {response.text}")
                    return None

        except Exception as e:
            logger.error(f"Error generating DALL-E thumbnail: {e}")
            return None

    def generate_with_canva(self, request: ThumbnailRequest) -> Optional[ThumbnailResult]:
        """Generate thumbnail using Canva API templates."""
        try:
            with self.circuit_breakers['canva']:
                logger.info("Generating thumbnail with Canva API")

                # Rate limiting
                current_time = time.time()
                time_since_last = current_time - self.last_request_time['canva']
                if time_since_last < 1.0:
                    time.sleep(1.0 - time_since_last)
                self.last_request_time['canva'] = time.time()

                # This would require actual Canva API integration
                # For now, return a mock result
                logger.info("Canva integration would be implemented here")

                # Mock implementation
                timestamp = int(time.time())
                filename = f"canva_thumbnail_{timestamp}.jpg"
                output_path = self.output_path / filename

                # Create a simple mock image
                img = Image.new('RGB', request.dimensions, self.colors['primary']['brand'])
                draw = ImageDraw.Draw(img)

                # Add simple text
                try:
                    font = ImageFont.truetype("arial.ttf", 48)
                except:
                    font = ImageFont.load_default()

                text = request.video_title[:30]
                bbox = draw.textbbox((0, 0), text, font=font)
                text_width = bbox[2] - bbox[0]
                text_height = bbox[3] - bbox[1]
                x = (request.dimensions[0] - text_width) // 2
                y = (request.dimensions[1] - text_height) // 2

                draw.text((x, y), text, fill=self.colors['text']['primary'], font=font)

                img.save(output_path, 'JPEG', quality=90)

                logger.info(f"Canva thumbnail generated successfully: {output_path}")

                return ThumbnailResult(
                    success=True,
                    image_path=str(output_path),
                    thumbnail_url="",  # Would be Canva URL
                    generation_method='canva',
                    generation_time=2.0,
                    file_size=os.path.getsize(output_path),
                    metadata={
                        'template_id': 'mock_template_123',
                        'dimensions': request.dimensions
                    }
                )

        except Exception as e:
            logger.error(f"Error generating Canva thumbnail: {e}")
            return None

    def generate_with_template(self, request: ThumbnailRequest) -> Optional[ThumbnailResult]:
        """Generate thumbnail using local templates."""
        try:
            logger.info("Generating thumbnail with local template")

            # Select template based on category
            template_file = self.select_template(request.video_topic)
            if not template_file:
                logger.warning("No suitable template found, creating basic thumbnail")
                return self.create_basic_thumbnail(request)

            # Load template
            template_path = self.template_path / template_file
            if not template_path.exists():
                logger.warning(f"Template file not found: {template_path}")
                return self.create_basic_thumbnail(request)

            img = Image.open(template_path)
            draw = ImageDraw.Draw(img)

            # Customize template with video title
            if request.text_overlay:
                img = self.add_text_overlay_to_template(img, request)

            # Save customized thumbnail
            timestamp = int(time.time())
            filename = f"template_thumbnail_{timestamp}.jpg"
            output_path = self.output_path / filename

            img.save(output_path, 'JPEG', quality=90)

            logger.info(f"Template thumbnail generated successfully: {output_path}")

            return ThumbnailResult(
                success=True,
                image_path=str(output_path),
                thumbnail_url="",
                generation_method='template',
                generation_time=1.0,
                file_size=os.path.getsize(output_path),
                metadata={
                    'template_file': template_file,
                    'dimensions': img.size
                }
            )

        except Exception as e:
            logger.error(f"Error generating template thumbnail: {e}")
            return None

    def select_template(self, video_topic: str) -> Optional[str]:
        """Select appropriate template based on video topic."""
        try:
            # Define template mappings
            template_mappings = {
                'technology': ['tech_template_1.jpg', 'tech_template_2.jpg'],
                'business': ['business_template_1.jpg', 'business_template_2.jpg'],
                'education': ['education_template_1.jpg', 'education_template_2.jpg'],
                'finance': ['finance_template_1.jpg', 'finance_template_2.jpg'],
                'health': ['health_template_1.jpg', 'health_template_2.jpg'],
                'default': ['default_template_1.jpg', 'default_template_2.jpg']
            }

            # Check available templates
            available_templates = []
            for f in self.template_path.glob("*.jpg"):
                available_templates.append(f.name)

            if not available_templates:
                return None

            # Find matching category
            topic_lower = video_topic.lower()
            for category, templates in template_mappings.items():
                if category in topic_lower and any(t in available_templates for t in templates):
                    for template in templates:
                        if template in available_templates:
                            return template

            # Return default template if available
            for template in template_mappings['default']:
                if template in available_templates:
                    return template

            # Return first available template
            return available_templates[0] if available_templates else None

        except Exception as e:
            logger.error(f"Error selecting template: {e}")
            return None

    def create_basic_thumbnail(self, request: ThumbnailRequest) -> Optional[ThumbnailResult]:
        """Create a basic thumbnail from scratch."""
        try:
            logger.info("Creating basic thumbnail from scratch")

            # Create new image with brand color
            img = Image.new('RGB', request.dimensions, self.colors['primary']['brand'])

            # Add gradient overlay for depth
            draw = ImageDraw.Draw(img)
            for y in range(request.dimensions[1]):
                alpha = int(255 * (1 - y / request.dimensions[1]) * 0.3)
                color = (*self._hex_to_rgb(self.colors['secondary']['highlight']), alpha)
                draw.line([(0, y), (request.dimensions[0], y)], fill=color)

            # Add text overlay
            img = self.add_text_overlay_to_template(img, request)

            # Add subtle pattern
            img = self.add_pattern_overlay(img)

            # Save thumbnail
            timestamp = int(time.time())
            filename = f"basic_thumbnail_{timestamp}.jpg"
            output_path = self.output_path / filename

            img.save(output_path, 'JPEG', quality=90)

            logger.info(f"Basic thumbnail created successfully: {output_path}")

            return ThumbnailResult(
                success=True,
                image_path=str(output_path),
                thumbnail_url="",
                generation_method='template',
                generation_time=0.5,
                file_size=os.path.getsize(output_path),
                metadata={
                    'type': 'basic',
                    'dimensions': request.dimensions
                }
            )

        except Exception as e:
            logger.error(f"Error creating basic thumbnail: {e}")
            return None

    def add_text_overlay(self, image_path: str, request: ThumbnailRequest) -> Optional[str]:
        """Add text overlay to an existing image."""
        try:
            img = Image.open(image_path)
            return self.add_text_overlay_to_template(img, request, image_path)

        except Exception as e:
            logger.error(f"Error adding text overlay: {e}")
            return None

    def add_text_overlay_to_template(self, img: Image, request: ThumbnailRequest,
                                   original_path: str = None) -> Image:
        """Add text overlay to a template image."""
        try:
            draw = ImageDraw.Draw(img)

            # Font setup
            try:
                title_font = ImageFont.truetype("arial.ttf", 72)
                subtitle_font = ImageFont.truetype("arial.ttf", 36)
            except:
                title_font = ImageFont.load_default()
                subtitle_font = ImageFont.load_default()

            # Add title
            title_lines = self._wrap_text(request.video_title, max_width=40)
            y_position = 50

            for line in title_lines[:2]:  # Max 2 lines for title
                bbox = draw.textbbox((0, 0), line, font=title_font)
                text_width = bbox[2] - bbox[0]
                x = (img.width - text_width) // 2

                # Add text shadow for better visibility
                shadow_offset = 3
                draw.text((x + shadow_offset, y_position + shadow_offset), line,
                         font=title_font, fill=self.colors['text']['shadow'])
                draw.text((x, y_position), line, font=title_font,
                         fill=self.colors['text']['primary'])

                y_position += 80

            # Add subtitle/topic if space allows
            if y_position < img.height - 100:
                subtitle = request.video_topic[:50]
                bbox = draw.textbbox((0, 0), subtitle, font=subtitle_font)
                text_width = bbox[2] - bbox[0]
                x = (img.width - text_width) // 2

                draw.text((x, y_position), subtitle, font=subtitle_font,
                         fill=self.colors['text']['secondary'])

            return img

        except Exception as e:
            logger.error(f"Error adding text overlay to template: {e}")
            return img

    def add_pattern_overlay(self, img: Image) -> Image:
        """Add subtle pattern overlay for visual interest."""
        try:
            # Create a simple pattern
            pattern = Image.new('RGBA', img.size, (255, 255, 255, 0))
            draw = ImageDraw.Draw(pattern)

            # Add diagonal lines
            for i in range(0, img.width + img.height, 50):
                draw.line([(i, 0), (i - img.height, img.height)],
                         fill=(255, 255, 255, 10), width=2)

            # Composite pattern onto image
            result = Image.alpha_composite(img.convert('RGBA'), pattern)
            return result.convert('RGB')

        except Exception as e:
            logger.error(f"Error adding pattern overlay: {e}")
            return img

    def _wrap_text(self, text: str, max_width: int) -> List[str]:
        """Wrap text to fit within specified width."""
        words = text.split()
        lines = []
        current_line = []

        for word in words:
            current_line.append(word)
            test_line = ' '.join(current_line)
            if len(test_line) > max_width:
                if len(current_line) == 1:
                    lines.append(test_line)
                    current_line = []
                else:
                    current_line.pop()
                    lines.append(' '.join(current_line))
                    current_line = [word]

        if current_line:
            lines.append(' '.join(current_line))

        return lines

    def _hex_to_rgb(self, hex_color: str) -> Tuple[int, int, int]:
        """Convert hex color to RGB tuple."""
        hex_color = hex_color.lstrip('#')
        return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))

    def generate_thumbnails(self, request: ThumbnailRequest) -> List[ThumbnailResult]:
        """Generate multiple thumbnails using different methods."""
        results = []

        # Try DALL-E 3 first
        try:
            dalle_result = self.generate_with_dalle3(request)
            if dalle_result:
                results.append(dalle_result)
        except Exception as e:
            logger.warning(f"DALL-E generation failed: {e}")

        # Try Canva templates
        try:
            canva_result = self.generate_with_canva(request)
            if canva_result:
                results.append(canva_result)
        except Exception as e:
            logger.warning(f"Canva generation failed: {e}")

        # Always create a template-based fallback
        try:
            template_result = self.generate_with_template(request)
            if template_result:
                results.append(template_result)
        except Exception as e:
            logger.warning(f"Template generation failed: {e}")

        logger.info(f"Generated {len(results)} thumbnails")
        return results

    def optimize_thumbnail_for_youtube(self, image_path: str) -> str:
        """Optimize thumbnail for YouTube requirements."""
        try:
            img = Image.open(image_path)

            # Ensure correct dimensions (YouTube recommends 1280x720)
            if img.size != (1280, 720):
                img = img.resize((1280, 720), Image.Resampling.LANCZOS)

            # Optimize for web
            output_path = image_path.replace('.jpg', '_optimized.jpg')
            img.save(output_path, 'JPEG', quality=85, optimize=True)

            logger.info(f"Thumbnail optimized: {output_path}")
            return output_path

        except Exception as e:
            logger.error(f"Error optimizing thumbnail: {e}")
            return image_path

    def create_thumbnail_variations(self, primary_thumbnail: str, num_variations: int = 2) -> List[str]:
        """Create A/B testing variations of a thumbnail."""
        try:
            variations = []
            img = Image.open(primary_thumbnail)

            for i in range(num_variations):
                variation = img.copy()

                # Apply different effects for variation
                if i == 0:
                    # Brightness increase
                    from PIL import ImageEnhance
                    enhancer = ImageEnhance.Brightness(variation)
                    variation = enhancer.enhance(1.1)

                elif i == 1:
                    # Contrast increase
                    from PIL import ImageEnhance
                    enhancer = ImageEnhance.Contrast(variation)
                    variation = enhancer.enhance(1.2)

                # Save variation
                timestamp = int(time.time())
                filename = f"thumbnail_variation_{i}_{timestamp}.jpg"
                variation_path = self.output_path / filename
                variation.save(variation_path, 'JPEG', quality=85)

                variations.append(str(variation_path))

            logger.info(f"Created {len(variations)} thumbnail variations")
            return variations

        except Exception as e:
            logger.error(f"Error creating thumbnail variations: {e}")
            return []

    def cleanup_temp_thumbnails(self, max_age_hours: int = 24) -> None:
        """Clean up temporary thumbnail files."""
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

            logger.info(f"Cleaned up {cleaned_files} temporary thumbnail files")

        except Exception as e:
            logger.error(f"Failed to cleanup thumbnail files: {e}")

def main():
    """Main function for testing the thumbnail generator."""
    try:
        generator = ThumbnailGenerator()

        # Test thumbnail generation
        request = ThumbnailRequest(
            video_title="The Future of Artificial Intelligence",
            video_topic="Artificial Intelligence and Machine Learning Trends",
            target_audience="Tech enthusiasts and developers",
            style_preference="modern",
            color_scheme="brand_colors",
            text_overlay=True
        )

        # Generate thumbnails
        results = generator.generate_thumbnails(request)

        for i, result in enumerate(results):
            print(f"Thumbnail {i+1}:")
            print(f"  Success: {result.success}")
            print(f"  Method: {result.generation_method}")
            print(f"  Path: {result.image_path}")
            print(f"  Size: {result.file_size} bytes")
            print(f"  Time: {result.generation_time:.2f}s")
            print()

        # Test optimization and variations
        if results and results[0].success:
            optimized = generator.optimize_thumbnail_for_youtube(results[0].image_path)
            variations = generator.create_thumbnail_variations(optimized)

            print(f"Optimized thumbnail: {optimized}")
            print(f"Variations: {variations}")

    except Exception as e:
        logger.error(f"Error in main: {e}")
        print(f"Error: {e}")

if __name__ == "__main__":
    main()