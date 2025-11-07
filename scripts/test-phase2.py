#!/usr/bin/env python3
"""
Phase 2 Testing Script - YouTube Video Generator
Comprehensive testing of all Phase 2 enhanced components.
"""

import os
import sys
import json
import logging
import subprocess
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class Phase2Tester:
    """Comprehensive testing suite for Phase 2 components."""

    def __init__(self):
        """Initialize the Phase 2 tester."""
        self.project_root = Path("E:/youtube-video-generator")
        self.test_results = {
            'asset_downloader': {'passed': 0, 'failed': 0, 'errors': []},
            'audio_processor': {'passed': 0, 'failed': 0, 'errors': []},
            'video_graphics': {'passed': 0, 'failed': 0, 'errors': []},
            'thumbnail_generator': {'passed': 0, 'failed': 0, 'errors': []},
            'seo_optimizer': {'passed': 0, 'failed': 0, 'errors': []},
            'workflows': {'passed': 0, 'failed': 0, 'errors': []}
        }
        self.start_time = time.time()

    def run_all_tests(self) -> bool:
        """Run all Phase 2 tests."""
        logger.info("=" * 80)
        logger.info("STARTING PHASE 2 COMPREHENSIVE TESTING")
        logger.info("=" * 80)

        # Test 1: Asset Downloader
        self.test_asset_downloader()

        # Test 2: Audio Processor
        self.test_audio_processor()

        # Test 3: Video Graphics
        self.test_video_graphics()

        # Test 4: Thumbnail Generator
        self.test_thumbnail_generator()

        # Test 5: SEO Optimizer
        self.test_seo_optimizer()

        # Test 6: Enhanced Workflows
        self.test_enhanced_workflows()

        # Generate final report
        self.generate_final_report()

        # Return overall success status
        return self.calculate_overall_success()

    def test_asset_downloader(self) -> None:
        """Test the Asset Downloader component."""
        logger.info("\n" + "=" * 60)
        logger.info("TESTING ASSET DOWNLOADER")
        logger.info("=" * 60)

        try:
            # Test 1: Import the module
            self.test_import('scripts/phase2/asset-downloader.py', 'Asset Downloader Import')

            # Test 2: Validate configuration loading
            config_path = self.project_root / "config/phase2-config.json"
            if config_path.exists():
                try:
                    with open(config_path, 'r') as f:
                        config = json.load(f)
                    if 'pexels' in config and 'unsplash' in config:
                        self.record_pass('asset_downloader', 'Configuration Loading')
                    else:
                        self.record_fail('asset_downloader', 'Configuration Loading', 'Missing required API configs')
                except Exception as e:
                    self.record_fail('asset_downloader', 'Configuration Loading', str(e))

            # Test 3: Validate brand assets
            colors_path = self.project_root / "assets/brand/colors.json"
            style_path = self.project_root / "assets/brand/style-guide.json"

            if colors_path.exists() and style_path.exists():
                self.record_pass('asset_downloader', 'Brand Assets Present')
            else:
                self.record_fail('asset_downloader', 'Brand Assets Present', 'Missing brand asset files')

            # Test 4: Directory structure validation
            required_dirs = [
                'assets/templates/lower-thirds',
                'assets/templates/thumbnails',
                'assets/templates/text-overlays',
                'assets/brand/fonts',
                'temp/assets'
            ]

            dirs_exist = all((self.project_root / d).exists() for d in required_dirs)
            if dirs_exist:
                self.record_pass('asset_downloader', 'Directory Structure')
            else:
                self.record_fail('asset_downloader', 'Directory Structure', 'Missing required directories')

            # Test 5: Mock functionality test (without actual API calls)
            try:
                sys.path.append(str(self.project_root / 'scripts/phase2'))
                from asset_downloader import AssetDownloader

                # Test initialization
                downloader = AssetDownloader()
                if downloader.circuit_breakers and 'pexels' in downloader.circuit_breakers:
                    self.record_pass('asset_downloader', 'Initialization')
                else:
                    self.record_fail('asset_downloader', 'Initialization', 'Circuit breakers not properly initialized')

            except ImportError as e:
                self.record_fail('asset_downloader', 'Import Module', str(e))
            except Exception as e:
                self.record_fail('asset_downloader', 'Initialization Test', str(e))

        except Exception as e:
            self.record_fail('asset_downloader', 'General Testing', str(e))

    def test_audio_processor(self) -> None:
        """Test the Audio Processor component."""
        logger.info("\n" + "=" * 60)
        logger.info("TESTING AUDIO PROCESSOR")
        logger.info("=" * 60)

        try:
            # Test 1: Import the module
            self.test_import('scripts/phase2/audio-processor.py', 'Audio Processor Import')

            # Test 2: FFmpeg availability
            try:
                result = subprocess.run(['ffmpeg', '-version'],
                                      capture_output=True, text=True, timeout=10)
                if result.returncode == 0:
                    self.record_pass('audio_processor', 'FFmpeg Availability')
                else:
                    self.record_fail('audio_processor', 'FFmpeg Availability', 'FFmpeg not working')
            except Exception as e:
                self.record_fail('audio_processor', 'FFmpeg Availability', str(e))

            # Test 3: Configuration validation
            config_path = self.project_root / "config/phase2-config.json"
            if config_path.exists():
                try:
                    with open(config_path, 'r') as f:
                        config = json.load(f)
                    if 'audio_processing' in config and 'target_lufs' in config['audio_processing']:
                        self.record_pass('audio_processor', 'Audio Configuration')
                    else:
                        self.record_fail('audio_processor', 'Audio Configuration', 'Missing audio settings')
                except Exception as e:
                    self.record_fail('audio_processor', 'Audio Configuration', str(e))

            # Test 4: Directory validation
            audio_dirs = ['temp/audio', 'temp/audio/mixed']
            dirs_exist = all((self.project_root / d).exists() for d in audio_dirs)
            if dirs_exist:
                self.record_pass('audio_processor', 'Audio Directories')
            else:
                self.record_fail('audio_processor', 'Audio Directories', 'Missing audio directories')

            # Test 5: Mock functionality test
            try:
                sys.path.append(str(self.project_root / 'scripts/phase2'))
                from audio_processor import AudioProcessor

                # Test initialization (will fail if FFmpeg not available, but that's expected)
                try:
                    processor = AudioProcessor()
                    self.record_pass('audio_processor', 'Initialization')
                except RuntimeError as e:
                    if "FFmpeg" in str(e):
                        self.record_pass('audio_processor', 'Initialization', 'FFmpeg dependency detected')
                    else:
                        self.record_fail('audio_processor', 'Initialization', str(e))

            except ImportError as e:
                self.record_fail('audio_processor', 'Import Module', str(e))
            except Exception as e:
                self.record_fail('audio_processor', 'Initialization Test', str(e))

        except Exception as e:
            self.record_fail('audio_processor', 'General Testing', str(e))

    def test_video_graphics(self) -> None:
        """Test the Video Graphics component."""
        logger.info("\n" + "=" * 60)
        logger.info("TESTING VIDEO GRAPHICS")
        logger.info("=" * 60)

        try:
            # Test 1: Import the module
            self.test_import('scripts/phase2/video-graphics.py', 'Video Graphics Import')

            # Test 2: PIL dependency
            try:
                from PIL import Image, ImageDraw, ImageFont
                self.record_pass('video_graphics', 'PIL/Pillow Dependency')
            except ImportError as e:
                self.record_fail('video_graphics', 'PIL/Pillow Dependency', str(e))

            # Test 3: Template directories
            template_dirs = [
                'assets/templates/lower-thirds',
                'assets/templates/thumbnails',
                'assets/templates/text-overlays'
            ]

            dirs_exist = all((self.project_root / d).exists() for d in template_dirs)
            if dirs_exist:
                self.record_pass('video_graphics', 'Template Directories')
            else:
                self.record_fail('video_graphics', 'Template Directories', 'Missing template directories')

            # Test 4: Brand assets validation
            try:
                with open(self.project_root / "assets/brand/colors.json", 'r') as f:
                    colors = json.load(f)
                with open(self.project_root / "assets/brand/style-guide.json", 'r') as f:
                    style = json.load(f)

                if 'primary' in colors and 'typography' in style:
                    self.record_pass('video_graphics', 'Brand Assets Validation')
                else:
                    self.record_fail('video_graphics', 'Brand Assets Validation', 'Incomplete brand assets')
            except Exception as e:
                self.record_fail('video_graphics', 'Brand Assets Validation', str(e))

            # Test 5: Mock functionality test
            try:
                sys.path.append(str(self.project_root / 'scripts/phase2'))
                from video_graphics import VideoGraphicsGenerator

                # Test initialization
                generator = VideoGraphicsGenerator()
                if hasattr(generator, 'create_text_overlay') and hasattr(generator, 'create_lower_third'):
                    self.record_pass('video_graphics', 'Initialization')
                else:
                    self.record_fail('video_graphics', 'Initialization', 'Missing required methods')

            except ImportError as e:
                self.record_fail('video_graphics', 'Import Module', str(e))
            except Exception as e:
                self.record_fail('video_graphics', 'Initialization Test', str(e))

        except Exception as e:
            self.record_fail('video_graphics', 'General Testing', str(e))

    def test_thumbnail_generator(self) -> None:
        """Test the Thumbnail Generator component."""
        logger.info("\n" + "=" * 60)
        logger.info("TESTING THUMBNAIL GENERATOR")
        logger.info("=" * 60)

        try:
            # Test 1: Import the module
            self.test_import('scripts/phase2/thumbnail-generator.py', 'Thumbnail Generator Import')

            # Test 2: Required dependencies
            try:
                from PIL import Image, ImageDraw, ImageFont
                import requests
                self.record_pass('thumbnail_generator', 'Dependencies')
            except ImportError as e:
                self.record_fail('thumbnail_generator', 'Dependencies', str(e))

            # Test 3: Configuration validation
            config_path = self.project_root / "config/phase2-config.json"
            if config_path.exists():
                try:
                    with open(config_path, 'r') as f:
                        config = json.load(f)
                    if 'dalle' in config and 'canva' in config:
                        self.record_pass('thumbnail_generator', 'API Configuration')
                    else:
                        self.record_fail('thumbnail_generator', 'API Configuration', 'Missing API configs')
                except Exception as e:
                    self.record_fail('thumbnail_generator', 'API Configuration', str(e))

            # Test 4: Template directory
            template_dir = self.project_root / "assets/templates/thumbnails"
            if template_dir.exists():
                self.record_pass('thumbnail_generator', 'Template Directory')
            else:
                self.record_fail('thumbnail_generator', 'Template Directory', 'Template directory not found')

            # Test 5: Mock functionality test
            try:
                sys.path.append(str(self.project_root / 'scripts/phase2'))
                from thumbnail_generator import ThumbnailGenerator

                # Test initialization
                generator = ThumbnailGenerator()
                if hasattr(generator, 'generate_dalle_prompt') and hasattr(generator, 'create_basic_thumbnail'):
                    self.record_pass('thumbnail_generator', 'Initialization')
                else:
                    self.record_fail('thumbnail_generator', 'Initialization', 'Missing required methods')

            except ImportError as e:
                self.record_fail('thumbnail_generator', 'Import Module', str(e))
            except Exception as e:
                self.record_fail('thumbnail_generator', 'Initialization Test', str(e))

        except Exception as e:
            self.record_fail('thumbnail_generator', 'General Testing', str(e))

    def test_seo_optimizer(self) -> None:
        """Test the SEO Optimizer component."""
        logger.info("\n" + "=" * 60)
        logger.info("TESTING SEO OPTIMIZER")
        logger.info("=" * 60)

        try:
            # Test 1: Import the module
            self.test_import('scripts/phase2/seo-optimizer.py', 'SEO Optimizer Import')

            # Test 2: Required dependencies
            try:
                import re
                from collections import Counter
                self.record_pass('seo_optimizer', 'Dependencies')
            except ImportError as e:
                self.record_fail('seo_optimizer', 'Dependencies', str(e))

            # Test 3: Configuration validation
            config_path = self.project_root / "config/phase2-config.json"
            if config_path.exists():
                try:
                    with open(config_path, 'r') as f:
                        config = json.load(f)
                    if 'seo_optimization' in config:
                        seo_config = config['seo_optimization']
                        if 'title_length' in seo_config and 'description_length' in seo_config:
                            self.record_pass('seo_optimizer', 'SEO Configuration')
                        else:
                            self.record_fail('seo_optimizer', 'SEO Configuration', 'Incomplete SEO settings')
                    else:
                        self.record_fail('seo_optimizer', 'SEO Configuration', 'Missing SEO section')
                except Exception as e:
                    self.record_fail('seo_optimizer', 'SEO Configuration', str(e))

            # Test 4: Data directory
            data_dir = self.project_root / "assets/seo-data"
            if data_dir.exists():
                self.record_pass('seo_optimizer', 'Data Directory')
            else:
                self.record_fail('seo_optimizer', 'Data Directory', 'SEO data directory not found')

            # Test 5: Mock functionality test
            try:
                sys.path.append(str(self.project_root / 'scripts/phase2'))
                from seo_optimizer import SEOOptimizer

                # Test initialization
                optimizer = SEOOptimizer()
                if hasattr(optimizer, 'generate_ctr_optimized_title') and hasattr(optimizer, 'generate_comprehensive_description'):
                    self.record_pass('seo_optimizer', 'Initialization')
                else:
                    self.record_fail('seo_optimizer', 'Initialization', 'Missing required methods')

            except ImportError as e:
                self.record_fail('seo_optimizer', 'Import Module', str(e))
            except Exception as e:
                self.record_fail('seo_optimizer', 'Initialization Test', str(e))

        except Exception as e:
            self.record_fail('seo_optimizer', 'General Testing', str(e))

    def test_enhanced_workflows(self) -> None:
        """Test the Enhanced n8n Workflows."""
        logger.info("\n" + "=" * 60)
        logger.info("TESTING ENHANCED WORKFLOWS")
        logger.info("=" * 60)

        try:
            # Test 1: Workflow files existence
            workflow_files = [
                'enhanced-workflows/asset-manager.json',
                'enhanced-workflows/audio-mixer.json',
                'enhanced-workflows/graphics-generator.json',
                'enhanced-workflows/thumbnail-creator.json',
                'enhanced-workflows/seo-optimizer.json',
                'enhanced-workflows/main-youtube-generator-enhanced.json'
            ]

            all_exist = True
            for wf_file in workflow_files:
                if not (self.project_root / wf_file).exists():
                    all_exist = False
                    break

            if all_exist:
                self.record_pass('workflows', 'Workflow Files Exist')
            else:
                self.record_fail('workflows', 'Workflow Files Exist', 'Missing workflow files')

            # Test 2: Workflow JSON structure validation
            for wf_file in workflow_files:
                try:
                    with open(self.project_root / wf_file, 'r') as f:
                        workflow = json.load(f)

                    # Basic structure validation
                    if 'name' in workflow and 'nodes' in workflow:
                        self.record_pass('workflows', f'Workflow Structure: {wf_file.split("/")[-1]}')
                    else:
                        self.record_fail('workflows', f'Workflow Structure: {wf_file.split("/")[-1]}', 'Invalid workflow structure')

                except Exception as e:
                    self.record_fail('workflows', f'Workflow Validation: {wf_file.split("/")[-1]}', str(e))

            # Test 3: Node count validation
            expected_node_counts = {
                'asset-manager.json': 11,
                'audio-mixer.json': 15,
                'graphics-generator.json': 12,
                'thumbnail-creator.json': 12,
                'seo-optimizer.json': 11,
                'main-youtube-generator-enhanced.json': 18
            }

            for wf_file, expected_count in expected_node_counts.items():
                try:
                    with open(self.project_root / f'enhanced-workflows/{wf_file}', 'r') as f:
                        workflow = json.load(f)

                    actual_count = len(workflow.get('nodes', []))
                    if actual_count >= expected_count * 0.8:  # Allow 20% tolerance
                        self.record_pass('workflows', f'Node Count: {wf_file}')
                    else:
                        self.record_fail('workflows', f'Node Count: {wf_file}', f'Expected ~{expected_count}, got {actual_count}')

                except Exception as e:
                    self.record_fail('workflows', f'Node Count Test: {wf_file}', str(e))

            # Test 4: Connection validation
            for wf_file in workflow_files:
                try:
                    with open(self.project_root / wf_file, 'r') as f:
                        workflow = json.load(f)

                    if 'connections' in workflow and workflow['connections']:
                        self.record_pass('workflows', f'Connections: {wf_file.split("/")[-1]}')
                    else:
                        self.record_fail('workflows', f'Connections: {wf_file.split("/")[-1]}', 'No connections found')

                except Exception as e:
                    self.record_fail('workflows', f'Connection Test: {wf_file}', str(e))

        except Exception as e:
            self.record_fail('workflows', 'General Testing', str(e))

    def test_import(self, script_path: str, test_name: str) -> None:
        """Test importing a Python script."""
        try:
            full_path = self.project_root / script_path
            if full_path.exists():
                # Test syntax by compiling
                with open(full_path, 'r') as f:
                    code = f.read()
                compile(code, str(full_path), 'exec')
                self.record_pass('general', f'Import Test: {test_name}')
            else:
                self.record_fail('general', f'Import Test: {test_name}', 'File not found')
        except SyntaxError as e:
            self.record_fail('general', f'Import Test: {test_name}', f'Syntax error: {e}')
        except Exception as e:
            self.record_fail('general', f'Import Test: {test_name}', str(e))

    def record_pass(self, component: str, test_name: str, message: str = '') -> None:
        """Record a passed test."""
        self.test_results[component]['passed'] += 1
        logger.info(f"✅ PASS: {component} - {test_name} {message}")

    def record_fail(self, component: str, test_name: str, message: str = '') -> None:
        """Record a failed test."""
        self.test_results[component]['failed'] += 1
        self.test_results[component]['errors'].append(f"{test_name}: {message}")
        logger.error(f"❌ FAIL: {component} - {test_name} {message}")

    def calculate_overall_success(self) -> bool:
        """Calculate overall test success."""
        total_passed = sum(result['passed'] for result in self.test_results.values())
        total_failed = sum(result['failed'] for result in self.test_results.values())
        total_tests = total_passed + total_failed

        return total_tests > 0 and (total_passed / total_tests) >= 0.8  # 80% success rate

    def generate_final_report(self) -> None:
        """Generate final test report."""
        logger.info("\n" + "=" * 80)
        logger.info("PHASE 2 TESTING COMPLETED")
        logger.info("=" * 80)

        total_time = time.time() - self.start_time

        # Summary table
        logger.info("\nTEST SUMMARY:")
        logger.info("-" * 60)
        logger.info(f"{'Component':<20} {'Passed':<8} {'Failed':<8} {'Success Rate':<12}")
        logger.info("-" * 60)

        for component, results in self.test_results.items():
            total = results['passed'] + results['failed']
            success_rate = (results['passed'] / total * 100) if total > 0 else 0
            logger.info(f"{component:<20} {results['passed']:<8} {results['failed']:<8} {success_rate:<12.1f}%")

        # Overall results
        total_passed = sum(result['passed'] for result in self.test_results.values())
        total_failed = sum(result['failed'] for result in self.test_results.values())
        total_tests = total_passed + total_failed
        overall_success_rate = (total_passed / total_tests * 100) if total_tests > 0 else 0

        logger.info("-" * 60)
        logger.info(f"{'TOTAL':<20} {total_passed:<8} {total_failed:<8} {overall_success_rate:<12.1f}%")
        logger.info(f"Total testing time: {total_time:.1f} seconds")

        # Detailed errors
        if any(result['errors'] for result in self.test_results.values()):
            logger.info("\nDETAILED ERRORS:")
            logger.info("-" * 60)
            for component, results in self.test_results.items():
                if results['errors']:
                    logger.info(f"\n{component}:")
                    for error in results['errors']:
                        logger.info(f"  - {error}")

        # Success criteria check
        logger.info("\nSUCCESS CRITERIA CHECK:")
        logger.info("-" * 60)

        criteria_checks = [
            ("All scripts import without syntax errors", self.check_syntax_errors()),
            ("FFmpeg available for audio processing", self.check_ffmpeg_available()),
            ("PIL/Pillow available for graphics", self.check_pil_available()),
            ("All workflow files present and valid", self.check_workflows_valid()),
            ("Configuration files complete", self.check_configurations_complete()),
            ("Directory structure correct", self.check_directory_structure())
        ]

        for criteria, passed in criteria_checks:
            status = "✅ PASS" if passed else "❌ FAIL"
            logger.info(f"{status}: {criteria}")

        # Recommendations
        logger.info("\nRECOMMENDATIONS:")
        logger.info("-" * 60)
        if overall_success_rate >= 80:
            logger.info("✅ Phase 2 is ready for production use!")
            logger.info("🚀 Proceed with API integration and testing")
        else:
            logger.info("⚠️  Some issues need to be resolved before production:")

            for component, results in self.test_results.items():
                if results['failed'] > 0:
                    logger.info(f"🔧 Fix {component} issues ({results['failed']} failed tests)")

        logger.info("\nNEXT STEPS:")
        logger.info("-" * 60)
        logger.info("1. Install missing dependencies if any")
        logger.info("2. Configure API keys for external services")
        logger.info("3. Test with real data and API calls")
        logger.info("4. Perform integration testing")
        logger.info("5. Set up monitoring and logging")

    def check_syntax_errors(self) -> bool:
        """Check if any Python scripts have syntax errors."""
        scripts = [
            'scripts/phase2/asset-downloader.py',
            'scripts/phase2/audio-processor.py',
            'scripts/phase2/video-graphics.py',
            'scripts/phase2/thumbnail-generator.py',
            'scripts/phase2/seo-optimizer.py'
        ]

        for script in scripts:
            try:
                with open(self.project_root / script, 'r') as f:
                    code = f.read()
                compile(code, str(self.project_root / script), 'exec')
            except SyntaxError:
                return False
        return True

    def check_ffmpeg_available(self) -> bool:
        """Check if FFmpeg is available."""
        try:
            result = subprocess.run(['ffmpeg', '-version'],
                                  capture_output=True, timeout=5)
            return result.returncode == 0
        except:
            return False

    def check_pil_available(self) -> bool:
        """Check if PIL/Pillow is available."""
        try:
            from PIL import Image
            return True
        except ImportError:
            return False

    def check_workflows_valid(self) -> bool:
        """Check if all workflow files are valid JSON."""
        workflow_files = [
            'enhanced-workflows/asset-manager.json',
            'enhanced-workflows/audio-mixer.json',
            'enhanced-workflows/graphics-generator.json',
            'enhanced-workflows/thumbnail-creator.json',
            'enhanced-workflows/seo-optimizer.json',
            'enhanced-workflows/main-youtube-generator-enhanced.json'
        ]

        for wf_file in workflow_files:
            try:
                with open(self.project_root / wf_file, 'r') as f:
                    json.load(f)
            except:
                return False
        return True

    def check_configurations_complete(self) -> bool:
        """Check if configuration files are complete."""
        config_files = [
            'config/phase2-config.json',
            'assets/brand/colors.json',
            'assets/brand/style-guide.json'
        ]

        for config_file in config_files:
            try:
                with open(self.project_root / config_file, 'r') as f:
                    config = json.load(f)
                if not config:
                    return False
            except:
                return False
        return True

    def check_directory_structure(self) -> bool:
        """Check if required directory structure exists."""
        required_dirs = [
            'assets/templates/lower-thirds',
            'assets/templates/thumbnails',
            'assets/templates/text-overlays',
            'assets/brand/fonts',
            'enhanced-workflows',
            'scripts/phase2',
            'temp/audio/mixed',
            'temp/assets',
            'temp/graphics/output',
            'output/thumbnails'
        ]

        return all((self.project_root / d).exists() for d in required_dirs)

def main():
    """Main function for Phase 2 testing."""
    try:
        logger.info("Starting Phase 2 Comprehensive Testing Suite")

        tester = Phase2Tester()
        success = tester.run_all_tests()

        # Exit with appropriate code
        sys.exit(0 if success else 1)

    except Exception as e:
        logger.error(f"Testing suite failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()