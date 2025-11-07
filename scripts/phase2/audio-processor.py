#!/usr/bin/env python3
"""
Audio Processor - Phase 2 YouTube Video Generator
Handles professional audio mixing, normalization, and enhancement.
"""

import os
import json
import logging
import subprocess
import tempfile
from typing import Dict, List, Optional, Union, Tuple
from dataclasses import dataclass
from pathlib import Path
import numpy as np
import ffmpeg
import soundfile as sf
from pydub import AudioSegment
import time

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class AudioTrack:
    """Represents an audio track with metadata."""
    track_id: str
    track_type: str  # 'voice', 'music', 'effect'
    file_path: str
    duration: float
    volume: float = 1.0
    start_time: float = 0.0
    fade_in: float = 0.0
    fade_out: float = 0.0
    loop: bool = False

@dataclass
class AudioMixResult:
    """Result of audio mixing operation."""
    success: bool
    output_path: str
    duration: float
    file_size: int
    peak_level: float
    lufs_level: float
    error_message: Optional[str] = None

class AudioProcessor:
    """Professional audio processing and mixing system."""

    def __init__(self, config_path: str = None):
        """Initialize the audio processor with configuration."""
        self.config_path = config_path or "E:/youtube-video-generator/config/phase2-config.json"
        self.load_config()

        # Set up paths
        self.temp_path = Path("E:/youtube-video-generator/temp/audio")
        self.output_path = Path("E:/youtube-video-generator/temp/audio/mixed")
        self.temp_path.mkdir(parents=True, exist_ok=True)
        self.output_path.mkdir(parents=True, exist_ok=True)

        # FFmpeg path validation
        self.ffmpeg_path = self._validate_ffmpeg()

        logger.info("Audio processor initialized")

    def load_config(self) -> None:
        """Load configuration from JSON file."""
        try:
            with open(self.config_path, 'r') as f:
                self.config = json.load(f)
            self.audio_config = self.config['audio_processing']
            logger.info("Audio configuration loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load configuration: {e}")
            raise

    def _validate_ffmpeg(self) -> str:
        """Validate FFmpeg installation and return path."""
        try:
            # Try to get FFmpeg version
            result = subprocess.run(['ffmpeg', '-version'],
                                  capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                logger.info("FFmpeg is available")
                return 'ffmpeg'
            else:
                raise Exception("FFmpeg not found")
        except Exception as e:
            logger.error(f"FFmpeg validation failed: {e}")
            raise RuntimeError("FFmpeg is required for audio processing. Please install FFmpeg.")

    def get_audio_info(self, file_path: str) -> Dict[str, Union[float, int]]:
        """Get detailed information about an audio file."""
        try:
            probe = ffmpeg.probe(file_path)
            audio_info = next((stream for stream in probe['streams'] if stream['codec_type'] == 'audio'), None)

            if not audio_info:
                raise ValueError("No audio stream found in file")

            return {
                'duration': float(probe['format']['duration']),
                'sample_rate': int(audio_info['sample_rate']),
                'channels': int(audio_info['channels']),
                'bit_rate': int(audio_info.get('bit_rate', probe['format']['bit_rate'])),
                'codec': audio_info['codec_name'],
                'file_size': int(probe['format']['size'])
            }

        except Exception as e:
            logger.error(f"Failed to get audio info for {file_path}: {e}")
            raise

    def normalize_lufs(self, input_path: str, output_path: str, target_lufs: float = -16.0) -> bool:
        """Normalize audio to target LUFS level using FFmpeg loudnorm filter."""
        try:
            logger.info(f"Normalizing {input_path} to {target_lufs} LUFS")

            # FFmpeg loudnorm parameters
            loudnorm_filter = {
                'I': str(target_lufs),  # Target integrated loudness
                'LRA': '11.0',          # Loudness range
                'TP': '-1.5',           # Max true peak
                'dual_mono': 'true'
            }

            # Build FFmpeg command
            cmd = [
                self.ffmpeg_path,
                '-i', input_path,
                '-af', f"loudnorm=I={loudnorm_filter['I']}:LRA={loudnorm_filter['LRA']}:TP={loudnorm_filter['TP']}:dual_mono={loudnorm_filter['dual_mono']}",
                '-ar', str(self.audio_config['sample_rate']),
                '-ac', str(self.audio_config['channels']),
                '-c:a', 'pcm_s16le',
                '-y', output_path
            ]

            # Execute FFmpeg command
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)

            if result.returncode == 0:
                logger.info(f"Audio normalized successfully: {output_path}")
                return True
            else:
                logger.error(f"FFmpeg normalization failed: {result.stderr}")
                return False

        except Exception as e:
            logger.error(f"Audio normalization failed: {e}")
            return False

    def apply_compression(self, input_path: str, output_path: str) -> bool:
        """Apply audio compression for professional sound."""
        try:
            logger.info(f"Applying compression to {input_path}")

            # FFmpeg compand filter for compression
            compand_filter = "compand=attacks=0.003:decays=0.1:points=-80/-80|-24/-12|0/-6|20/20"

            cmd = [
                self.ffmpeg_path,
                '-i', input_path,
                '-af', compand_filter,
                '-ar', str(self.audio_config['sample_rate']),
                '-ac', str(self.audio_config['channels']),
                '-c:a', 'pcm_s16le',
                '-y', output_path
            ]

            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)

            if result.returncode == 0:
                logger.info(f"Compression applied successfully: {output_path}")
                return True
            else:
                logger.error(f"FFmpeg compression failed: {result.stderr}")
                return False

        except Exception as e:
            logger.error(f"Audio compression failed: {e}")
            return False

    def create_intro_outro_music(self, music_track: str, intro_duration: float = 5.0,
                                outro_duration: float = 5.0) -> Tuple[str, str]:
        """Create intro and outro music segments from background music track."""
        try:
            logger.info("Creating intro and outro music segments")

            # Get music duration
            music_info = self.get_audio_info(music_track)
            music_duration = music_info['duration']

            # Create intro segment (first 5 seconds with fade in)
            intro_path = os.path.join(self.temp_path, "intro_music.wav")
            intro_cmd = [
                self.ffmpeg_path,
                '-i', music_track,
                '-t', str(intro_duration),
                '-af', 'afade=t=in:ss=0:d=2',
                '-c:a', 'pcm_s16le',
                '-y', intro_path
            ]

            # Create outro segment (last 5 seconds with fade out)
            outro_path = os.path.join(self.temp_path, "outro_music.wav")
            outro_start = max(0, music_duration - outro_duration)
            outro_cmd = [
                self.ffmpeg_path,
                '-i', music_track,
                '-ss', str(outro_start),
                '-t', str(outro_duration),
                '-af', 'afade=t=out:st=2:d=3',
                '-c:a', 'pcm_s16le',
                '-y', outro_path
            ]

            # Execute commands
            intro_result = subprocess.run(intro_cmd, capture_output=True, text=True, timeout=60)
            outro_result = subprocess.run(outro_cmd, capture_output=True, text=True, timeout=60)

            if intro_result.returncode == 0 and outro_result.returncode == 0:
                logger.info("Intro and outro music created successfully")
                return intro_path, outro_path
            else:
                logger.error("Failed to create intro/outro music")
                return "", ""

        except Exception as e:
            logger.error(f"Error creating intro/outro music: {e}")
            return "", ""

    def mix_audio_tracks(self, tracks: List[AudioTrack], output_path: str,
                        total_duration: float) -> AudioMixResult:
        """Mix multiple audio tracks into a single output file."""
        try:
            logger.info(f"Mixing {len(tracks)} audio tracks")

            # Create temporary files for each track with proper timing
            temp_files = []
            filter_complex = []

            for i, track in enumerate(tracks):
                # Create temporary file for this track
                temp_file = os.path.join(self.temp_path, f"track_{i}_{track.track_id}.wav")

                # Apply volume adjustment and fades
                filters = []
                if track.volume != 1.0:
                    filters.append(f"volume={track.volume}")
                if track.fade_in > 0:
                    filters.append(f"afade=t=in:ss=0:d={track.fade_in}")
                if track.fade_out > 0:
                    fade_out_start = track.duration - track.fade_out
                    filters.append(f"afade=t=out:ss={fade_out_start}:d={track.fade_out}")

                # Build FFmpeg command for this track
                cmd = [self.ffmpeg_path, '-i', track.file_path]

                if track.start_time > 0:
                    cmd.extend(['-ss', str(track.start_time)])

                if track.duration:
                    cmd.extend(['-t', str(track.duration)])

                if filters:
                    cmd.extend(['-af', ','.join(filters)])

                cmd.extend(['-c:a', 'pcm_s16le', '-y', temp_file])

                result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
                if result.returncode != 0:
                    logger.error(f"Failed to process track {track.track_id}: {result.stderr}")
                    continue

                temp_files.append(temp_file)
                filter_complex.append(f"[{i}:a]adelay={int(track.start_time * 1000)}|{int(track.start_time * 1000)}[delayed{i}]")

            # Mix all tracks together
            if not temp_files:
                raise Exception("No valid audio tracks to mix")

            # Build filter chain for mixing
            mix_inputs = ''.join([f"[delayed{i}]" for i in range(len(temp_files))])
            filter_complex.append(f"{mix_inputs}amix=inputs={len(temp_files)}:normalize=0:dropout_transition=3[mixed]")

            # Build FFmpeg command for mixing
            cmd = [self.ffmpeg_path]

            # Add all input files
            for temp_file in temp_files:
                cmd.extend(['-i', temp_file])

            # Add filter complex
            cmd.extend(['-filter_complex', ';'.join(filter_complex)])

            # Map mixed output and set output format
            cmd.extend(['-map', '[mixed]', '-c:a', 'pcm_s16le', '-y', output_path])

            # Execute mix command
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)

            # Clean up temporary files
            for temp_file in temp_files:
                try:
                    os.remove(temp_file)
                except:
                    pass

            if result.returncode == 0:
                # Get final audio info
                final_info = self.get_audio_info(output_path)

                # Apply final normalization
                normalized_path = output_path.replace('.wav', '_normalized.wav')
                if self.normalize_lufs(output_path, normalized_path, self.audio_config['target_lufs']):
                    # Replace original with normalized version
                    os.replace(normalized_path, output_path)
                    final_info = self.get_audio_info(output_path)

                logger.info(f"Audio mixing completed successfully: {output_path}")
                return AudioMixResult(
                    success=True,
                    output_path=output_path,
                    duration=final_info['duration'],
                    file_size=final_info['file_size'],
                    peak_level=0.0,  # Would need additional analysis
                    lufs_level=self.audio_config['target_lufs']
                )
            else:
                logger.error(f"Audio mixing failed: {result.stderr}")
                return AudioMixResult(
                    success=False,
                    output_path="",
                    duration=0,
                    file_size=0,
                    peak_level=0,
                    lufs_level=0,
                    error_message=result.stderr
                )

        except Exception as e:
            logger.error(f"Error mixing audio tracks: {e}")
            return AudioMixResult(
                success=False,
                output_path="",
                duration=0,
                file_size=0,
                peak_level=0,
                lufs_level=0,
                error_message=str(e)
            )

    def process_voice_audio(self, voice_file: str, target_duration: float = None) -> str:
        """Process voice audio with enhancement and normalization."""
        try:
            logger.info(f"Processing voice audio: {voice_file}")

            voice_info = self.get_audio_info(voice_file)
            original_duration = voice_info['duration']

            # Create processed voice file path
            processed_path = os.path.join(self.temp_path, "processed_voice.wav")

            # Build enhancement filter chain
            filters = []

            # Voice enhancement: reduce noise and enhance clarity
            filters.extend([
                "highpass=80",           # Remove low frequency rumble
                "lowpass=8000",          # Remove high frequency noise
                "acompressor=threshold=-24dB:ratio=4:attack=5:release=100",  # Dynamic range compression
                "volume=2dB"             # Slight volume boost
            ])

            # Apply filters
            filter_chain = ','.join(filters)

            cmd = [
                self.ffmpeg_path,
                '-i', voice_file,
                '-af', filter_chain,
                '-ar', str(self.audio_config['sample_rate']),
                '-ac', '1',  # Mono for voice
                '-c:a', 'pcm_s16le',
                '-y', processed_path
            ]

            # Handle duration adjustment if specified
            if target_duration and abs(original_duration - target_duration) > 0.5:
                if original_duration < target_duration:
                    # Slow down slightly to match duration
                    speed_factor = original_duration / target_duration
                    cmd.insert(-1, '-filter:a')
                    cmd.insert(-1, f'atempo={speed_factor}')
                else:
                    # Trim to target duration
                    cmd.insert(-1, '-t')
                    cmd.insert(-1, str(target_duration))

            result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)

            if result.returncode == 0:
                # Normalize voice to -16 LUFS
                normalized_path = processed_path.replace('.wav', '_norm.wav')
                if self.normalize_lufs(processed_path, normalized_path, -16.0):
                    os.replace(normalized_path, processed_path)

                logger.info(f"Voice audio processed successfully: {processed_path}")
                return processed_path
            else:
                logger.error(f"Voice processing failed: {result.stderr}")
                return voice_file  # Return original if processing fails

        except Exception as e:
            logger.error(f"Error processing voice audio: {e}")
            return voice_file  # Return original on error

    def create_final_audio_mix(self, voice_file: str, background_music: str = None,
                              total_duration: float = None) -> AudioMixResult:
        """Create the final audio mix with voice and background music."""
        try:
            logger.info("Creating final audio mix")

            # Process voice audio first
            processed_voice = self.process_voice_audio(voice_file, total_duration)
            voice_info = self.get_audio_info(processed_voice)

            if total_duration is None:
                total_duration = voice_info['duration']

            tracks = []

            # Add voice track
            voice_track = AudioTrack(
                track_id="voice_main",
                track_type="voice",
                file_path=processed_voice,
                duration=voice_info['duration'],
                volume=1.0,  # Voice at full volume
                start_time=0.0
            )
            tracks.append(voice_track)

            # Add background music if provided
            if background_music and os.path.exists(background_music):
                # Create intro/outro segments
                intro_music, outro_music = self.create_intro_outro_music(background_music)

                # Add intro music
                if intro_music:
                    intro_track = AudioTrack(
                        track_id="intro_music",
                        track_type="music",
                        file_path=intro_music,
                        duration=5.0,
                        volume=0.3,  # Music at 30% volume
                        start_time=0.0,
                        fade_in=2.0
                    )
                    tracks.append(intro_track)

                # Add background music (looped if needed)
                music_info = self.get_audio_info(background_music)
                music_duration = music_info['duration']

                # Calculate how many times to loop the music
                loops_needed = max(1, int(total_duration / music_duration))
                remaining_time = total_duration - (loops_needed * music_duration)

                for i in range(loops_needed):
                    music_start_time = 5.0 + (i * music_duration)
                    if music_start_time >= total_duration - 5.0:
                        break  # Don't overlap with outro

                    loop_duration = min(music_duration, total_duration - music_start_time)

                    music_track = AudioTrack(
                        track_id=f"bg_music_{i}",
                        track_type="music",
                        file_path=background_music,
                        duration=loop_duration,
                        volume=0.2,  # Background music at 20% volume
                        start_time=music_start_time,
                        fade_in=2.0 if i == 0 else 0.0,
                        fade_out=2.0 if i == loops_needed - 1 else 0.0
                    )
                    tracks.append(music_track)

                # Add outro music
                if outro_music and total_duration > 10.0:
                    outro_start = total_duration - 5.0
                    outro_track = AudioTrack(
                        track_id="outro_music",
                        track_type="music",
                        file_path=outro_music,
                        duration=5.0,
                        volume=0.3,
                        start_time=outro_start,
                        fade_out=2.0
                    )
                    tracks.append(outro_track)

            # Mix all tracks
            final_output = os.path.join(self.output_path, "final_audio_mix.wav")
            mix_result = self.mix_audio_tracks(tracks, final_output, total_duration)

            # Clean up temporary files
            if intro_music and os.path.exists(intro_music):
                os.remove(intro_music)
            if outro_music and os.path.exists(outro_music):
                os.remove(outro_music)
            if processed_voice != voice_file and os.path.exists(processed_voice):
                os.remove(processed_voice)

            return mix_result

        except Exception as e:
            logger.error(f"Error creating final audio mix: {e}")
            return AudioMixResult(
                success=False,
                output_path="",
                duration=0,
                file_size=0,
                peak_level=0,
                lufs_level=0,
                error_message=str(e)
            )

    def analyze_audio_quality(self, audio_file: str) -> Dict[str, Union[float, str]]:
        """Analyze audio quality metrics."""
        try:
            info = self.get_audio_info(audio_file)

            # This is a simplified analysis - in production you'd use tools like
            # ffmpeg's loudnorm stats, ebur128, or other audio analysis tools

            quality_metrics = {
                'duration': info['duration'],
                'sample_rate': info['sample_rate'],
                'channels': info['channels'],
                'bit_rate': info['bit_rate'],
                'file_size_mb': round(info['file_size'] / (1024 * 1024), 2),
                'quality_score': 'good',  # Simplified assessment
                'peak_level': -3.0,      # Placeholder
                'lufs_level': -16.0      # Target value
            }

            return quality_metrics

        except Exception as e:
            logger.error(f"Error analyzing audio quality: {e}")
            return {}

def main():
    """Main function for testing the audio processor."""
    try:
        processor = AudioProcessor()

        # Test audio processing with dummy files
        # In a real scenario, you'd have actual voice and music files

        print("Audio processor initialized successfully")
        print(f"FFmpeg path: {processor.ffmpeg_path}")
        print(f"Sample rate: {processor.audio_config['sample_rate']}")
        print(f"Target LUFS: {processor.audio_config['target_lufs']}")

        # Example: Create final mix (would need actual audio files)
        # result = processor.create_final_audio_mix("voice.wav", "background.mp3", 300)
        # print(f"Mix result: {result.success}")

    except Exception as e:
        logger.error(f"Error in main: {e}")
        print(f"Error: {e}")

if __name__ == "__main__":
    main()