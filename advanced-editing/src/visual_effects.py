#!/usr/bin/env python3
"""
Visual Effects System for YouTube Video Generator
Phase 4: Professional Video Effects and Filters
"""

import os
import json
import logging
import numpy as np
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Any
from pathlib import Path
import cv2
import moviepy.editor as mp
from moviepy.video.fx import resize, speedx, colorx, lum_contrast
from moviepy.audio.fx import volumex
from scipy import ndimage
from skimage import filters, morphology
import colorsys
from dataclasses import dataclass

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class VisualEffect:
    """Visual effect definition"""
    effect_id: str
    name: str
    category: str
    description: str
    parameters: Dict[str, Any]
    preview_url: str
    processing_time: float

class VisualEffectsEngine:
    """Advanced visual effects engine"""

    def __init__(self, config_path: str = None):
        self.config = self._load_config(config_path)
        self.effects = {}
        self.presets = {}
        self.effects_cache = {}

        # Initialize directories
        self.base_dir = Path(__file__).parent.parent
        self.output_dir = self.base_dir / "output"
        self.temp_dir = self.base_dir / "temp"
        self.presets_dir = self.base_dir / "presets"

        self._ensure_directories()
        self._load_effects()
        self._load_presets()

    def _load_config(self, config_path: str) -> Dict:
        """Load visual effects configuration"""
        default_config = {
            "max_resolution": [3840, 2160],  # 4K
            "default_fps": 30,
            "render_quality": "high",
            "gpu_acceleration": True,
            "memory_limit": "8GB",
            "cache_enabled": True,
            "supported_formats": ["mp4", "mov", "avi", "mkv"],
            "color_spaces": ["sRGB", "Rec.709", "DCI-P3"],
            "filter_presets": {
                "cinematic": {
                    "brightness": 0.9,
                    "contrast": 1.2,
                    "saturation": 1.1,
                    "vignette": 0.3
                },
                "vintage": {
                    "brightness": 1.1,
                    "contrast": 0.9,
                    "saturation": 0.7,
                    "sepia": 0.3,
                    "film_grain": 0.2
                },
                "noir": {
                    "brightness": 0.8,
                    "contrast": 1.4,
                    "saturation": 0.0,
                    "highlights": 0.7,
                    "shadows": 0.3
                },
                "vibrant": {
                    "brightness": 1.05,
                    "contrast": 1.15,
                    "saturation": 1.3,
                    "vibrance": 1.2
                }
            }
        }

        if config_path and os.path.exists(config_path):
            with open(config_path, 'r') as f:
                user_config = json.load(f)
                default_config.update(user_config)

        return default_config

    def _ensure_directories(self):
        """Ensure all required directories exist"""
        for directory in [self.output_dir, self.temp_dir, self.presets_dir]:
            directory.mkdir(parents=True, exist_ok=True)

    def _load_effects(self):
        """Load built-in visual effects"""
        builtin_effects = {
            "blur": VisualEffect(
                effect_id="blur",
                name="Gaussian Blur",
                category="filter",
                description="Apply gaussian blur effect",
                parameters={"radius": 5.0, "intensity": 1.0},
                preview_url="",
                processing_time=0.5
            ),
            "sharpen": VisualEffect(
                effect_id="sharpen",
                name="Sharpen",
                category="filter",
                description="Enhance image sharpness",
                parameters={"strength": 1.5, "radius": 1.0},
                preview_url="",
                processing_time=0.3
            ),
            "glitch": VisualEffect(
                effect_id="glitch",
                name="Digital Glitch",
                category="distortion",
                description="Apply digital glitch effect",
                parameters={"intensity": 0.5, "frequency": 0.1},
                preview_url="",
                processing_time=1.0
            ),
            "vignette": VisualEffect(
                effect_id="vignette",
                name="Vignette",
                category="color",
                description="Add vignette effect",
                parameters={"radius": 0.8, "intensity": 0.5},
                preview_url="",
                processing_time=0.4
            ),
            "film_grain": VisualEffect(
                effect_id="film_grain",
                name="Film Grain",
                category="texture",
                description="Add realistic film grain",
                parameters={"intensity": 0.3, "size": 1.0},
                preview_url="",
                processing_time=0.6
            ),
            "chromatic_aberration": VisualEffect(
                effect_id="chromatic_aberration",
                name="Chromatic Aberration",
                category="distortion",
                description="Add chromatic aberration effect",
                parameters={"intensity": 5.0, "offset": 2.0},
                preview_url="",
                processing_time=0.8
            ),
            "color_grading": VisualEffect(
                effect_id="color_grading",
                name="Color Grading",
                category="color",
                description="Professional color grading",
                parameters={"lift": [0, 0, 0], "gamma": [1, 1, 1], "gain": [1, 1, 1]},
                preview_url="",
                processing_time=0.7
            ),
            "motion_blur": VisualEffect(
                effect_id="motion_blur",
                name="Motion Blur",
                category="motion",
                description="Add motion blur effect",
                parameters={"strength": 10.0, "angle": 0.0},
                preview_url="",
                processing_time=1.2
            )
        }

        self.effects.update(builtin_effects)

    def _load_presets(self):
        """Load effect presets"""
        self.presets.update(self.config["filter_presets"])

        # Load custom presets from files
        for preset_file in self.presets_dir.glob("*.json"):
            try:
                with open(preset_file, 'r') as f:
                    preset_data = json.load(f)
                    self.presets[preset_file.stem] = preset_data
                    logger.info(f"Loaded preset: {preset_file.stem}")
            except Exception as e:
                logger.error(f"Error loading preset {preset_file}: {e}")

    def apply_blur_effect(self, video_path: str, radius: float = 5.0,
                         intensity: float = 1.0, output_path: str = None) -> str:
        """Apply gaussian blur effect to video"""

        try:
            # Load video
            clip = mp.VideoFileClip(video_path)

            def blur_frame(frame):
                """Apply gaussian blur to single frame"""
                # Convert to float for processing
                frame_float = frame.astype(np.float32) / 255.0

                # Apply gaussian blur
                blurred = ndimage.gaussian_filter(frame_float, sigma=radius * intensity)

                # Convert back to uint8
                return (blurred * 255).astype(np.uint8)

            # Apply effect to video
            processed_clip = clip.fl(blur_frame)

            # Generate output path if not provided
            if output_path is None:
                timestamp = int(datetime.now().timestamp())
                output_path = self.output_dir / f"blur_effect_{timestamp}.mp4"

            # Save processed video
            processed_clip.write_videofile(
                str(output_path),
                fps=self.config["default_fps"],
                codec="libx264",
                audio=True
            )

            # Close clips
            clip.close()
            processed_clip.close()

            logger.info(f"Applied blur effect: {output_path}")
            return str(output_path)

        except Exception as e:
            logger.error(f"Error applying blur effect: {e}")
            raise

    def apply_sharpen_effect(self, video_path: str, strength: float = 1.5,
                           radius: float = 1.0, output_path: str = None) -> str:
        """Apply sharpen effect to video"""

        try:
            # Load video
            clip = mp.VideoFileClip(video_path)

            def sharpen_frame(frame):
                """Apply sharpening to single frame"""
                # Convert to float for processing
                frame_float = frame.astype(np.float32)

                # Create sharpening kernel
                kernel = np.array([[-1, -1, -1],
                                  [-1,  9, -1],
                                  [-1, -1, -1]]) * strength

                # Apply convolution
                sharpened = ndimage.convolve(frame_float, kernel[:,:,np.newaxis], mode='reflect')

                # Clip values to valid range
                sharpened = np.clip(sharpened, 0, 255)

                return sharpened.astype(np.uint8)

            # Apply effect to video
            processed_clip = clip.fl(sharpen_frame)

            # Generate output path if not provided
            if output_path is None:
                timestamp = int(datetime.now().timestamp())
                output_path = self.output_dir / f"sharpen_effect_{timestamp}.mp4"

            # Save processed video
            processed_clip.write_videofile(
                str(output_path),
                fps=self.config["default_fps"],
                codec="libx264",
                audio=True
            )

            # Close clips
            clip.close()
            processed_clip.close()

            logger.info(f"Applied sharpen effect: {output_path}")
            return str(output_path)

        except Exception as e:
            logger.error(f"Error applying sharpen effect: {e}")
            raise

    def apply_glitch_effect(self, video_path: str, intensity: float = 0.5,
                          frequency: float = 0.1, output_path: str = None) -> str:
        """Apply digital glitch effect to video"""

        try:
            # Load video
            clip = mp.VideoFileClip(video_path)

            def glitch_frame(frame, t):
                """Apply glitch effect to single frame"""
                # Random glitch based on frequency
                if np.random.random() < frequency:
                    # RGB shift
                    frame_height, frame_width = frame.shape[:2]

                    # Create RGB channels
                    r = frame[:, :, 0].copy()
                    g = frame[:, :, 1].copy()
                    b = frame[:, :, 2].copy()

                    # Random shift for each channel
                    shift_x = int(np.random.uniform(-intensity * 20, intensity * 20))
                    shift_y = int(np.random.uniform(-intensity * 10, intensity * 10))

                    # Apply shifts
                    if shift_x != 0 or shift_y != 0:
                        r = ndimage.shift(r, [shift_y, shift_x], mode='reflect')
                        g = ndimage.shift(g, [shift_y * 0.5, shift_x * 0.5], mode='reflect')
                        b = ndimage.shift(b, [shift_y * 1.5, shift_x * 1.5], mode='reflect')

                    # Recombine channels
                    glitched = np.stack([r, g, b], axis=2)

                    # Add random noise
                    noise = np.random.normal(0, intensity * 25, frame.shape)
                    glitched = np.clip(glitched + noise, 0, 255)

                    return glitched.astype(np.uint8)
                else:
                    return frame

            # Apply effect to video
            processed_clip = clip.fl(glitch_frame, apply_to=['video'])

            # Generate output path if not provided
            if output_path is None:
                timestamp = int(datetime.now().timestamp())
                output_path = self.output_dir / f"glitch_effect_{timestamp}.mp4"

            # Save processed video
            processed_clip.write_videofile(
                str(output_path),
                fps=self.config["default_fps"],
                codec="libx264",
                audio=True
            )

            # Close clips
            clip.close()
            processed_clip.close()

            logger.info(f"Applied glitch effect: {output_path}")
            return str(output_path)

        except Exception as e:
            logger.error(f"Error applying glitch effect: {e}")
            raise

    def apply_vignette_effect(self, video_path: str, radius: float = 0.8,
                            intensity: float = 0.5, output_path: str = None) -> str:
        """Apply vignette effect to video"""

        try:
            # Load video
            clip = mp.VideoFileClip(video_path)

            def vignette_frame(frame):
                """Apply vignette to single frame"""
                height, width = frame.shape[:2]

                # Create coordinate grids
                y, x = np.ogrid[:height, :width]

                # Calculate distance from center
                center_x, center_y = width // 2, height // 2
                distance = np.sqrt((x - center_x)**2 + (y - center_y)**2)

                # Normalize distance
                max_distance = np.sqrt(center_x**2 + center_y**2)
                normalized_distance = distance / max_distance

                # Create vignette mask
                vignette_mask = 1.0 - np.clip((normalized_distance - radius) / (1.0 - radius), 0, 1)
                vignette_mask = vignette_mask ** (1.0 / intensity)

                # Apply vignette
                vignette_frame = frame * vignette_mask[:, :, np.newaxis]

                return vignette_frame.astype(np.uint8)

            # Apply effect to video
            processed_clip = clip.fl(vignette_frame)

            # Generate output path if not provided
            if output_path is None:
                timestamp = int(datetime.now().timestamp())
                output_path = self.output_dir / f"vignette_effect_{timestamp}.mp4"

            # Save processed video
            processed_clip.write_videofile(
                str(output_path),
                fps=self.config["default_fps"],
                codec="libx264",
                audio=True
            )

            # Close clips
            clip.close()
            processed_clip.close()

            logger.info(f"Applied vignette effect: {output_path}")
            return str(output_path)

        except Exception as e:
            logger.error(f"Error applying vignette effect: {e}")
            raise

    def apply_color_grading(self, video_path: str, lift: List[float] = None,
                          gamma: List[float] = None, gain: List[float] = None,
                          output_path: str = None) -> str:
        """Apply professional color grading to video"""

        try:
            # Load video
            clip = mp.VideoFileClip(video_path)

            # Default values
            if lift is None:
                lift = [0.0, 0.0, 0.0]
            if gamma is None:
                gamma = [1.0, 1.0, 1.0]
            if gain is None:
                gain = [1.0, 1.0, 1.0]

            def grade_frame(frame):
                """Apply color grading to single frame"""
                # Convert to float for processing
                frame_float = frame.astype(np.float32) / 255.0

                # Apply lift, gamma, gain
                # Lift: add offset
                frame_float = frame_float + np.array(lift)

                # Gamma: apply gamma correction
                frame_float = np.power(np.maximum(frame_float, 0), 1.0 / np.array(gamma))

                # Gain: multiply
                frame_float = frame_float * np.array(gain)

                # Clip values to valid range
                frame_float = np.clip(frame_float, 0, 1)

                # Convert back to uint8
                return (frame_float * 255).astype(np.uint8)

            # Apply effect to video
            processed_clip = clip.fl(grade_frame)

            # Generate output path if not provided
            if output_path is None:
                timestamp = int(datetime.now().timestamp())
                output_path = self.output_dir / f"color_grading_{timestamp}.mp4"

            # Save processed video
            processed_clip.write_videofile(
                str(output_path),
                fps=self.config["default_fps"],
                codec="libx264",
                audio=True
            )

            # Close clips
            clip.close()
            processed_clip.close()

            logger.info(f"Applied color grading: {output_path}")
            return str(output_path)

        except Exception as e:
            logger.error(f"Error applying color grading: {e}")
            raise

    def apply_preset(self, video_path: str, preset_name: str,
                    output_path: str = None) -> str:
        """Apply a predefined preset to video"""

        if preset_name not in self.presets:
            raise ValueError(f"Preset '{preset_name}' not found")

        preset = self.presets[preset_name]
        current_path = video_path

        try:
            # Apply each effect in the preset
            for effect_name, params in preset.items():
                if effect_name == "brightness":
                    # Apply brightness adjustment
                    clip = mp.VideoFileClip(current_path)
                    processed_clip = clip.fx(mp.colorx, params)

                    if output_path is None and effect_name == list(preset.keys())[-1]:
                        timestamp = int(datetime.now().timestamp())
                        current_path = self.output_dir / f"preset_{preset_name}_{timestamp}.mp4"
                    else:
                        temp_path = self.temp_dir / f"temp_{effect_name}_{datetime.now().timestamp()}.mp4"
                        current_path = str(temp_path)

                    processed_clip.write_videofile(
                        str(current_path),
                        fps=self.config["default_fps"],
                        codec="libx264",
                        audio=True
                    )

                    clip.close()
                    processed_clip.close()

                elif effect_name == "contrast":
                    # Apply contrast adjustment
                    clip = mp.VideoFileClip(current_path)
                    processed_clip = clip.fx(lum_contrast, lum=params, contrast=params)

                    if output_path is None and effect_name == list(preset.keys())[-1]:
                        timestamp = int(datetime.now().timestamp())
                        current_path = self.output_dir / f"preset_{preset_name}_{timestamp}.mp4"
                    else:
                        temp_path = self.temp_dir / f"temp_{effect_name}_{datetime.now().timestamp()}.mp4"
                        current_path = str(temp_path)

                    processed_clip.write_videofile(
                        str(current_path),
                        fps=self.config["default_fps"],
                        codec="libx264",
                        audio=True
                    )

                    clip.close()
                    processed_clip.close()

                elif effect_name == "saturation":
                    # Apply saturation adjustment
                    clip = mp.VideoFileClip(current_path)
                    processed_clip = clip.fx(mp.colorx, params)

                    if output_path is None and effect_name == list(preset.keys())[-1]:
                        timestamp = int(datetime.now().timestamp())
                        current_path = self.output_dir / f"preset_{preset_name}_{timestamp}.mp4"
                    else:
                        temp_path = self.temp_dir / f"temp_{effect_name}_{datetime.now().timestamp()}.mp4"
                        current_path = str(temp_path)

                    processed_clip.write_videofile(
                        str(current_path),
                        fps=self.config["default_fps"],
                        codec="libx264",
                        audio=True
                    )

                    clip.close()
                    processed_clip.close()

                elif effect_name == "vignette":
                    # Apply vignette effect
                    current_path = self.apply_vignette_effect(
                        current_path,
                        radius=0.8,
                        intensity=params
                    )

                elif effect_name == "sepia":
                    # Apply sepia effect
                    clip = mp.VideoFileClip(current_path)

                    def sepia_frame(frame):
                        """Apply sepia tone to frame"""
                        # Convert to float
                        frame_float = frame.astype(np.float32) / 255.0

                        # Apply sepia transformation matrix
                        sepia_matrix = np.array([
                            [0.393, 0.769, 0.189],
                            [0.349, 0.686, 0.168],
                            [0.272, 0.534, 0.131]
                        ])

                        # Apply matrix
                        sepia = np.dot(frame_float, sepia_matrix.T)

                        # Mix with original based on intensity
                        result = frame_float * (1 - params) + sepia * params

                        return (np.clip(result, 0, 1) * 255).astype(np.uint8)

                    processed_clip = clip.fl(sepia_frame)

                    if output_path is None and effect_name == list(preset.keys())[-1]:
                        timestamp = int(datetime.now().timestamp())
                        current_path = self.output_dir / f"preset_{preset_name}_{timestamp}.mp4"
                    else:
                        temp_path = self.temp_dir / f"temp_{effect_name}_{datetime.now().timestamp()}.mp4"
                        current_path = str(temp_path)

                    processed_clip.write_videofile(
                        str(current_path),
                        fps=self.config["default_fps"],
                        codec="libx264",
                        audio=True
                    )

                    clip.close()
                    processed_clip.close()

            logger.info(f"Applied preset '{preset_name}': {current_path}")
            return str(current_path)

        except Exception as e:
            logger.error(f"Error applying preset '{preset_name}': {e}")
            raise

    def create_custom_effect(self, video_path: str, effects: List[Dict],
                           output_path: str = None) -> str:
        """Apply multiple custom effects in sequence"""

        current_path = video_path

        try:
            for effect in effects:
                effect_type = effect["type"]
                params = effect.get("parameters", {})

                if effect_type == "blur":
                    current_path = self.apply_blur_effect(
                        current_path,
                        radius=params.get("radius", 5.0),
                        intensity=params.get("intensity", 1.0),
                        output_path=output_path if effect == effects[-1] else None
                    )
                elif effect_type == "sharpen":
                    current_path = self.apply_sharpen_effect(
                        current_path,
                        strength=params.get("strength", 1.5),
                        radius=params.get("radius", 1.0),
                        output_path=output_path if effect == effects[-1] else None
                    )
                elif effect_type == "glitch":
                    current_path = self.apply_glitch_effect(
                        current_path,
                        intensity=params.get("intensity", 0.5),
                        frequency=params.get("frequency", 0.1),
                        output_path=output_path if effect == effects[-1] else None
                    )
                elif effect_type == "vignette":
                    current_path = self.apply_vignette_effect(
                        current_path,
                        radius=params.get("radius", 0.8),
                        intensity=params.get("intensity", 0.5),
                        output_path=output_path if effect == effects[-1] else None
                    )
                elif effect_type == "color_grading":
                    current_path = self.apply_color_grading(
                        current_path,
                        lift=params.get("lift"),
                        gamma=params.get("gamma"),
                        gain=params.get("gain"),
                        output_path=output_path if effect == effects[-1] else None
                    )

            logger.info(f"Applied custom effects: {current_path}")
            return str(current_path)

        except Exception as e:
            logger.error(f"Error applying custom effects: {e}")
            raise

    def get_available_effects(self) -> List[VisualEffect]:
        """Get list of available visual effects"""
        return list(self.effects.values())

    def get_available_presets(self) -> Dict[str, Dict]:
        """Get list of available presets"""
        return self.presets.copy()

    def get_system_stats(self) -> Dict:
        """Get visual effects system statistics"""
        return {
            "total_effects": len(self.effects),
            "total_presets": len(self.presets),
            "supported_formats": self.config["supported_formats"],
            "output_files": len(list(self.output_dir.glob("*.*"))),
            "temp_files": len(list(self.temp_dir.glob("*.*"))),
            "max_resolution": self.config["max_resolution"],
            "gpu_acceleration": self.config["gpu_acceleration"]
        }

async def main():
    """Main function for testing visual effects system"""

    # Initialize visual effects engine
    engine = VisualEffectsEngine()

    try:
        # Create a test video first (simple animation)
        test_video_path = engine.temp_dir / "test_video.mp4"

        # Create simple test video
        clip = mp.ColorClip((1920, 1080), color=(100, 150, 200), duration=3.0)
        clip.write_videofile(str(test_video_path), fps=30, audio=False)
        clip.close()

        # Test blur effect
        blur_result = engine.apply_blur_effect(
            str(test_video_path),
            radius=3.0,
            intensity=1.5
        )
        print(f"Applied blur effect: {blur_result}")

        # Test color grading preset
        cinematic_result = engine.apply_preset(
            str(test_video_path),
            "cinematic"
        )
        print(f"Applied cinematic preset: {cinematic_result}")

        # Test custom effects
        custom_effects = [
            {"type": "sharpen", "parameters": {"strength": 1.2}},
            {"type": "vignette", "parameters": {"intensity": 0.3}}
        ]
        custom_result = engine.create_custom_effect(
            str(test_video_path),
            custom_effects
        )
        print(f"Applied custom effects: {custom_result}")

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