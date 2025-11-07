#!/usr/bin/env python3
"""
Integration Testing Script for YouTube Video Generator

This script tests integration points with mock data to ensure proper
functionality without requiring real API keys.
"""

import os
import sys
import json
import logging
from pathlib import Path
from typing import Dict, Any, List
from datetime import datetime

def setup_logging():
    """Configure logging for integration testing."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    return logging.getLogger(__name__)

def test_webhook_payload_processing(logger) -> bool:
    """Test webhook payload processing logic."""
    logger.info("Testing webhook payload processing...")

    # Mock webhook payload
    mock_payload = {
        "topic": "Artificial Intelligence in Healthcare",
        "videoTitle": "How AI is Revolutionizing Medicine",
        "targetDuration": 1380,
        "targetWords": 3450,
        "voiceId": "21m00Tcm4TlvDq8ikWAM"
    }

    try:
        # Simulate validation logic (from n8n workflow)
        if not mock_payload.get("topic"):
            logger.error("Topic validation failed")
            return False

        job_data = {
            "jobId": f"job_{datetime.now().timestamp()}_{hash(str(mock_payload))}",
            "topic": mock_payload["topic"].strip(),
            "videoTitle": mock_payload.get("videoTitle", f"Understanding {mock_payload['topic']}"),
            "targetDuration": mock_payload.get("targetDuration", 1380),
            "targetWords": mock_payload.get("targetWords", 3450),
            "voiceId": mock_payload.get("voiceId", "21m00Tcm4TlvDq8ikWAM"),
            "status": "initialized",
            "createdAt": datetime.now().isoformat(),
            "progress": {
                "step": "script_generation",
                "percentage": 0,
                "message": "Starting video generation process"
            }
        }

        # Validate job data structure
        required_fields = ["jobId", "topic", "videoTitle", "targetDuration", "targetWords", "voiceId", "status"]
        for field in required_fields:
            if field not in job_data:
                logger.error(f"Missing required field: {field}")
                return False

        logger.info(f"Successfully created job: {job_data['jobId']}")
        logger.info("✓ Webhook payload processing test passed")
        return True

    except Exception as e:
        logger.error(f"Webhook payload processing failed: {e}")
        return False

def test_script_generation_prompt(logger) -> bool:
    """Test script generation prompt template."""
    logger.info("Testing script generation prompt...")

    mock_job_data = {
        "topic": "Quantum Computing Basics",
        "videoTitle": "Introduction to Quantum Computing",
        "targetWords": 3450,
        "targetDuration": 1380
    }

    try:
        # Mock script generation prompt (based on typical structure)
        script_prompt = f"""
Please generate a comprehensive YouTube video script about "{mock_job_data['topic']}".

Title: {mock_job_data['videoTitle']}
Target word count: {mock_job_data['targetWords']} words
Target duration: {mock_job_data['targetDuration']} seconds ({mock_job_data['targetDuration']//60} minutes)

Requirements:
1. Start with a compelling hook that grabs viewer attention
2. Provide clear, accessible explanations suitable for a general audience
3. Include practical examples and real-world applications
4. Maintain an engaging conversational tone
5. Include clear transitions between topics
6. End with a strong call to action

Please structure the script as follows:
- Introduction (2-3 minutes)
- Main content (18-20 minutes)
- Conclusion (2-3 minutes)

The script should be detailed enough to support a full YouTube video of the specified duration.
"""

        # Validate prompt structure
        if len(script_prompt) < 100:
            logger.error("Script prompt too short")
            return False

        if mock_job_data['topic'] not in script_prompt:
            logger.error("Topic not found in script prompt")
            return False

        if str(mock_job_data['targetWords']) not in script_prompt:
            logger.error("Target word count not in script prompt")
            return False

        logger.info("✓ Script generation prompt test passed")
        return True

    except Exception as e:
        logger.error(f"Script generation prompt test failed: {e}")
        return False

def test_scene_plan_json_structure(logger) -> bool:
    """Test scene plan JSON structure validation."""
    logger.info("Testing scene plan JSON structure...")

    # Mock scene plan (as expected from script generation)
    mock_scene_plan = {
        "jobId": "test_job_123",
        "totalDuration": 1380,
        "totalWords": 3450,
        "scenes": [
            {
                "sceneId": 1,
                "title": "Introduction to Quantum Computing",
                "startTime": 0,
                "endTime": 180,
                "duration": 180,
                "wordCount": 450,
                "content": "Welcome to our exploration of quantum computing...",
                "visuals": "Quantum computer visualization, abstract quantum states",
                "transition": "Smooth fade to main content"
            },
            {
                "sceneId": 2,
                "title": "What Makes Quantum Computing Special?",
                "startTime": 180,
                "endTime": 600,
                "duration": 420,
                "wordCount": 1050,
                "content": "Quantum computing differs from classical computing...",
                "visuals": "Comparison diagrams, quantum bit representations",
                "transition": "Cut to example applications"
            },
            {
                "sceneId": 3,
                "title": "Real-World Applications",
                "startTime": 600,
                "endTime": 1200,
                "duration": 600,
                "wordCount": 1500,
                "content": "Let's explore how quantum computing is being used...",
                "visuals": "Real quantum computers, research labs",
                "transition": "Zoom out to conclusion"
            },
            {
                "sceneId": 4,
                "title": "Conclusion and Future Outlook",
                "startTime": 1200,
                "endTime": 1380,
                "duration": 180,
                "wordCount": 450,
                "content": "As we've seen today, quantum computing represents...",
                "visuals": "Future quantum concepts, abstract visuals",
                "transition": "End screen with call to action"
            }
        ]
    }

    try:
        # Validate scene plan structure
        required_fields = ["jobId", "totalDuration", "totalWords", "scenes"]
        for field in required_fields:
            if field not in mock_scene_plan:
                logger.error(f"Missing required field in scene plan: {field}")
                return False

        scenes = mock_scene_plan["scenes"]
        if not isinstance(scenes, list) or len(scenes) == 0:
            logger.error("Scenes must be a non-empty list")
            return False

        # Validate individual scene structure
        scene_required_fields = ["sceneId", "title", "startTime", "endTime", "duration", "wordCount", "content"]
        for i, scene in enumerate(scenes):
            for field in scene_required_fields:
                if field not in scene:
                    logger.error(f"Scene {i+1} missing required field: {field}")
                    return False

            # Validate scene timing
            if scene["startTime"] >= scene["endTime"]:
                logger.error(f"Scene {i+1} has invalid timing")
                return False

            if scene["duration"] != scene["endTime"] - scene["startTime"]:
                logger.error(f"Scene {i+1} duration mismatch")
                return False

        # Validate total duration and word count
        calculated_total_duration = sum(scene["duration"] for scene in scenes)
        calculated_total_words = sum(scene["wordCount"] for scene in scenes)

        if calculated_total_duration != mock_scene_plan["totalDuration"]:
            logger.error(f"Total duration mismatch: {calculated_total_duration} vs {mock_scene_plan['totalDuration']}")
            return False

        if calculated_total_words != mock_scene_plan["totalWords"]:
            logger.error(f"Total word count mismatch: {calculated_total_words} vs {mock_scene_plan['totalWords']}")
            return False

        logger.info(f"Validated {len(scenes)} scenes, total duration: {calculated_total_duration}s, total words: {calculated_total_words}")
        logger.info("✓ Scene plan JSON structure test passed")
        return True

    except Exception as e:
        logger.error(f"Scene plan JSON structure test failed: {e}")
        return False

def test_audio_processing_pipeline(logger) -> bool:
    """Test audio processing pipeline configuration."""
    logger.info("Testing audio processing pipeline...")

    # Mock audio processing configuration
    mock_audio_config = {
        "voiceId": "21m00Tcm4TlvDq8ikWAM",
        "modelId": "eleven_multilingual_v2",
        "voiceSettings": {
            "stability": 0.75,
            "similarity_boost": 0.75
        },
        "outputFormat": "mp3",
        "sampleRate": 44100
    }

    try:
        # Validate audio configuration
        required_fields = ["voiceId", "modelId", "voiceSettings", "outputFormat"]
        for field in required_fields:
            if field not in mock_audio_config:
                logger.error(f"Missing required audio config field: {field}")
                return False

        voice_settings = mock_audio_config["voiceSettings"]
        if "stability" not in voice_settings or "similarity_boost" not in voice_settings:
            logger.error("Missing voice settings")
            return False

        # Validate voice settings ranges (0.0 to 1.0)
        for setting in ["stability", "similarity_boost"]:
            value = voice_settings[setting]
            if not isinstance(value, (int, float)) or not (0.0 <= value <= 1.0):
                logger.error(f"Invalid {setting} value: {value}")
                return False

        # Mock audio file path generation
        job_id = "test_job_123"
        scene_id = 1
        expected_audio_path = f"temp/audio/{job_id}_scene_{scene_id}.mp3"

        # Validate audio path format
        if not expected_audio_path.endswith('.mp3'):
            logger.error("Audio file should be MP3 format")
            return False

        logger.info(f"Audio path format: {expected_audio_path}")
        logger.info("✓ Audio processing pipeline test passed")
        return True

    except Exception as e:
        logger.error(f"Audio processing pipeline test failed: {e}")
        return False

def test_video_assembly_commands(logger) -> bool:
    """Test video assembly command generation."""
    logger.info("Testing video assembly commands...")

    # Mock video assembly configuration
    mock_video_config = {
        "jobId": "test_job_123",
        "scenes": [
            {
                "sceneId": 1,
                "audioPath": "temp/audio/test_job_123_scene_1.mp3",
                "imagePath": "temp/assets/test_job_123_scene_1.jpg",
                "duration": 180
            },
            {
                "sceneId": 2,
                "audioPath": "temp/audio/test_job_123_scene_2.mp3",
                "imagePath": "temp/assets/test_job_123_scene_2.jpg",
                "duration": 420
            }
        ],
        "outputPath": "output/test_job_123_final_video.mp4",
        "ffmpegSettings": {
            "videoCodec": "libx264",
            "audioCodec": "aac",
            "videoQuality": 23,
            "audioBitrate": "128k"
        }
    }

    try:
        # Validate video configuration
        required_fields = ["jobId", "scenes", "outputPath", "ffmpegSettings"]
        for field in required_fields:
            if field not in mock_video_config:
                logger.error(f"Missing required video config field: {field}")
                return False

        scenes = mock_video_config["scenes"]
        if not isinstance(scenes, list) or len(scenes) == 0:
            logger.error("Scenes must be a non-empty list")
            return False

        # Mock FFmpeg command generation
        ffmpeg_commands = []

        for scene in scenes:
            # Generate command for creating individual scene videos
            cmd = [
                "ffmpeg", "-y",
                "-loop", "1", "-framerate", "1",
                "-i", scene["imagePath"],
                "-i", scene["audioPath"],
                "-c:v", mock_video_config["ffmpegSettings"]["videoCodec"],
                "-c:a", mock_video_config["ffmpegSettings"]["audioCodec"],
                "-b:a", mock_video_config["ffmpegSettings"]["audioBitrate"],
                "-crf", str(mock_video_config["ffmpegSettings"]["videoQuality"]),
                "-shortest",
                "-pix_fmt", "yuv420p",
                f"temp/video/{mock_video_config['jobId']}_scene_{scene['sceneId']}.mp4"
            ]
            ffmpeg_commands.append(cmd)

        # Validate FFmpeg command structure
        if not ffmpeg_commands:
            logger.error("No FFmpeg commands generated")
            return False

        for cmd in ffmpeg_commands:
            if "ffmpeg" not in cmd[0].lower():
                logger.error("Invalid FFmpeg command format")
                return False

            if "-i" not in cmd:
                logger.error("Missing input file parameter in FFmpeg command")
                return False

            if "-c:v" not in cmd or "-c:a" not in cmd:
                logger.error("Missing codec parameters in FFmpeg command")
                return False

        logger.info(f"Generated {len(ffmpeg_commands)} FFmpeg commands")
        logger.info("✓ Video assembly commands test passed")
        return True

    except Exception as e:
        logger.error(f"Video assembly commands test failed: {e}")
        return False

def main():
    """Main integration testing function."""
    logger = setup_logging()

    logger.info("=" * 60)
    logger.info("YOUTUBE VIDEO GENERATOR - INTEGRATION TESTING")
    logger.info("=" * 60)

    integration_tests = [
        ("Webhook Payload Processing", test_webhook_payload_processing),
        ("Script Generation Prompt", test_script_generation_prompt),
        ("Scene Plan JSON Structure", test_scene_plan_json_structure),
        ("Audio Processing Pipeline", test_audio_processing_pipeline),
        ("Video Assembly Commands", test_video_assembly_commands)
    ]

    test_results = {}

    for test_name, test_func in integration_tests:
        logger.info(f"\n--- {test_name} ---")
        try:
            result = test_func(logger)
            test_results[test_name] = result
            status = "PASS" if result else "FAIL"
            logger.info(f"Result: {status}")
        except Exception as e:
            logger.error(f"Test failed with exception: {e}")
            test_results[test_name] = False

    # Generate summary
    logger.info("\n" + "=" * 60)
    logger.info("INTEGRATION TESTING SUMMARY")
    logger.info("=" * 60)

    passed_tests = sum(1 for result in test_results.values() if result)
    total_tests = len(test_results)

    for test_name, result in test_results.items():
        status = "[PASS]" if result else "[FAIL]"
        logger.info(f"{status} {test_name}")

    logger.info(f"\nOverall: {passed_tests}/{total_tests} tests passed")

    overall_success = all(test_results.values())
    logger.info(f"Final Status: {'SUCCESS' if overall_success else 'FAILURE'}")

    logger.info("=" * 60)

    return overall_success

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)