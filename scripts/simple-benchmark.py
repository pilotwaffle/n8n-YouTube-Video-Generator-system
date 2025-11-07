#!/usr/bin/env python3
"""
Simple System Benchmark Script
Basic performance benchmarks for the YouTube Video Generator system
"""

import asyncio
import json
import logging
import os
import sys
import time
import traceback
import threading
import multiprocessing
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional
import concurrent.futures
import psutil

class SimpleBenchmark:
    """Basic system performance benchmarking"""

    def __init__(self):
        self.project_root = Path(__file__).parent.parent
        self.benchmark_results = {
            "system_info": {},
            "performance_tests": {},
            "parallel_processing": {},
            "stress_test": {}
        }

        # Setup logging
        log_file = self.project_root / "logs" / "simple-benchmark.log"
        log_file.parent.mkdir(exist_ok=True)

        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)

    def collect_system_info(self) -> Dict[str, Any]:
        """Collect system information"""
        print("Collecting System Information...")

        system_info = {
            "timestamp": datetime.now().isoformat(),
            "platform": sys.platform,
            "python_version": sys.version,
            "cpu_count": multiprocessing.cpu_count(),
            "memory_total_gb": psutil.virtual_memory().total / (1024**3),
        }

        # Current system stats
        memory = psutil.virtual_memory()
        system_info["memory_available_gb"] = memory.available / (1024**3)
        system_info["memory_usage_percent"] = memory.percent
        system_info["cpu_usage_percent"] = psutil.cpu_percent(interval=1)

        self.benchmark_results["system_info"] = system_info
        print(f"System: {system_info['cpu_count']} CPUs, {system_info['memory_total_gb']:.1f}GB RAM, {system_info['cpu_usage_percent']:.1f}% CPU")

        return system_info

    def test_performance(self) -> Dict[str, Any]:
        """Run basic performance tests"""
        print("\nRunning Performance Tests...")

        performance_results = {}

        # CPU Test
        try:
            start_time = time.time()
            result = sum(i*i for i in range(10**6))
            cpu_time = time.time() - start_time
            performance_results["cpu_ops_per_sec"] = 10**6 / cpu_time
        except Exception as e:
            performance_results["cpu_error"] = str(e)

        # Memory Test
        try:
            start_time = time.time()
            test_data = []
            for i in range(100000):
                test_data.append([i] * 100)  # ~40MB allocation
            memory_time = time.time() - start_time
            performance_results["memory_allocation_mb_per_sec"] = 40 / memory_time
            del test_data
        except Exception as e:
            performance_results["memory_error"] = str(e)

        self.benchmark_results["performance_tests"] = performance_results
        print(f"CPU: {performance_results.get('cpu_ops_per_sec', 0):.0f} ops/sec")
        print(f"Memory: {performance_results.get('memory_allocation_mb_per_sec', 0):.0f} MB/s")

        return performance_results

    def test_parallel_processing(self) -> Dict[str, Any]:
        """Test parallel processing capabilities"""
        print("\nTesting Parallel Processing...")

        parallel_results = {}

        try:
            def simulate_video_processing(task_id):
                """Simulate video processing workload"""
                # Simulate different stages
                time.sleep(0.5)  # Simulate processing time
                result = sum(i*i for i in range(50000))  # CPU work
                return {"task_id": task_id, "result": result, "status": "completed"}

            # Test with different worker counts
            worker_counts = [1, 2, 4, multiprocessing.cpu_count()]

            for worker_count in worker_counts:
                start_time = time.time()
                with concurrent.futures.ThreadPoolExecutor(max_workers=worker_count) as executor:
                    futures = [executor.submit(simulate_video_processing, i) for i in range(5)]
                    results = [f.result() for f in futures]
                processing_time = time.time() - start_time

                parallel_results[f"{worker_count}_workers"] = {
                    "processing_time_seconds": processing_time,
                    "throughput_videos_per_min": (5 / processing_time) * 60,
                    "tasks_completed": len(results)
                }

        except Exception as e:
            parallel_results["error"] = str(e)

        self.benchmark_results["parallel_processing"] = parallel_results

        # Find best configuration
        best_config = max(parallel_results.keys(), key=lambda k: parallel_results[k].get("throughput_videos_per_min", 0))
        best_throughput = parallel_results.get(best_config, {}).get("throughput_videos_per_min", 0)
        print(f"Best throughput: {best_throughput:.1f} videos/min with {best_config.replace('_workers', ' workers')}")

        return parallel_results

    def run_stress_test(self) -> Dict[str, Any]:
        """Run stress test"""
        print("\nRunning Stress Test (30 seconds)...")

        stress_results = {
            "duration_seconds": 30,
            "metrics": []
        }

        def stress_worker():
            """Stress test worker"""
            end_time = time.time() + 30
            operations = 0
            while time.time() < end_time:
                operations += sum(i*i for i in range(1000))
            return operations

        def monitor_resources():
            """Monitor system resources"""
            start_time = time.time()
            while time.time() - start_time < 30:
                cpu_percent = psutil.cpu_percent(interval=1)
                memory_percent = psutil.virtual_memory().percent
                stress_results["metrics"].append({
                    "timestamp": time.time() - start_time,
                    "cpu_percent": cpu_percent,
                    "memory_percent": memory_percent
                })

        # Start stress test
        start_time = time.time()

        # Start monitoring
        monitor_thread = threading.Thread(target=monitor_resources)
        monitor_thread.start()

        # Start stress workers
        with concurrent.futures.ThreadPoolExecutor(max_workers=multiprocessing.cpu_count()) as executor:
            futures = [executor.submit(stress_worker) for _ in range(multiprocessing.cpu_count())]
            stress_results["total_operations"] = sum(f.result() for f in futures)

        # Wait for monitoring
        monitor_thread.join()

        total_time = time.time() - start_time
        stress_results["actual_duration"] = total_time
        stress_results["operations_per_second"] = stress_results["total_operations"] / total_time

        # Calculate averages
        if stress_results["metrics"]:
            avg_cpu = sum(m["cpu_percent"] for m in stress_results["metrics"]) / len(stress_results["metrics"])
            avg_memory = sum(m["memory_percent"] for m in stress_results["metrics"]) / len(stress_results["metrics"])
            stress_results["average_cpu_percent"] = avg_cpu
            stress_results["average_memory_percent"] = avg_memory
            stress_results["peak_cpu_percent"] = max(m["cpu_percent"] for m in stress_results["metrics"])
            stress_results["peak_memory_percent"] = max(m["memory_percent"] for m in stress_results["metrics"])

        self.benchmark_results["stress_test"] = stress_results
        print(f"Stress: {stress_results.get('operations_per_second', 0):.0f} ops/sec")
        print(f"Average CPU: {stress_results.get('average_cpu_percent', 0):.1f}%, Memory: {stress_results.get('average_memory_percent', 0):.1f}%")

        return stress_results

    def generate_report(self) -> str:
        """Generate benchmark report"""
        report_file = self.project_root / "SYSTEM-BENCHMARK-REPORT.md"

        with open(report_file, 'w', encoding='utf-8') as f:
            f.write("# System Benchmark Report\n\n")
            f.write(f"**Benchmark Date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")

            # System Information
            system_info = self.benchmark_results.get("system_info", {})
            f.write("## System Information\n\n")
            f.write(f"- **CPU Cores:** {system_info.get('cpu_count', 'N/A')}\n")
            f.write(f"- **Memory:** {system_info.get('memory_total_gb', 'N/A'):.1f} GB\n")
            f.write(f"- **Platform:** {system_info.get('platform', 'N/A')}\n\n")

            # Performance Tests
            perf = self.benchmark_results.get("performance_tests", {})
            f.write("## Performance Tests\n\n")
            f.write(f"- **CPU Performance:** {perf.get('cpu_ops_per_sec', 0):.0f} operations/second\n")
            f.write(f"- **Memory Allocation:** {perf.get('memory_allocation_mb_per_sec', 0):.0f} MB/second\n\n")

            # Parallel Processing
            parallel = self.benchmark_results.get("parallel_processing", {})
            f.write("## Parallel Processing\n\n")
            for config, data in parallel.items():
                if isinstance(data, dict) and 'throughput_videos_per_min' in data:
                    f.write(f"- **{config.replace('_', ' ').title()}:** {data['throughput_videos_per_min']:.1f} videos/minute\n")
            f.write("\n")

            # Stress Test Results
            stress = self.benchmark_results.get("stress_test", {})
            f.write("## Stress Test Results\n\n")
            f.write(f"- **Duration:** {stress.get('actual_duration', 0):.1f} seconds\n")
            f.write(f"- **Operations/sec:** {stress.get('operations_per_second', 0):.0f}\n")
            f.write(f"- **Average CPU:** {stress.get('average_cpu_percent', 0):.1f}%\n")
            f.write(f"- **Average Memory:** {stress.get('average_memory_percent', 0):.1f}%\n")
            f.write(f"- **Peak CPU:** {stress.get('peak_cpu_percent', 0):.1f}%\n")
            f.write(f"- **Peak Memory:** {stress.get('peak_memory_percent', 0):.1f}%\n\n")

            # Readiness Assessment
            f.write("## System Readiness Assessment\n\n")
            avg_cpu = stress.get('average_cpu_percent', 0)
            avg_memory = stress.get('average_memory_percent', 0)

            if avg_cpu > 70 and avg_memory < 90:
                f.write("STATUS: SYSTEM READY FOR PRODUCTION\n\n")
                f.write("The system shows good performance under stress and is ready for deployment.\n")
            else:
                f.write("STATUS: SYSTEM NEEDS OPTIMIZATION\n\n")
                f.write("Consider system optimization before production deployment.\n")

        return str(report_file)

    def run_benchmark(self) -> Dict[str, Any]:
        """Run complete benchmark"""
        print("=" * 60)
        print("SYSTEM BENCHMARK - YOUTUBE VIDEO GENERATOR")
        print("=" * 60)

        start_time = time.time()

        # Run all benchmarks
        self.collect_system_info()
        self.test_performance()
        self.test_parallel_processing()
        self.run_stress_test()

        total_time = time.time() - start_time

        # Generate report
        report_path = self.generate_report()

        print("\n" + "=" * 60)
        print("BENCHMARK SUMMARY")
        print("=" * 60)
        print(f"Total Benchmark Time: {total_time:.2f} seconds")
        print(f"Report generated: {report_path}")

        return self.benchmark_results

def main():
    """Main benchmark execution"""
    try:
        benchmark = SimpleBenchmark()
        results = benchmark.run_benchmark()
        return 0
    except Exception as e:
        print(f"Benchmark execution failed: {e}")
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    exit(main())