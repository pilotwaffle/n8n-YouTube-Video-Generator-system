#!/usr/bin/env python3
"""
Voice Cloning System for YouTube Video Generator
Phase 4: Advanced AI Voice Synthesis and Cloning
"""

import os
import json
import logging
import asyncio
import numpy as np
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from pathlib import Path
import requests
from pydub import AudioSegment
from scipy.io import wavfile
import torch
import torchaudio
from transformers import AutoProcessor, AutoModelForTextToSpeech
import soundfile as sf

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class VoiceProfile:
    """Voice profile configuration for cloning"""

    def __init__(self, profile_data: Dict):
        self.profile_id = profile_data['profile_id']
        self.name = profile_data['name']
        self.description = profile_data.get('description', '')
        self.language = profile_data['language']
        self.gender = profile_data['gender']
        self.age_group = profile_data.get('age_group', 'adult')
        self.sample_audio_path = profile_data.get('sample_audio_path', '')
        self.model_path = profile_data.get('model_path', '')
        self.created_at = profile_data.get('created_at', datetime.now().isoformat())
        self.is_active = profile_data.get('is_active', True)
        self.voice_characteristics = profile_data.get('voice_characteristics', {})

class VoiceCloner:
    """Advanced AI voice cloning system"""

    def __init__(self, config_path: str = None):
        self.config = self._load_config(config_path)
        self.profiles = {}
        self.tts_model = None
        self.processor = None
        self.audio_cache = {}
        self.model_loaded = False

        # Initialize directories
        self.base_dir = Path(__file__).parent.parent
        self.profiles_dir = self.base_dir / "profiles"
        self.samples_dir = self.base_dir / "samples"
        self.output_dir = self.base_dir / "output"

        self._ensure_directories()
        self._load_profiles()

    def _load_config(self, config_path: str) -> Dict:
        """Load voice cloning configuration"""
        default_config = {
            "tts_provider": "huggingface",
            "model_name": "microsoft/speecht5_tts",
            "vocoder_name": "microsoft/speecht5_hifigan",
            "sample_rate": 16000,
            "max_audio_length": 300,  # 5 minutes
            "cache_enabled": True,
            "quality": "high",
            "default_language": "en",
            "supported_languages": ["en", "es", "fr", "de", "it", "pt", "nl"],
            "api_endpoints": {
                "elevenlabs": "https://api.elevenlabs.io/v1",
                "coqui_tts": "https://api.coqui.ai/v1"
            },
            "api_keys": {
                "elevenlabs": os.getenv("ELEVENLABS_API_KEY"),
                "coqui_tts": os.getenv("COQUI_API_KEY")
            }
        }

        if config_path and os.path.exists(config_path):
            with open(config_path, 'r') as f:
                user_config = json.load(f)
                default_config.update(user_config)

        return default_config

    def _ensure_directories(self):
        """Ensure all required directories exist"""
        for directory in [self.profiles_dir, self.samples_dir, self.output_dir]:
            directory.mkdir(parents=True, exist_ok=True)

    def _load_profiles(self):
        """Load all voice profiles from the profiles directory"""
        for profile_file in self.profiles_dir.glob("*.json"):
            try:
                with open(profile_file, 'r') as f:
                    profile_data = json.load(f)
                    profile = VoiceProfile(profile_data)
                    self.profiles[profile.profile_id] = profile
                    logger.info(f"Loaded voice profile: {profile.name}")
            except Exception as e:
                logger.error(f"Error loading profile {profile_file}: {e}")

    async def initialize_model(self):
        """Initialize the TTS model"""
        try:
            logger.info("Initializing TTS model...")

            if self.config["tts_provider"] == "huggingface":
                self.processor = AutoProcessor.from_pretrained(self.config["model_name"])
                self.tts_model = AutoModelForTextToSpeech.from_pretrained(self.config["model_name"])

                # Load speaker embeddings if available
                embeddings_path = self.base_dir / "models" / "speaker_embeddings.npy"
                if embeddings_path.exists():
                    self.speaker_embeddings = np.load(embeddings_path)
                else:
                    self.speaker_embeddings = None

                logger.info("TTS model initialized successfully")

            self.model_loaded = True

        except Exception as e:
            logger.error(f"Error initializing TTS model: {e}")
            raise

    def create_voice_profile(self, name: str, description: str, language: str,
                           gender: str, sample_audio_path: str = None,
                           voice_characteristics: Dict = None) -> str:
        """Create a new voice profile"""

        profile_id = f"voice_{int(datetime.now().timestamp())}"

        profile_data = {
            "profile_id": profile_id,
            "name": name,
            "description": description,
            "language": language,
            "gender": gender,
            "age_group": "adult",
            "sample_audio_path": sample_audio_path or "",
            "model_path": "",
            "created_at": datetime.now().isoformat(),
            "is_active": True,
            "voice_characteristics": voice_characteristics or {}
        }

        profile = VoiceProfile(profile_data)
        self.profiles[profile_id] = profile

        # Save profile to file
        profile_file = self.profiles_dir / f"{profile_id}.json"
        with open(profile_file, 'w') as f:
            json.dump(profile_data, f, indent=2)

        logger.info(f"Created voice profile: {name} ({profile_id})")
        return profile_id

    async def clone_voice(self, text: str, profile_id: str,
                         output_format: str = "mp3", speech_rate: float = 1.0,
                         pitch_adjustment: float = 0.0, emotion: str = "neutral") -> str:
        """Generate cloned voice audio"""

        if profile_id not in self.profiles:
            raise ValueError(f"Voice profile {profile_id} not found")

        profile = self.profiles[profile_id]

        # Check cache
        cache_key = f"{text}_{profile_id}_{speech_rate}_{pitch_adjustment}_{emotion}"
        if self.config["cache_enabled"] and cache_key in self.audio_cache:
            logger.info(f"Returning cached audio for profile {profile_id}")
            return self.audio_cache[cache_key]

        try:
            # Initialize model if not loaded
            if not self.model_loaded:
                await self.initialize_model()

            # Process text
            processed_text = self._preprocess_text(text, profile.language, emotion)

            # Generate audio
            audio_data = await self._generate_audio(processed_text, profile, speech_rate, pitch_adjustment)

            # Save audio file
            timestamp = int(datetime.now().timestamp())
            output_filename = f"voice_clone_{timestamp}_{profile_id}.{output_format}"
            output_path = self.output_dir / output_filename

            await self._save_audio(audio_data, output_path, output_format)

            # Cache result
            if self.config["cache_enabled"]:
                self.audio_cache[cache_key] = str(output_path)

            logger.info(f"Generated voice clone: {output_path}")
            return str(output_path)

        except Exception as e:
            logger.error(f"Error cloning voice: {e}")
            raise

    def _preprocess_text(self, text: str, language: str, emotion: str) -> str:
        """Preprocess text for TTS"""
        # Add emotion markers if supported
        emotion_markers = {
            "happy": "😊",
            "sad": "😢",
            "angry": "😠",
            "excited": "🎉",
            "calm": "😌",
            "neutral": ""
        }

        marker = emotion_markers.get(emotion, "")
        if marker:
            text = f"{marker} {text}"

        # Language-specific preprocessing
        if language == "es":
            # Add Spanish-specific processing
            text = text.replace("ñ", "gn")
        elif language == "fr":
            # Add French-specific processing
            text = text.replace("ç", "c")

        return text.strip()

    async def _generate_audio(self, text: str, profile: VoiceProfile,
                            speech_rate: float, pitch_adjustment: float) -> np.ndarray:
        """Generate audio using the TTS model"""

        try:
            # Prepare inputs
            inputs = self.processor(text=text, return_tensors="pt")

            # Use speaker embeddings if available
            if self.speaker_embeddings is not None:
                speaker_embeddings = torch.tensor(self.speaker_embeddings).unsqueeze(0)
            else:
                # Generate default speaker embeddings
                speaker_embeddings = torch.zeros((1, 512))

            # Generate speech
            with torch.no_grad():
                speech = self.tts_model.generate_speech(
                    inputs["input_ids"],
                    speaker_embeddings=speaker_embeddings,
                    vocoder=None
                )

            # Convert to numpy array
            audio_data = speech.cpu().numpy()

            # Apply speech rate adjustment
            if speech_rate != 1.0:
                audio_data = self._adjust_speech_rate(audio_data, speech_rate)

            # Apply pitch adjustment
            if pitch_adjustment != 0.0:
                audio_data = self._adjust_pitch(audio_data, pitch_adjustment)

            return audio_data

        except Exception as e:
            logger.error(f"Error generating audio: {e}")
            raise

    def _adjust_speech_rate(self, audio_data: np.ndarray, rate: float) -> np.ndarray:
        """Adjust speech rate of audio"""
        # Simple resampling for rate adjustment
        from scipy import signal

        if rate == 1.0:
            return audio_data

        # Resample audio
        original_length = len(audio_data)
        new_length = int(original_length / rate)

        # Use linear interpolation
        original_indices = np.arange(original_length)
        new_indices = np.linspace(0, original_length - 1, new_length)

        resampled_audio = np.interp(new_indices, original_indices, audio_data)

        return resampled_audio.astype(audio_data.dtype)

    def _adjust_pitch(self, audio_data: np.ndarray, semitones: float) -> np.ndarray:
        """Adjust pitch of audio"""
        # Simple pitch shifting using resampling
        if semitones == 0.0:
            return audio_data

        # Calculate pitch shift ratio
        pitch_ratio = 2 ** (semitones / 12)

        # Resample and adjust length
        original_length = len(audio_data)
        resampled = signal.resample(audio_data, int(original_length * pitch_ratio))

        # Trim or pad to original length
        if len(resampled) > original_length:
            resampled = resampled[:original_length]
        else:
            resampled = np.pad(resampled, (0, original_length - len(resampled)))

        return resampled.astype(audio_data.dtype)

    async def _save_audio(self, audio_data: np.ndarray, output_path: Path, format: str):
        """Save audio data to file"""

        try:
            # Normalize audio data
            audio_data = np.clip(audio_data, -1.0, 1.0)

            if format == "wav":
                sf.write(output_path, audio_data, self.config["sample_rate"])
            elif format == "mp3":
                # Convert to MP3 using pydub
                import tempfile
                with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
                    sf.write(temp_file.name, audio_data, self.config["sample_rate"])

                    # Convert to MP3
                    audio = AudioSegment.from_wav(temp_file.name)
                    audio.export(output_path, format="mp3", bitrate="192k")

                    os.unlink(temp_file.name)
            elif format == "flac":
                sf.write(output_path, audio_data, self.config["sample_rate"], format='FLAC')
            else:
                raise ValueError(f"Unsupported audio format: {format}")

            logger.info(f"Audio saved to: {output_path}")

        except Exception as e:
            logger.error(f"Error saving audio: {e}")
            raise

    def get_profile(self, profile_id: str) -> Optional[VoiceProfile]:
        """Get voice profile by ID"""
        return self.profiles.get(profile_id)

    def list_profiles(self, language: str = None, gender: str = None) -> List[VoiceProfile]:
        """List all voice profiles with optional filtering"""
        profiles = list(self.profiles.values())

        if language:
            profiles = [p for p in profiles if p.language == language]

        if gender:
            profiles = [p for p in profiles if p.gender == gender]

        return sorted(profiles, key=lambda p: p.name)

    def delete_profile(self, profile_id: str) -> bool:
        """Delete a voice profile"""
        if profile_id not in self.profiles:
            return False

        # Remove from memory
        del self.profiles[profile_id]

        # Delete profile file
        profile_file = self.profiles_dir / f"{profile_id}.json"
        if profile_file.exists():
            profile_file.unlink()

        logger.info(f"Deleted voice profile: {profile_id}")
        return True

    async def batch_generate(self, requests: List[Dict]) -> List[str]:
        """Generate multiple voice clones in batch"""
        results = []

        for request in requests:
            try:
                output_path = await self.clone_voice(
                    text=request["text"],
                    profile_id=request["profile_id"],
                    output_format=request.get("output_format", "mp3"),
                    speech_rate=request.get("speech_rate", 1.0),
                    pitch_adjustment=request.get("pitch_adjustment", 0.0),
                    emotion=request.get("emotion", "neutral")
                )
                results.append({"success": True, "path": output_path})
            except Exception as e:
                results.append({"success": False, "error": str(e)})

        return results

    def get_system_stats(self) -> Dict:
        """Get voice cloning system statistics"""
        return {
            "total_profiles": len(self.profiles),
            "active_profiles": len([p for p in self.profiles.values() if p.is_active]),
            "supported_languages": self.config["supported_languages"],
            "model_loaded": self.model_loaded,
            "cache_size": len(self.audio_cache),
            "output_files": len(list(self.output_dir.glob("*.*"))),
            "supported_formats": ["mp3", "wav", "flac"]
        }

async def main():
    """Main function for testing voice cloning system"""

    # Initialize voice cloner
    cloner = VoiceCloner()

    try:
        # Create test profile
        profile_id = cloner.create_voice_profile(
            name="Professional Narrator",
            description="Clear, professional voice for educational content",
            language="en",
            gender="neutral",
            voice_characteristics={
                "pace": "medium",
                "tone": "professional",
                "emphasis": "moderate"
            }
        )

        print(f"Created profile: {profile_id}")

        # Test voice cloning
        test_text = "Welcome to our YouTube channel! This is a test of the voice cloning system."

        output_path = await cloner.clone_voice(
            text=test_text,
            profile_id=profile_id,
            output_format="mp3",
            emotion="neutral"
        )

        print(f"Generated audio: {output_path}")

        # Display system stats
        stats = cloner.get_system_stats()
        print(f"System stats: {json.dumps(stats, indent=2)}")

    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())