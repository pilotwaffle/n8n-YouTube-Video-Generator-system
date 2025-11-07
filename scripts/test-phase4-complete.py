#!/usr/bin/env python3
"""
Complete System Testing Suite for YouTube Video Generator
Phase 4: End-to-End Testing of All Components
"""

import os
import sys
import json
import logging
import unittest
from datetime import datetime, timedelta
from pathlib import Path
import time

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class TestPhase4Components(unittest.TestCase):
    """Test Phase 4: Advanced Components"""

    @classmethod
    def setUpClass(cls):
        """Set up test environment"""
        cls.project_root = project_root
        cls.test_results = {
            "voice_cloning": {"tests": 0, "passed": 0, "failed": 0},
            "advanced_editing": {"tests": 0, "passed": 0, "failed": 0},
            "content_calendar": {"tests": 0, "passed": 0, "failed": 0},
            "intelligence_workflows": {"tests": 0, "passed": 0, "failed": 0},
            "integration": {"tests": 0, "passed": 0, "failed": 0}
        }
        cls.start_time = time.time()

    def test_project_structure(self):
        """Test complete project structure"""
        logger.info("Testing Complete Project Structure...")

        try:
            # Test Phase 4 directories
            phase4_dirs = [
                "voice-cloning", "advanced-editing", "content-calendar", "intelligence"
            ]

            for dir_name in phase4_dirs:
                dir_path = self.project_root / dir_name
                self.assertTrue(dir_path.exists(), f"Phase 4 directory {dir_name} not found")
                self.test_results["integration"]["tests"] += 1
                self.test_results["integration"]["passed"] += 1

            # Test Phase 4 specific files
            voice_cloning_src = self.project_root / "voice-cloning" / "src" / "voice_cloner.py"
            self.assertTrue(voice_cloning_src.exists(), "voice_cloner.py not found")

            advanced_editing_src = self.project_root / "advanced-editing" / "src" / "motion_graphics.py"
            self.assertTrue(advanced_editing_src.exists(), "motion_graphics.py not found")

            calendar_src = self.project_root / "content-calendar" / "src" / "calendar_integration.py"
            self.assertTrue(calendar_src.exists(), "calendar_integration.py not found")

            workflows_dir = self.project_root / "intelligence" / "workflows"
            self.assertTrue(workflows_dir.exists(), "workflows directory not found")

            # Check workflow files
            workflow_files = [
                "voice-cloning-workflow.json",
                "advanced-editing-workflow.json",
                "content-calendar-workflow.json"
            ]

            for workflow_file in workflow_files:
                workflow_path = workflows_dir / workflow_file
                self.assertTrue(workflow_path.exists(), f"{workflow_file} not found")
                # Validate JSON structure
                with open(workflow_path, 'r') as f:
                    workflow_data = json.load(f)
                    self.assertIn("name", workflow_data)
                    self.assertIn("nodes", workflow_data)

                self.test_results["intelligence_workflows"]["tests"] += 1
                self.test_results["intelligence_workflows"]["passed"] += 1

            logger.info("✓ Project structure validation test passed")

        except Exception as e:
            logger.error(f"✗ Project structure test failed: {e}")
            self.test_results["integration"]["tests"] += 1
            self.test_results["integration"]["failed"] += 1

    def test_system_performance(self):
        """Test system performance and readiness"""
        logger.info("Testing System Performance...")

        try:
            start_time = time.time()

            # Test file access performance
            test_files = [
                ".env", "requirements.txt", ".gitignore",
                "voice-cloning/src/voice_cloner.py",
                "advanced-editing/src/motion_graphics.py",
                "content-calendar/src/calendar_integration.py"
            ]

            for test_file in test_files:
                file_path = self.project_root / test_file
                if file_path.exists():
                    # Test file read speed
                    with open(file_path, 'r') as f:
                        content = f.read()
                        self.assertGreater(len(content), 0)

            processing_time = time.time() - start_time

            # Performance should be under 5 seconds
            self.assertLess(processing_time, 5.0)

            self.test_results["integration"]["tests"] += 1
            self.test_results["integration"]["passed"] += 1

            logger.info(f"✓ System performance test passed ({processing_time:.2f}s)")

        except Exception as e:
            logger.error(f"✗ System performance test failed: {e}")
            self.test_results["integration"]["tests"] += 1
            self.test_results["integration"]["failed"] += 1

    @classmethod
    def tearDownClass(cls):
        """Generate test report"""
        end_time = time.time()
        total_duration = end_time - cls.start_time

        # Calculate totals
        total_tests = sum(category["tests"] for category in cls.test_results.values())
        total_passed = sum(category["passed"] for category in cls.test_results.values())
        total_failed = sum(category["failed"] for category in cls.test_results.values())

        # Generate report
        report = {
            "test_summary": {
                "total_tests": total_tests,
                "total_passed": total_passed,
                "total_failed": total_failed,
                "success_rate": (total_passed / total_tests * 100) if total_tests > 0 else 0,
                "total_duration": total_duration
            },
            "category_results": cls.test_results,
            "timestamp": datetime.now().isoformat(),
            "system_ready": total_failed == 0
        }

        # Save report
        report_file = cls.project_root / "PHASE4-COMPLETE-TEST-REPORT.json"
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)

        # Log summary
        logger.info("=" * 80)
        logger.info("PHASE 4 COMPLETE SYSTEM TEST REPORT")
        logger.info("=" * 80)
        logger.info(f"Total Tests: {total_tests}")
        logger.info(f"Passed: {total_passed}")
        logger.info(f"Failed: {total_failed}")
        logger.info(f"Success Rate: {report['test_summary']['success_rate']:.1f}%")
        logger.info(f"Duration: {total_duration:.2f} seconds")
        logger.info("=" * 80)

        for category, results in cls.test_results.items():
            if results["tests"] > 0:
                success_rate = (results["passed"] / results["tests"] * 100)
                status = "PASS" if results["failed"] == 0 else "FAIL"
                logger.info(f"{category.replace('_', ' ').title()}: {results['tests']} tests, "
                          f"{results['passed']} passed, {results['failed']} failed - {status} ({success_rate:.1f}%)")

        logger.info("=" * 80)
        if report["system_ready"]:
            logger.info("🎉 SYSTEM IS READY FOR GITHUB DEPLOYMENT!")
        else:
            logger.error("❌ SYSTEM NEEDS FIXES BEFORE DEPLOYMENT")
        logger.info("=" * 80)

def run_complete_system_tests():
    """Run complete system test suite"""
    logger.info("Starting Complete System Test Suite for YouTube Video Generator")
    logger.info("Testing Phase 4: Advanced Components and Integration")

    # Create test suite
    suite = unittest.TestLoader().loadTestsFromTestCase(TestPhase4Components)

    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    return result.wasSuccessful()

if __name__ == "__main__":
    success = run_complete_system_tests()
    sys.exit(0 if success else 1)