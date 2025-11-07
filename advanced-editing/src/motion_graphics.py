#!/usr/bin/env python3
"""
Motion Graphics System for YouTube Video Generator
Phase 4: Professional Video Effects and Animations
"""

import os
import json
import logging
import numpy as np
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Any
from pathlib import Path
import cv2
import PIL
from PIL import Image, ImageDraw, ImageFont
import moviepy.editor as mp
from moviepy.video.fx import resize, speedx
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from dataclasses import dataclass

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class MotionGraphicsTemplate:
    """Motion graphics template definition"""
    template_id: str
    name: str
    category: str
    description: str
    editable_fields: List[str]
    preview_url: str
    duration: float
    resolution: Tuple[int, int]
    animation_type: str

@dataclass
class AnimationKeyframe:
    """Animation keyframe definition"""
    time: float
    properties: Dict[str, Any]
    easing: str = "linear"

class MotionGraphicsEngine:
    """Advanced motion graphics and animation engine"""

    def __init__(self, config_path: str = None):
        self.config = self._load_config(config_path)
        self.templates = {}
        self.animations = {}
        self.effects_cache = {}

        # Initialize directories
        self.base_dir = Path(__file__).parent.parent
        self.templates_dir = self.base_dir / "templates"
        self.output_dir = self.base_dir / "output"
        self.assets_dir = self.base_dir / "assets"
        self.temp_dir = self.base_dir / "temp"

        self._ensure_directories()
        self._load_templates()
        self._load_fonts()

    def _load_config(self, config_path: str) -> Dict:
        """Load motion graphics configuration"""
        default_config = {
            "default_resolution": [1920, 1080],
            "default_fps": 30,
            "default_duration": 5.0,
            "render_quality": "high",
            "anti_aliasing": True,
            "background_color": "#000000",
            "default_font": "Arial",
            "max_text_length": 100,
            "supported_formats": ["mp4", "mov", "avi", "gif"],
            "animation_presets": {
                "fade_in": {"duration": 0.5, "easing": "ease-in"},
                "fade_out": {"duration": 0.5, "easing": "ease-out"},
                "slide_left": {"duration": 1.0, "easing": "ease-in-out"},
                "slide_right": {"duration": 1.0, "easing": "ease-in-out"},
                "zoom_in": {"duration": 0.8, "easing": "ease-out"},
                "bounce": {"duration": 1.2, "easing": "cubic-bezier(0.68, -0.55, 0.265, 1.55)"}
            },
            "color_schemes": {
                "professional": ["#2C3E50", "#3498DB", "#ECF0F1", "#E74C3C"],
                "vibrant": ["#FF6B6B", "#4ECDC4", "#45B7D1", "#FFA07A"],
                "dark": ["#1A1A2E", "#16213E", "#0F3460", "#E94560"],
                "nature": ["#2E7D32", "#66BB6A", "#A5D6A7", "#F1F8E9"]
            }
        }

        if config_path and os.path.exists(config_path):
            with open(config_path, 'r') as f:
                user_config = json.load(f)
                default_config.update(user_config)

        return default_config

    def _ensure_directories(self):
        """Ensure all required directories exist"""
        for directory in [self.templates_dir, self.output_dir, self.assets_dir, self.temp_dir]:
            directory.mkdir(parents=True, exist_ok=True)

    def _load_templates(self):
        """Load motion graphics templates"""
        # Built-in templates
        builtin_templates = {
            "text_reveal": MotionGraphicsTemplate(
                template_id="text_reveal",
                name="Text Reveal Animation",
                category="text",
                description="Animated text that reveals character by character",
                editable_fields=["text", "font_size", "color", "position", "animation_speed"],
                preview_url="",
                duration=3.0,
                resolution=(1920, 1080),
                animation_type="typewriter"
            ),
            "logo_intro": MotionGraphicsTemplate(
                template_id="logo_intro",
                name="Logo Introduction",
                category="branding",
                description="Animated logo introduction with particles",
                editable_fields=["logo_path", "company_name", "tagline", "colors"],
                preview_url="",
                duration=4.0,
                resolution=(1920, 1080),
                animation_type="particle"
            ),
            "transition_wipe": MotionGraphicsTemplate(
                template_id="transition_wipe",
                name="Wipe Transition",
                category="transition",
                description="Smooth wipe transition between scenes",
                editable_fields=["direction", "duration", "color"],
                preview_url="",
                duration=1.0,
                resolution=(1920, 1080),
                animation_type="wipe"
            ),
            "lower_third": MotionGraphicsTemplate(
                template_id="lower_third",
                name="Lower Third Graphics",
                category="information",
                description="Professional lower third with name and title",
                editable_fields=["name", "title", "colors", "position"],
                preview_url="",
                duration=5.0,
                resolution=(1920, 1080),
                animation_type="slide"
            ),
            "data_visualization": MotionGraphicsTemplate(
                template_id="data_visualization",
                name="Animated Data Visualization",
                category="data",
                description="Animated charts and graphs",
                editable_fields=["data", "chart_type", "colors", "animation_style"],
                preview_url="",
                duration=6.0,
                resolution=(1920, 1080),
                animation_type="chart"
            )
        }

        self.templates.update(builtin_templates)

        # Load custom templates from files
        for template_file in self.templates_dir.glob("*.json"):
            try:
                with open(template_file, 'r') as f:
                    template_data = json.load(f)
                    template = MotionGraphicsTemplate(**template_data)
                    self.templates[template.template_id] = template
                    logger.info(f"Loaded custom template: {template.name}")
            except Exception as e:
                logger.error(f"Error loading template {template_file}: {e}")

    def _load_fonts(self):
        """Load available fonts"""
        self.fonts = {
            "Arial": "arial.ttf",
            "Helvetica": "arial.ttf",  # Fallback
            "Times New Roman": "times.ttf",
            "Comic Sans MS": "comic.ttf",
            "Impact": "impact.ttf"
        }

    def create_text_animation(self, text: str, template_id: str = "text_reveal",
                            **kwargs) -> str:
        """Create animated text with specified template"""

        if template_id not in self.templates:
            raise ValueError(f"Template {template_id} not found")

        template = self.templates[template_id]

        # Prepare animation parameters
        params = {
            "text": text,
            "font_size": kwargs.get("font_size", 48),
            "color": kwargs.get("color", "#FFFFFF"),
            "position": kwargs.get("position", "center"),
            "animation_speed": kwargs.get("animation_speed", 1.0),
            "duration": kwargs.get("duration", template.duration)
        }

        # Generate animation
        if template.animation_type == "typewriter":
            return self._create_typewriter_animation(params)
        elif template.animation_type == "slide":
            return self._create_slide_animation(params)
        else:
            return self._create_fade_animation(params)

    def _create_typewriter_animation(self, params: Dict) -> str:
        """Create typewriter text animation"""
        try:
            text = params["text"]
            font_size = params["font_size"]
            color = params["color"]
            duration = params["duration"]
            animation_speed = params["animation_speed"]

            # Create clips
            clips = []

            # Calculate timing for each character
            char_duration = duration / len(text) * animation_speed

            for i, char in enumerate(text):
                # Create text clip for current character
                txt_clip = mp.TextClip(
                    text[:i+1],
                    fontsize=font_size,
                    color=color,
                    font=self.fonts["Arial"],
                    bg_color=params.get("bg_color", "transparent")
                ).set_duration(char_duration).set_position("center")

                clips.append(txt_clip)

            # Concatenate clips
            final_clip = mp.concatenate_videoclips(clips)

            # Add fade effects
            final_clip = final_clip.fadeout(0.5)

            # Save animation
            timestamp = int(datetime.now().timestamp())
            output_path = self.output_dir / f"text_animation_{timestamp}.mp4"
            final_clip.write_videofile(
                str(output_path),
                fps=self.config["default_fps"],
                codec="libx264",
                audio=False
            )

            logger.info(f"Created typewriter animation: {output_path}")
            return str(output_path)

        except Exception as e:
            logger.error(f"Error creating typewriter animation: {e}")
            raise

    def _create_slide_animation(self, params: Dict) -> str:
        """Create slide animation"""
        try:
            text = params["text"]
            font_size = params["font_size"]
            color = params["color"]
            duration = params["duration"]
            position = params["position"]

            # Create text clip
            txt_clip = mp.TextClip(
                text,
                fontsize=font_size,
                color=color,
                font=self.fonts["Arial"],
                bg_color=params.get("bg_color", "transparent")
            ).set_duration(duration)

            # Apply slide animation
            if position == "left":
                animated_clip = txt_clip.set_position(lambda t: (-1920 + (1920*t/duration), 'center'))
            elif position == "right":
                animated_clip = txt_clip.set_position(lambda t: (1920 - (1920*t/duration), 'center'))
            elif position == "top":
                animated_clip = txt_clip.set_position(lambda t: ('center', -1080 + (1080*t/duration)))
            elif position == "bottom":
                animated_clip = txt_clip.set_position(lambda t: ('center', 1080 - (1080*t/duration)))
            else:  # center
                animated_clip = txt_clip.set_position(lambda t: ('center', 'center'))

            # Add fade effects
            animated_clip = animated_clip.fadein(0.3).fadeout(0.3)

            # Create background
            bg_color = params.get("bg_color", "transparent")
            if bg_color != "transparent":
                bg_clip = mp.ColorClip(
                    self.config["default_resolution"],
                    color=[int(c*255) for c in mp.ColorClip.get_color(bg_color)],
                    duration=duration
                )
                final_clip = mp.CompositeVideoClip([bg_clip, animated_clip])
            else:
                final_clip = animated_clip

            # Save animation
            timestamp = int(datetime.now().timestamp())
            output_path = self.output_dir / f"slide_animation_{timestamp}.mp4"
            final_clip.write_videofile(
                str(output_path),
                fps=self.config["default_fps"],
                codec="libx264",
                audio=False
            )

            logger.info(f"Created slide animation: {output_path}")
            return str(output_path)

        except Exception as e:
            logger.error(f"Error creating slide animation: {e}")
            raise

    def _create_fade_animation(self, params: Dict) -> str:
        """Create fade animation"""
        try:
            text = params["text"]
            font_size = params["font_size"]
            color = params["color"]
            duration = params["duration"]

            # Create text clip
            txt_clip = mp.TextClip(
                text,
                fontsize=font_size,
                color=color,
                font=self.fonts["Arial"],
                bg_color=params.get("bg_color", "transparent")
            ).set_duration(duration).set_position("center")

            # Apply fade effects
            animated_clip = txt_clip.fadein(0.5).fadeout(0.5)

            # Save animation
            timestamp = int(datetime.now().timestamp())
            output_path = self.output_dir / f"fade_animation_{timestamp}.mp4"
            animated_clip.write_videofile(
                str(output_path),
                fps=self.config["default_fps"],
                codec="libx264",
                audio=False
            )

            logger.info(f"Created fade animation: {output_path}")
            return str(output_path)

        except Exception as e:
            logger.error(f"Error creating fade animation: {e}")
            raise

    def create_particle_effect(self, particle_type: str = "confetti",
                             duration: float = 5.0, density: int = 100,
                             **kwargs) -> str:
        """Create particle effect animation"""

        try:
            width, height = self.config["default_resolution"]

            # Create background
            bg_color = kwargs.get("bg_color", "#000000")
            bg_clip = mp.ColorClip((width, height), color=bg_color, duration=duration)

            # Create particles
            particles = []

            for i in range(density):
                # Random particle properties
                x = np.random.randint(0, width)
                y = np.random.randint(-height, 0)
                size = np.random.randint(5, 20)
                color = np.random.choice([
                    "#FF0000", "#00FF00", "#0000FF", "#FFFF00",
                    "#FF00FF", "#00FFFF", "#FFFFFF", "#FFA500"
                ])

                # Create particle clip
                particle = self._create_single_particle(
                    x, y, size, color, duration, particle_type
                )
                particles.append(particle)

            # Composite all particles
            if particles:
                particles_clip = mp.CompositeVideoClip(particles, size=(width, height))
                final_clip = mp.CompositeVideoClip([bg_clip, particles_clip])
            else:
                final_clip = bg_clip

            # Save animation
            timestamp = int(datetime.now().timestamp())
            output_path = self.output_dir / f"particle_effect_{timestamp}.mp4"
            final_clip.write_videofile(
                str(output_path),
                fps=self.config["default_fps"],
                codec="libx264",
                audio=False
            )

            logger.info(f"Created particle effect: {output_path}")
            return str(output_path)

        except Exception as e:
            logger.error(f"Error creating particle effect: {e}")
            raise

    def _create_single_particle(self, x: int, y: int, size: int,
                              color: str, duration: float, particle_type: str) -> mp.VideoClip:
        """Create a single particle animation clip"""

        def make_frame(t):
            # Create frame
            frame = np.zeros((1080, 1920, 3), dtype=np.uint8)

            # Calculate particle position
            if particle_type == "confetti":
                # Falling and rotating motion
                new_y = y + t * 200
                new_x = x + np.sin(t * 5) * 50
            elif particle_type == "snow":
                # Gentle falling motion
                new_y = y + t * 100
                new_x = x + np.sin(t * 2) * 30
            elif particle_type == "bubbles":
                # Rising motion
                new_y = y - t * 150
                new_x = x + np.sin(t * 3) * 40
            else:
                # Default falling
                new_y = y + t * 150
                new_x = x

            # Draw particle if within bounds
            if 0 <= new_y < 1080 and 0 <= new_x < 1920:
                # Convert color
                rgb_color = tuple(int(color[i:i+2], 16) for i in (1, 3, 5))
                cv2.circle(frame, (int(new_x), int(new_y)), size, rgb_color, -1)

            return frame

        return mp.VideoClip(make_frame, duration=duration)

    def create_data_visualization(self, data: List[Dict], chart_type: str = "bar",
                                colors: List[str] = None, animation_style: str = "grow") -> str:
        """Create animated data visualization"""

        try:
            if colors is None:
                colors = ["#FF6B6B", "#4ECDC4", "#45B7D1", "#FFA07A"]

            # Create matplotlib figure
            fig, ax = plt.subplots(figsize=(16, 9))
            fig.patch.set_facecolor('#1A1A2E')
            ax.set_facecolor('#16213E')

            # Prepare data
            labels = [item["label"] for item in data]
            values = [item["value"] for item in data]

            if chart_type == "bar":
                # Animated bar chart
                bars = ax.bar(labels, values, color=colors[:len(data)])

                def animate(frame):
                    for bar, value in zip(bars, values):
                        bar.set_height(value * (frame / 10))
                    return bars

            elif chart_type == "line":
                # Animated line chart
                line, = ax.plot(labels, values, color=colors[0], linewidth=3)

                def animate(frame):
                    line.set_data(labels[:frame+1], values[:frame+1])
                    return line

            elif chart_type == "pie":
                # Animated pie chart
                wedges, texts, autotexts = ax.pie(values, labels=labels, colors=colors[:len(data)],
                                                 autopct='%1.1f%%', startangle=90)

                def animate(frame):
                    for wedge in wedges:
                        wedge.set_theta1(frame * 36)
                        wedge.set_theta2(360)
                    return wedges

            # Style the chart
            ax.tick_params(colors='white')
            ax.spines['bottom'].set_color('white')
            ax.spines['top'].set_color('white')
            ax.spines['left'].set_color('white')
            ax.spines['right'].set_color('white')
            ax.tick_params(axis='x', colors='white')
            ax.tick_params(axis='y', colors='white')
            ax.set_title('Data Visualization', color='white', fontsize=20, pad=20)

            # Create animation
            anim = animation.FuncAnimation(fig, animate, frames=10, interval=200, blit=True)

            # Save animation
            timestamp = int(datetime.now().timestamp())
            output_path = self.temp_dir / f"chart_animation_{timestamp}.mp4"

            # Convert matplotlib animation to video
            writer = animation.FFMpegWriter(fps=10, metadata=dict(artist='MotionGraphicsEngine'), bitrate=1800)
            anim.save(str(output_path), writer=writer)

            plt.close()

            logger.info(f"Created data visualization: {output_path}")
            return str(output_path)

        except Exception as e:
            logger.error(f"Error creating data visualization: {e}")
            plt.close()
            raise

    def create_transition_effect(self, transition_type: str = "wipe",
                               direction: str = "left", duration: float = 1.0,
                               color: str = "#000000") -> str:
        """Create transition effect"""

        try:
            width, height = self.config["default_resolution"]

            if transition_type == "wipe":
                # Wipe transition
                def make_frame(t):
                    progress = t / duration

                    if direction == "left":
                        mask_width = int(width * progress)
                        mask = np.zeros((height, width), dtype=np.uint8)
                        mask[:, :mask_width] = 255
                    elif direction == "right":
                        mask_width = int(width * (1 - progress))
                        mask = np.zeros((height, width), dtype=np.uint8)
                        mask[:, mask_width:] = 255
                    elif direction == "top":
                        mask_height = int(height * progress)
                        mask = np.zeros((height, width), dtype=np.uint8)
                        mask[:mask_height, :] = 255
                    elif direction == "bottom":
                        mask_height = int(height * (1 - progress))
                        mask = np.zeros((height, width), dtype=np.uint8)
                        mask[mask_height:, :] = 255
                    else:
                        mask = np.ones((height, width), dtype=np.uint8) * 255 * progress

                    # Apply color
                    rgb_color = tuple(int(color[i:i+2], 16) for i in (1, 3, 5))
                    frame = np.full((height, width, 3), rgb_color, dtype=np.uint8)

                    return frame

            elif transition_type == "fade":
                # Fade transition
                def make_frame(t):
                    progress = t / duration
                    alpha = int(255 * progress)
                    rgb_color = tuple(int(color[i:i+2], 16) for i in (1, 3, 5))
                    frame = np.full((height, width, 3), rgb_color, dtype=np.uint8)

                    return frame

            # Create video clip
            clip = mp.VideoClip(make_frame, duration=duration)

            # Save transition
            timestamp = int(datetime.now().timestamp())
            output_path = self.output_dir / f"transition_{transition_type}_{timestamp}.mp4"
            clip.write_videofile(
                str(output_path),
                fps=self.config["default_fps"],
                codec="libx264",
                audio=False
            )

            logger.info(f"Created transition effect: {output_path}")
            return str(output_path)

        except Exception as e:
            logger.error(f"Error creating transition effect: {e}")
            raise

    def get_templates(self, category: str = None) -> List[MotionGraphicsTemplate]:
        """Get available motion graphics templates"""
        templates = list(self.templates.values())

        if category:
            templates = [t for t in templates if t.category == category]

        return sorted(templates, key=lambda t: t.name)

    def get_system_stats(self) -> Dict:
        """Get motion graphics system statistics"""
        return {
            "total_templates": len(self.templates),
            "categories": list(set(t.category for t in self.templates.values())),
            "supported_formats": self.config["supported_formats"],
            "output_files": len(list(self.output_dir.glob("*.*"))),
            "temp_files": len(list(self.temp_dir.glob("*.*"))),
            "animation_presets": list(self.config["animation_presets"].keys()),
            "color_schemes": list(self.config["color_schemes"].keys())
        }

async def main():
    """Main function for testing motion graphics system"""

    # Initialize motion graphics engine
    engine = MotionGraphicsEngine()

    try:
        # Test text animation
        text_animation = engine.create_text_animation(
            text="Welcome to Our Channel!",
            template_id="text_reveal",
            font_size=60,
            color="#FF6B6B",
            animation_speed=1.2
        )
        print(f"Created text animation: {text_animation}")

        # Test particle effect
        particle_effect = engine.create_particle_effect(
            particle_type="confetti",
            duration=3.0,
            density=50
        )
        print(f"Created particle effect: {particle_effect}")

        # Test data visualization
        data = [
            {"label": "Jan", "value": 100},
            {"label": "Feb", "value": 150},
            {"label": "Mar", "value": 200},
            {"label": "Apr", "value": 175}
        ]

        chart_animation = engine.create_data_visualization(
            data=data,
            chart_type="bar",
            colors=["#FF6B6B", "#4ECDC4", "#45B7D1", "#FFA07A"]
        )
        print(f"Created data visualization: {chart_animation}")

        # Display system stats
        stats = engine.get_system_stats()
        print(f"System stats: {json.dumps(stats, indent=2)}")

    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())