#!/usr/bin/env python3
"""
Thumbnail Generator - Phase 2 YouTube Video Generator (Fixed Version)
Handles DALL-E 3 API integration, Canva templates, and thumbnail enhancement.
Designed to handle missing dependencies gracefully.
"""

import os
import json
import logging
import requests
import time
import tempfile
import hashlib
from typing import Dict, List, Optional, Union, Tuple
from dataclasses import dataclass
from pathlib import Path
from abc import ABC, abstractmethod

# Try to import optional dependencies
try:
    from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageFilter
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

try:
    import cv2
    import numpy as np
    OPENCV_AVAILABLE = True
except ImportError:
    OPENCV_AVAILABLE = False

try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class ThumbnailVariant:
    """Represents a thumbnail variant for A/B testing."""
    variant_id: str
    image_path: str
    prompt: str
    style: str
    elements: List[str]
    ctr_score: float = 0.0
    engagement_prediction: float = 0.0
    brand_consistency_score: float = 0.0

@dataclass
class ThumbnailRequest:
    """Represents a thumbnail generation request."""
    video_title: str
    video_topic: str
    target_audience: str
    keywords: List[str]
    mood: str = "professional"
    style: str = "minimalist"
    variants: int = 3

class ThumbnailGenerator:
    """Advanced thumbnail generation system with AI integration."""

    def __init__(self, config_path: str = None):
        """Initialize the thumbnail generator with configuration."""
        self.config_path = config_path or "E:/youtube-video-generator/config/phase2-config.json"
        self.load_config()

        # Set up paths
        self.temp_path = Path("E:/youtube-video-generator/temp/thumbnails")
        self.output_path = Path("E:/youtube-video-generator/output/thumbnails")
        self.templates_path = Path("E:/youtube-video-generator/assets/templates/thumbnails")
        self.brand_path = Path("E:/youtube-video-generator/assets/brand")

        # Create directories
        self.temp_path.mkdir(parents=True, exist_ok=True)
        self.output_path.mkdir(parents=True, exist_ok=True)

        # Load brand assets
        self.load_brand_assets()

        # Initialize APIs
        self.openai_client = self._init_openai()
        self.canva_client = self._init_canva()

        logger.info("Thumbnail generator initialized")

    def load_config(self) -> None:
        """Load configuration from JSON file."""
        try:
            with open(self.config_path, 'r') as f:
                self.config = json.load(f)
            self.dalle_config = self.config.get('dalle', {})
            self.canva_config = self.config.get('canva', {})
            logger.info("Thumbnail configuration loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load configuration: {e}")
            self.dalle_config = self._get_default_dalle_config()
            self.canva_config = self._get_default_canva_config()
            logger.info("Using default thumbnail configuration")

    def _get_default_dalle_config(self) -> Dict:
        """Get default DALL-E configuration."""
        return {
            "model": "dall-e-3",
            "size": "1792x1024",
            "quality": "standard",
            "style": "vivid",
            "max_tokens": 4000,
            "timeout": 120,
            "retry_attempts": 3,
            "retry_delay": 10
        }

    def _get_default_canva_config(self) -> Dict:
        """Get default Canva configuration."""
        return {
            "base_url": "https://api.canva.com/v1",
            "timeout": 30,
            "retry_attempts": 3,
            "retry_delay": 5
        }

    def _init_openai(self):
        """Initialize OpenAI client."""
        try:
            if not OPENAI_AVAILABLE:
                logger.warning("OpenAI library not available, using mock DALL-E")
                return None

            api_key = os.getenv('OPENAI_API_KEY')
            if not api_key:
                logger.warning("OPENAI_API_KEY not found, using mock DALL-E")
                return None

            return openai.OpenAI(api_key=api_key)

        except Exception as e:
            logger.error(f"Failed to initialize OpenAI client: {e}")
            return None

    def _init_canva(self):
        """Initialize Canva client (mock implementation)."""
        # Canva API integration would go here
        # For now, return None to indicate mock mode
        return None

    def load_brand_assets(self) -> None:
        """Load brand colors and style guide for thumbnails."""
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
            "highlight": "#FFD93D"
        }

    def _get_default_style_guide(self) -> Dict:
        """Get default style guide."""
        return {
            "typography": {
                "font_family": "Arial",
                "title_font_size": 72,
                "subtitle_font_size": 36
            },
            "layout": {
                "title_position": "center",
                "margin": 40,
                "border_radius": 12
            }
        }

    def generate_dalle_prompt(self, request: ThumbnailRequest) -> str:
        """Generate an optimized DALL-E prompt based on the request."""
        try:
            # Extract key elements
            main_topic = request.video_topic.lower()
            keywords = [k.lower() for k in request.keywords[:5]]  # Limit to 5 keywords

            # Build base prompt
            prompt_parts = [
                f"YouTube thumbnail for: {request.video_title}",
                f"Topic: {main_topic}",
                f"Style: {request.style}, {request.mood}"
            ]

            # Add specific elements based on topic
            if any(word in main_topic for word in ['tech', 'software', 'coding', 'programming']):
                prompt_parts.append("modern technology theme, clean interface, digital elements")
            elif any(word in main_topic for word in ['business', 'entrepreneur', 'startup']):
                prompt_parts.append("professional business setting, success imagery, motivation")
            elif any(word in main_topic for word in ['science', 'research', 'study']):
                prompt_parts.append("scientific illustration, data visualization, academic theme")
            elif any(word in main_topic for word in ['health', 'fitness', 'wellness']):
                prompt_parts.append("healthy lifestyle, vibrant colors, active imagery")

            # Add brand colors
            primary_color = self.brand_colors.get("primary", "#FF6B6B")
            secondary_color = self.brand_colors.get("secondary", "#4ECDC4")

            prompt_parts.extend([
                f"brand colors: {primary_color} and {secondary_color}",
                "high contrast, eye-catching, professional design",
                "minimalist text overlay, clear typography",
                "square format suitable for YouTube thumbnail"
            ])

            # Combine prompt
            prompt = ". ".join(prompt_parts)

            # Limit prompt length for DALL-E
            if len(prompt) > 1000:
                prompt = prompt[:997] + "..."

            logger.info(f"Generated DALL-E prompt: {prompt[:100]}...")
            return prompt

        except Exception as e:
            logger.error(f"Error generating DALL-E prompt: {e}")
            return f"YouTube thumbnail about {request.video_topic}"

    def generate_dalle_image(self, prompt: str, variant_id: str) -> Optional[str]:
        """Generate an image using DALL-E 3 API."""
        try:
            if not self.openai_client:
                logger.warning("OpenAI client not available, using mock image generation")
                return self._generate_mock_image(prompt, variant_id)

            logger.info(f"Generating DALL-E image for variant: {variant_id}")

            response = self.openai_client.images.generate(
                model=self.dalle_config.get("model", "dall-e-3"),
                prompt=prompt,
                size=self.dalle_config.get("size", "1792x1024"),
                quality=self.dalle_config.get("quality", "standard"),
                style=self.dalle_config.get("style", "vivid"),
                n=1
            )

            image_url = response.data[0].url

            # Download the image
            output_path = os.path.join(self.temp_path, f"dalle_{variant_id}_{int(time.time())}.png")

            img_response = requests.get(image_url, timeout=60)
            img_response.raise_for_status()

            with open(output_path, 'wb') as f:
                f.write(img_response.content)

            logger.info(f"DALL-E image generated: {output_path}")
            return output_path

        except Exception as e:
            logger.error(f"Error generating DALL-E image: {e}")
            return self._generate_mock_image(prompt, variant_id)

    def _generate_mock_image(self, prompt: str, variant_id: str) -> str:
        """Generate a mock image for testing purposes."""
        try:
            if PIL_AVAILABLE:
                # Create a simple colored rectangle as mock thumbnail
                width, height = 1280, 720
                image = Image.new('RGB', (width, height),
                                color=self.hex_to_rgb(self.brand_colors["primary"]))

                draw = ImageDraw.Draw(image)

                # Add text
                try:
                    font = ImageFont.load_default()
                    title_font = font.font_variant(size=48, weight="bold")
                except:
                    title_font = ImageFont.load_default()

                # Add title text
                title = prompt.split("YouTube thumbnail for:")[-1].strip()[:50]
                title_bbox = draw.textbbox((0, 0), title, font=title_font)
                title_width = title_bbox[2] - title_bbox[0]
                title_height = title_bbox[3] - title_bbox[1]

                title_x = (width - title_width) // 2
                title_y = (height - title_height) // 2

                draw.text((title_x, title_y), title, font=title_font,
                         fill=(255, 255, 255))

                # Save mock image
                output_path = os.path.join(self.temp_path, f"mock_{variant_id}_{int(time.time())}.png")
                image.save(output_path, 'PNG')

                logger.info(f"Mock image generated: {output_path}")
                return output_path
            else:
                # Create a text file as mock output
                output_path = os.path.join(self.temp_path, f"mock_{variant_id}_{int(time.time())}.txt")
                with open(output_path, 'w') as f:
                    f.write(f"Mock Thumbnail Image:\nPrompt: {prompt}\nVariant: {variant_id}")
                return output_path

        except Exception as e:
            logger.error(f"Error generating mock image: {e}")
            return ""

    def hex_to_rgb(self, hex_color: str) -> Tuple[int, int, int]:
        """Convert hex color to RGB tuple."""
        try:
            hex_color = hex_color.lstrip('#')
            return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        except:
            return (255, 255, 255)

    def apply_text_overlay(self, image_path: str, title: str, subtitle: str = None) -> str:
        """Apply text overlay to thumbnail image."""
        try:
            if not PIL_AVAILABLE:
                logger.warning("PIL not available, skipping text overlay")
                return image_path

            # Open image
            image = Image.open(image_path)

            # Ensure image is in RGB mode
            if image.mode != 'RGB':
                image = image.convert('RGB')

            draw = ImageDraw.Draw(image)

            # Add semi-transparent overlay for better text readability
            overlay = Image.new('RGBA', image.size, (0, 0, 0, 100))
            image = Image.alpha_composite(image.convert('RGBA'), overlay)
            image = image.convert('RGB')

            # Load fonts
            try:
                font = ImageFont.load_default()
                title_font = font.font_variant(size=72, weight="bold")
                subtitle_font = font.font_variant(size=36)
            except:
                title_font = ImageFont.load_default()
                subtitle_font = ImageFont.load_default()

            # Add title
            title_bbox = draw.textbbox((0, 0), title, font=title_font)
            title_width = title_bbox[2] - title_bbox[0]
            title_height = title_bbox[3] - title_bbox[1]

            title_x = (image.width - title_width) // 2
            title_y = image.height - 150  # Position near bottom

            # Add text shadow for better readability
            shadow_offset = 3
            draw.text((title_x + shadow_offset, title_y + shadow_offset), title,
                     font=title_font, fill=(0, 0, 0))
            draw.text((title_x, title_y), title, font=title_font,
                     fill=(255, 255, 255))

            # Add subtitle if provided
            if subtitle:
                subtitle_bbox = draw.textbbox((0, 0), subtitle, font=subtitle_font)
                subtitle_width = subtitle_bbox[2] - subtitle_bbox[0]

                subtitle_x = (image.width - subtitle_width) // 2
                subtitle_y = title_y + title_height + 10

                draw.text((subtitle_x + shadow_offset, subtitle_y + shadow_offset), subtitle,
                         font=subtitle_font, fill=(0, 0, 0))
                draw.text((subtitle_x, subtitle_y), subtitle,
                         font=subtitle_font, fill=(255, 255, 255))

            # Save enhanced thumbnail
            enhanced_path = image_path.replace('.png', '_enhanced.png')
            image.save(enhanced_path, 'JPEG', quality=95)

            logger.info(f"Text overlay applied: {enhanced_path}")
            return enhanced_path

        except Exception as e:
            logger.error(f"Error applying text overlay: {e}")
            return image_path

    def enhance_thumbnail_quality(self, image_path: str) -> str:
        """Enhance thumbnail quality with filters and adjustments."""
        try:
            if not PIL_AVAILABLE:
                logger.warning("PIL not available, skipping thumbnail enhancement")
                return image_path

            image = Image.open(image_path)

            # Enhance contrast
            enhancer = ImageEnhance.Contrast(image)
            image = enhancer.enhance(1.2)

            # Enhance color saturation
            enhancer = ImageEnhance.Color(image)
            image = enhancer.enhance(1.1)

            # Enhance sharpness
            enhancer = ImageEnhance.Sharpness(image)
            image = enhancer.enhance(1.1)

            # Save enhanced image
            enhanced_path = image_path.replace('.png', '_enhanced_quality.png')
            image.save(enhanced_path, 'JPEG', quality=95, optimize=True)

            logger.info(f"Thumbnail quality enhanced: {enhanced_path}")
            return enhanced_path

        except Exception as e:
            logger.error(f"Error enhancing thumbnail quality: {e}")
            return image_path

    def generate_thumbnail_variants(self, request: ThumbnailRequest) -> List[ThumbnailVariant]:
        """Generate multiple thumbnail variants for A/B testing."""
        try:
            variants = []

            for i in range(request.variants):
                variant_id = f"variant_{i+1}_{int(time.time())}"

                # Generate different prompts for each variant
                if i == 0:
                    # Primary variant: main topic focus
                    prompt = self.generate_dalle_prompt(request)
                elif i == 1:
                    # Secondary variant: audience-focused
                    modified_request = ThumbnailRequest(
                        video_title=f"{request.target_audience}: {request.video_title}",
                        video_topic=request.video_topic,
                        target_audience=request.target_audience,
                        keywords=request.keywords,
                        mood=request.mood,
                        style=request.style
                    )
                    prompt = self.generate_dalle_prompt(modified_request)
                else:
                    # Additional variant: keyword-focused
                    keyword_title = f"{', '.join(request.keywords[:3])}: {request.video_title}"
                    modified_request = ThumbnailRequest(
                        video_title=keyword_title,
                        video_topic=request.video_topic,
                        target_audience=request.target_audience,
                        keywords=request.keywords,
                        mood=request.mood,
                        style=request.style
                    )
                    prompt = self.generate_dalle_prompt(modified_request)

                # Generate image
                image_path = self.generate_dalle_image(prompt, variant_id)

                if image_path and os.path.exists(image_path):
                    # Apply text overlay
                    enhanced_path = self.apply_text_overlay(image_path, request.video_title)

                    # Enhance quality
                    final_path = self.enhance_thumbnail_quality(enhanced_path)

                    # Create variant object
                    variant = ThumbnailVariant(
                        variant_id=variant_id,
                        image_path=final_path,
                        prompt=prompt,
                        style=request.style,
                        elements=["title", "background", "text_overlay"],
                        ctr_score=0.0,  # Would be calculated after actual use
                        engagement_prediction=0.0,  # Would be calculated by ML model
                        brand_consistency_score=self._calculate_brand_consistency(final_path)
                    )

                    variants.append(variant)

            logger.info(f"Generated {len(variants)} thumbnail variants")
            return variants

        except Exception as e:
            logger.error(f"Error generating thumbnail variants: {e}")
            return []

    def _calculate_brand_consistency(self, image_path: str) -> float:
        """Calculate brand consistency score (simplified)."""
        try:
            # This is a simplified calculation
            # In production, you'd analyze actual image colors and compare to brand palette
            return 0.85  # Mock score
        except:
            return 0.0

    def select_best_thumbnail(self, variants: List[ThumbnailVariant]) -> Optional[ThumbnailVariant]:
        """Select the best thumbnail variant based on multiple criteria."""
        try:
            if not variants:
                return None

            # Calculate综合 scores
            best_variant = None
            best_score = 0.0

            for variant in variants:
                # Weight the different factors
                score = (
                    variant.brand_consistency_score * 0.4 +
                    variant.ctr_score * 0.3 +
                    variant.engagement_prediction * 0.3
                )

                if score > best_score:
                    best_score = score
                    best_variant = variant

            logger.info(f"Selected best thumbnail: {best_variant.variant_id} (score: {best_score:.2f})")
            return best_variant

        except Exception as e:
            logger.error(f"Error selecting best thumbnail: {e}")
            return variants[0] if variants else None

    def create_basic_thumbnail(self, title: str, background_color: str = None) -> str:
        """Create a basic thumbnail with text overlay."""
        try:
            if not PIL_AVAILABLE:
                return self._create_mock_basic_thumbnail(title)

            # Create thumbnail
            width, height = 1280, 720
            bg_color = background_color or self.brand_colors.get("primary", "#FF6B6B")

            image = Image.new('RGB', (width, height), color=self.hex_to_rgb(bg_color))
            draw = ImageDraw.Draw(image)

            # Add title text
            try:
                font = ImageFont.load_default()
                title_font = font.font_variant(size=72, weight="bold")
            except:
                title_font = ImageFont.load_default()

            # Word wrap if title is too long
            words = title.split()
            lines = []
            current_line = []

            for word in words:
                current_line.append(word)
                test_line = ' '.join(current_line)
                bbox = draw.textbbox((0, 0), test_line, font=title_font)
                if bbox[2] - bbox[0] > width - 100:  # Leave margin
                    if len(current_line) > 1:
                        current_line.pop()
                        lines.append(' '.join(current_line))
                        current_line = [word]
                    else:
                        lines.append(test_line)
                        current_line = []

            if current_line:
                lines.append(' '.join(current_line))

            # Draw text
            y_offset = (height - len(lines) * 80) // 2
            for line in lines:
                bbox = draw.textbbox((0, 0), line, font=title_font)
                text_width = bbox[2] - bbox[0]
                x = (width - text_width) // 2

                # Text shadow
                draw.text((x + 3, y_offset + 3), line, font=title_font, fill=(0, 0, 0))
                draw.text((x, y_offset), line, font=title_font, fill=(255, 255, 255))

                y_offset += 80

            # Save thumbnail
            output_path = os.path.join(self.temp_path, f"basic_thumbnail_{int(time.time())}.jpg")
            image.save(output_path, 'JPEG', quality=95)

            logger.info(f"Basic thumbnail created: {output_path}")
            return output_path

        except Exception as e:
            logger.error(f"Error creating basic thumbnail: {e}")
            return self._create_mock_basic_thumbnail(title)

    def _create_mock_basic_thumbnail(self, title: str) -> str:
        """Create a mock basic thumbnail."""
        output_path = os.path.join(self.temp_path, f"mock_basic_thumbnail_{int(time.time())}.txt")
        with open(output_path, 'w') as f:
            f.write(f"Mock Basic Thumbnail:\nTitle: {title}")
        return output_path

def main():
    """Main function for testing the thumbnail generator."""
    try:
        generator = ThumbnailGenerator()

        print("Thumbnail generator initialized successfully")
        print(f"PIL available: {PIL_AVAILABLE}")
        print(f"OpenAI available: {OPENAI_AVAILABLE}")
        print(f"Brand colors: {generator.brand_colors}")

        # Test basic thumbnail creation
        basic_thumb = generator.create_basic_thumbnail(
            "Machine Learning Basics: A Complete Guide",
            background_color="#FF6B6B"
        )
        print(f"Basic thumbnail: {basic_thumb}")

        # Test DALL-E prompt generation
        request = ThumbnailRequest(
            video_title="Complete Guide to Machine Learning",
            video_topic="machine learning",
            target_audience="beginners",
            keywords=["AI", "neural networks", "data science", "programming"],
            mood="educational",
            style="modern"
        )

        prompt = generator.generate_dalle_prompt(request)
        print(f"Generated prompt: {prompt[:100]}...")

        # Test thumbnail variants generation
        variants = generator.generate_thumbnail_variants(request)
        print(f"Generated {len(variants)} thumbnail variants")

        for variant in variants:
            print(f"Variant {variant.variant_id}: {variant.image_path}")

        # Test best thumbnail selection
        if variants:
            best = generator.select_best_thumbnail(variants)
            print(f"Best thumbnail: {best.variant_id if best else 'None'}")

    except Exception as e:
        logger.error(f"Error in main: {e}")
        print(f"Error: {e}")

if __name__ == "__main__":
    main()