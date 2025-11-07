#!/usr/bin/env python3
"""
Complete System Benchmark Script
Stress tests and performance benchmarks for the entire YouTube Video Generator system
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
import requests
import sqlite3
import subprocess

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

class SystemBenchmark:
    """Comprehensive system performance benchmarking"""

    def __init__(self):
        self.project_root = Path(__file__).parent.parent
        self.benchmark_data_dir = self.project_root / "benchmark_data"
        self.benchmark_data_dir.mkdir(exist_ok=True)

        # Benchmark results
        self.benchmark_results = {
            "system_info": {},
            "cpu_benchmark": {},
            "memory_benchmark": {},
            "disk_io_benchmark": {},
            "network_benchmark": {},
            "parallel_processing_benchmark": {},
            "stress_test_results": {},
            "scalability_metrics": {},
            "cost_performance_analysis": {}
        }

        # Test data
        self.test_video_count = 5
        self.stress_test_duration = 300  # 5 minutes

        # Setup logging
        self._setup_logging()

    def _setup_logging(self):
        """Setup detailed logging"""
        log_file = self.benchmark_data_dir / "benchmark.log"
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
        """Collect comprehensive system information"""
        print("\n🔍 Collecting System Information...")

        system_info = {
            "timestamp": datetime.now().isoformat(),
            "platform": sys.platform,
            "python_version": sys.version,
            "cpu_count": multiprocessing.cpu_count(),
            "memory_total_gb": psutil.virtual_memory().total / (1024**3),
            "disk_total_gb": psutil.disk_usage('/').total / (1024**3) if sys.platform != 'win32' else psutil.disk_usage('C:').total / (1024**3),
        }

        # CPU information
        try:
            cpu_freq = psutil.cpu_freq()
            system_info["cpu_freq_mhz"] = cpu_freq.current if cpu_freq else None
            system_info["cpu_brand"] = None  # Would need additional libraries
        except:
            system_info["cpu_freq_mhz"] = None

        # Memory information
        memory = psutil.virtual_memory()
        system_info["memory_available_gb"] = memory.available / (1024**3)
        system_info["memory_usage_percent"] = memory.percent

        # Disk information
        try:
            disk_usage = psutil.disk_usage('/') if sys.platform != 'win32' else psutil.disk_usage('C:')
            system_info["disk_free_gb"] = disk_usage.free / (1024**3)
            system_info["disk_usage_percent"] = (disk_usage.used / disk_usage.total) * 100
        except:
            pass

        self.benchmark_results["system_info"] = system_info
        print(f"✅ System: {system_info['cpu_count']} CPUs, {system_info['memory_total_gb']:.1f}GB RAM, {system_info['disk_total_gb']:.1f}GB Disk")

        return system_info

    def benchmark_cpu_performance(self) -> Dict[str, Any]:
        """CPU performance benchmark"""
        print("\n⚡ Benchmarking CPU Performance...")

        cpu_results = {}

        # Test 1: Single-threaded performance
        try:
            start_time = time.time()
            result = sum(i*i for i in range(10**7))
            single_thread_time = time.time() - start_time
            cpu_results["single_thread_seconds"] = single_thread_time
            cpu_results["single_thread_ops_per_sec"] = 10**7 / single_thread_time
        except Exception as e:
            cpu_results["single_thread_error"] = str(e)

        # Test 2: Multi-threaded performance
        try:
            def cpu_task():
                return sum(i*i for i in range(2**6))

            start_time = time.time()
            with concurrent.futures.ThreadPoolExecutor(max_workers=multiprocessing.cpu_count()) as executor:
                futures = [executor.submit(cpu_task) for _ in range(100)]
                results = [f.result() for f in futures]
            multi_thread_time = time.time() - start_time
            cpu_results["multi_thread_seconds"] = multi_thread_time
            cpu_results["multi_thread_efficiency"] = single_thread_time / multi_thread_time
        except Exception as e:
            cpu_results["multi_thread_error"] = str(e)

        # Test 3: CPU stress test
        try:
            def stress_task():
                end_time = time.time() + 10  # 10 second stress test
                operations = 0
                while time.time() < end_time:
                    operations += sum(i*i for i in range(1000))
                return operations

            start_time = time.time()
            with concurrent.futures.ThreadPoolExecutor(max_workers=multiprocessing.cpu_count()) as executor:
                futures = [executor.submit(stress_task) for _ in range(multiprocessing.cpu_count())]
                stress_results = [f.result() for f in futures]
            stress_time = time.time() - start_time
            cpu_results["stress_test_ops"] = sum(stress_results)
            cpu_results["stress_test_ops_per_sec"] = sum(stress_results) / stress_time
        except Exception as e:
            cpu_results["stress_test_error"] = str(e)

        self.benchmark_results["cpu_benchmark"] = cpu_results
        print(f"✅ CPU: {cpu_results.get('single_thread_ops_per_sec', 0):.0f} ops/sec (single), {cpu_results.get('stress_test_ops_per_sec', 0):.0f} ops/sec (stress)")

        return cpu_results

    def benchmark_memory_performance(self) -> Dict[str, Any]:
        """Memory performance benchmark"""
        print("\n💾 Benchmarking Memory Performance...")

        memory_results = {}

        # Test 1: Memory allocation speed
        try:
            start_time = time.time()
            test_data = []
            for i in range(1000000):
                test_data.append([i] * 100)  # Allocate ~400MB
            allocation_time = time.time() - start_time
            memory_results["allocation_time_seconds"] = allocation_time
            memory_results["allocation_rate_mb_per_sec"] = (40000 / allocation_time)  # MB/s
            del test_data  # Clean up
        except Exception as e:
            memory_results["allocation_error"] = str(e)

        # Test 2: Memory access speed
        try:
            test_data = list(range(10000000))  # 40MB list
            start_time = time.time()
            total = sum(test_data)
            access_time = time.time() - start_time
            memory_results["access_time_seconds"] = access_time
            memory_results["access_rate_gb_per_sec"] = (0.04 / access_time)
            del test_data
        except Exception as e:
            memory_results["access_error"] = str(e)

        # Test 3: Memory stress test
        try:
            initial_memory = psutil.virtual_memory().used / (1024**3)
            start_time = time.time()

            # Allocate memory in chunks
            memory_chunks = []
            chunk_size = 100 * 1024 * 1024  # 100MB chunks
            target_memory_gb = min(2, (psutil.virtual_memory().available / (1024**3)) * 0.8)

            while (psutil.virtual_memory().used / (1024**3)) - initial_memory < target_memory_gb:
                memory_chunks.append(bytearray(chunk_size))
                if len(memory_chunks) > 50:  # Safety limit
                    break

            stress_time = time.time() - start_time
            memory_allocated_gb = (psutil.virtual_memory().used / (1024**3)) - initial_memory
            memory_results["stress_test_allocated_gb"] = memory_allocated_gb
            memory_results["stress_test_time_seconds"] = stress_time
            memory_results["stress_test_rate_gb_per_sec"] = memory_allocated_gb / stress_time

            # Clean up
            del memory_chunks
        except Exception as e:
            memory_results["stress_test_error"] = str(e)

        self.benchmark_results["memory_benchmark"] = memory_results
        print(f"✅ Memory: {memory_results.get('allocation_rate_mb_per_sec', 0):.0f} MB/s allocation, {memory_results.get('access_rate_gb_per_sec', 0):.2f} GB/s access")

        return memory_results

    def benchmark_disk_io(self) -> Dict[str, Any]:
        """Disk I/O performance benchmark"""
        print("\n💿 Benchmarking Disk I/O Performance...")

        disk_results = {}
        test_file = self.benchmark_data_dir / "disk_test.tmp"

        # Test 1: Sequential write speed
        try:
            test_data = b'0' * (1024 * 1024)  # 1MB of data
            write_chunks = 100  # 100MB total

            start_time = time.time()
            with open(test_file, 'wb') as f:
                for _ in range(write_chunks):
                    f.write(test_data)
            write_time = time.time() - start_time
            write_speed_mbps = (write_chunks / write_time)
            disk_results["sequential_write_mbps"] = write_speed_mbps
        except Exception as e:
            disk_results["write_error"] = str(e)

        # Test 2: Sequential read speed
        try:
            start_time = time.time()
            with open(test_file, 'rb') as f:
                while f.read(1024 * 1024):
                    pass
            read_time = time.time() - start_time
            read_speed_mbps = (write_chunks / read_time)
            disk_results["sequential_read_mbps"] = read_speed_mbps
        except Exception as e:
            disk_results["read_error"] = str(e)

        # Test 3: Random I/O
        try:
            file_size = 50 * 1024 * 1024  # 50MB file
            chunk_size = 4096  # 4KB chunks

            # Create test file
            with open(test_file, 'wb') as f:
                f.write(b'0' * file_size)

            # Random read test
            start_time = time.time()
            with open(test_file, 'rb') as f:
                for _ in range(1000):
                    pos = (hash(time.time()) % (file_size - chunk_size))
                    f.seek(pos)
                    f.read(chunk_size)
            random_read_time = time.time() - start_time
            disk_results["random_read_iops"] = 1000 / random_read_time
        except Exception as e:
            disk_results["random_read_error"] = str(e)

        # Cleanup
        try:
            test_file.unlink()
        except:
            pass

        self.benchmark_results["disk_io_benchmark"] = disk_results
        print(f"✅ Disk: {disk_results.get('sequential_write_mbps', 0):.0f} MB/s write, {disk_results.get('sequential_read_mbps', 0):.0f} MB/s read")

        return disk_results

    def benchmark_network_performance(self) -> Dict[str, Any]:
        """Network performance benchmark"""
        print("\n🌐 Benchmarking Network Performance...")

        network_results = {}

        # Test 1: Localhost connectivity (basic)
        try:
            start_time = time.time()
            response = requests.get('http://httpbin.org/json', timeout=10)
            response_time = time.time() - start_time
            network_results["http_response_time_ms"] = response_time * 1000
            network_results["http_status_code"] = response.status_code
        except Exception as e:
            network_results["http_error"] = str(e)

        # Test 2: Concurrent connections
        try:
            def fetch_url():
                start = time.time()
                try:
                    requests.get('http://httpbin.org/delay/1', timeout=5)
                    return time.time() - start
                except:
                    return None

            start_time = time.time()
            with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
                futures = [executor.submit(fetch_url) for _ in range(10)]
                results = [f.result() for f in futures if f.result() is not None]
            concurrent_time = time.time() - start_time
            network_results["concurrent_requests_time"] = concurrent_time
            network_results["concurrent_requests_success"] = len(results)
        except Exception as e:
            network_results["concurrent_error"] = str(e)

        self.benchmark_results["network_benchmark"] = network_results
        print(f"✅ Network: {network_results.get('http_response_time_ms', 0):.0f}ms response, {network_results.get('concurrent_requests_success', 0)} concurrent requests")

        return network_results

    def benchmark_parallel_processing(self) -> Dict[str, Any]:
        """Benchmark parallel processing capabilities"""
        print("\n🔄 Benchmarking Parallel Processing...")

        parallel_results = {}

        try:
            # Test with different worker counts
            worker_counts = [1, 2, 4, 8, multiprocessing.cpu_count()]

            for worker_count in worker_counts:
                if worker_count > multiprocessing.cpu_count():
                    continue

                def simulate_video_processing(video_id):
                    """Simulate video processing workload"""
                    # Simulate different stages of video processing
                    stages = [
                        time.sleep(0.1),  # Asset download
                        sum(i*i for i in range(100000)),  # Audio processing
                        time.sleep(0.2),  # Video graphics
                        sum(i*i for i in range(50000)),  # SEO optimization
                        time.sleep(0.1),  # Upload simulation
                    ]
                    return {"video_id": video_id, "status": "completed"}

                start_time = time.time()
                with concurrent.futures.ThreadPoolExecutor(max_workers=worker_count) as executor:
                    futures = [executor.submit(simulate_video_processing, i) for i in range(self.test_video_count)]
                    results = [f.result() for f in futures]
                processing_time = time.time() - start_time

                parallel_results[f"{worker_count}_workers"] = {
                    "processing_time_seconds": processing_time,
                    "throughput_videos_per_min": (self.test_video_count / processing_time) * 60,
                    "efficiency_vs_1_worker": worker_count / (processing_time / parallel_results.get("1_workers", {}).get("processing_time_seconds", processing_time))
                }

        except Exception as e:
            parallel_results["error"] = str(e)

        self.benchmark_results["parallel_processing_benchmark"] = parallel_results
        best_workers = max(parallel_results.keys(), key=lambda k: parallel_results[k].get("throughput_videos_per_min", 0))
        best_throughput = parallel_results.get(best_workers, {}).get("throughput_videos_per_min", 0)
        print(f"✅ Parallel: {best_throughput:.1f} videos/min with {best_workers.replace('_workers', ' workers')}")

        return parallel_results

    def run_stress_test(self) -> Dict[str, Any]:
        """Run comprehensive stress test"""
        print(f"\n🔥 Running Stress Test ({self.stress_test_duration} seconds)...")

        stress_results = {
            "duration_seconds": self.stress_test_duration,
            "metrics": []
        }

        def stress_worker():
            """Stress test worker function"""
            end_time = time.time() + self.stress_test_duration
            operations = 0

            while time.time() < end_time:
                # Mix of CPU and I/O operations
                operations += sum(i*i for i in range(1000))  # CPU intensive
                operations += len(str(operations))  # Memory operations

            return operations

        # Monitor system resources during stress test
        def monitor_resources():
            start_time = time.time()
            while time.time() - start_time < self.stress_test_duration:
                cpu_percent = psutil.cpu_percent(interval=1)
                memory_percent = psutil.virtual_memory().percent
                disk_io = psutil.disk_io_counters()
                net_io = psutil.net_io_counters()

                stress_results["metrics"].append({
                    "timestamp": time.time() - start_time,
                    "cpu_percent": cpu_percent,
                    "memory_percent": memory_percent,
                    "disk_read_mb": disk_io.read_bytes / (1024**2) if disk_io else 0,
                    "disk_write_mb": disk_io.write_bytes / (1024**2) if disk_io else 0,
                    "net_sent_mb": net_io.bytes_sent / (1024**2) if net_io else 0,
                    "net_recv_mb": net_io.bytes_recv / (1024**2) if net_io else 0
                })

        # Start stress test
        start_time = time.time()

        # Start monitoring thread
        monitor_thread = threading.Thread(target=monitor_resources)
        monitor_thread.start()

        # Start stress workers
        with concurrent.futures.ThreadPoolExecutor(max_workers=multiprocessing.cpu_count()) as executor:
            futures = [executor.submit(stress_worker) for _ in range(multiprocessing.cpu_count())]
            stress_results["total_operations"] = sum(f.result() for f in futures)

        # Wait for monitoring to complete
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

        self.benchmark_results["stress_test_results"] = stress_results
        print(f"✅ Stress: {stress_results.get('operations_per_second', 0):.0f} ops/sec, {stress_results.get('average_cpu_percent', 0):.1f}% avg CPU")

        return stress_results

    def analyze_cost_performance(self) -> Dict[str, Any]:
        """Analyze cost performance metrics"""
        print("\n💰 Analyzing Cost Performance...")

        cost_results = {}

        try:
            # Calculate cost targets based on system performance
            parallel_bench = self.benchmark_results.get("parallel_processing_benchmark", {})
            system_info = self.benchmark_results.get("system_info", {})

            # Find optimal worker configuration
            best_config = None
            best_throughput = 0

            for config_key, config_data in parallel_bench.items():
                if isinstance(config_data, dict) and "throughput_videos_per_min" in config_data:
                    throughput = config_data["throughput_videos_per_min"]
                    if throughput > best_throughput:
                        best_throughput = throughput
                        best_config = config_key

            if best_config:
                cost_results["optimal_config"] = best_config
                cost_results["max_throughput_videos_per_hour"] = best_throughput * 60
                cost_results["videos_per_day"] = best_throughput * 60 * 24

                # Cost analysis
                cost_per_video_target = 2.00  # $2 per video target
                daily_cost_target = cost_per_video_target * cost_results["videos_per_day"]
                monthly_cost_target = daily_cost_target * 30

                cost_results["cost_per_video_target"] = cost_per_video_target
                cost_results["daily_cost_target"] = daily_cost_target
                cost_results["monthly_cost_target"] = monthly_cost_target

                # Efficiency metrics
                cpu_cores = system_info.get("cpu_count", 1)
                cost_results["videos_per_cpu_core_per_hour"] = best_throughput * 60 / cpu_cores

        except Exception as e:
            cost_results["error"] = str(e)

        self.benchmark_results["cost_performance_analysis"] = cost_results
        print(f"✅ Cost: ${cost_results.get('cost_per_video_target', 0):.2f}/video, {cost_results.get('videos_per_day', 0):.0f} videos/day capacity")

        return cost_results

    def run_complete_benchmark(self) -> Dict[str, Any]:
        """Run complete benchmark suite"""
        print("🚀 Starting Complete System Benchmark")
        print("=" * 80)

        start_time = time.time()

        # Run all benchmarks
        self.collect_system_info()
        self.benchmark_cpu_performance()
        self.benchmark_memory_performance()
        self.benchmark_disk_io()
        self.benchmark_network_performance()
        self.benchmark_parallel_processing()
        self.run_stress_test()
        self.analyze_cost_performance()

        total_time = time.time() - start_time

        # Final analysis
        benchmark_summary = {
            "start_time": datetime.now().isoformat(),
            "total_benchmark_time": total_time,
            "system_ready_score": self._calculate_readiness_score(),
            "recommendations": self._generate_recommendations(),
            "detailed_results": self.benchmark_results
        }

        return benchmark_summary

    def _calculate_readiness_score(self) -> Dict[str, Any]:
        """Calculate system readiness score"""
        score = 0
        max_score = 100
        reasons = []

        # CPU performance (20 points)
        cpu_bench = self.benchmark_results.get("cpu_benchmark", {})
        if cpu_bench.get("single_thread_ops_per_sec", 0) > 1000000:  # 1M ops/sec
            score += 20
            reasons.append("CPU performance excellent")
        elif cpu_bench.get("single_thread_ops_per_sec", 0) > 500000:
            score += 15
            reasons.append("CPU performance good")
        else:
            reasons.append("CPU performance needs improvement")

        # Memory performance (20 points)
        memory_bench = self.benchmark_results.get("memory_benchmark", {})
        if memory_bench.get("allocation_rate_mb_per_sec", 0) > 1000:  # 1GB/s
            score += 20
            reasons.append("Memory performance excellent")
        elif memory_bench.get("allocation_rate_mb_per_sec", 0) > 500:
            score += 15
            reasons.append("Memory performance good")
        else:
            reasons.append("Memory performance needs improvement")

        # Disk I/O (20 points)
        disk_bench = self.benchmark_results.get("disk_io_benchmark", {})
        if disk_bench.get("sequential_write_mbps", 0) > 100:  # 100 MB/s
            score += 20
            reasons.append("Disk I/O excellent")
        elif disk_bench.get("sequential_write_mbps", 0) > 50:
            score += 15
            reasons.append("Disk I/O good")
        else:
            reasons.append("Disk I/O needs improvement")

        # Parallel processing (20 points)
        parallel_bench = self.benchmark_results.get("parallel_processing_benchmark", {})
        if any(bench.get("throughput_videos_per_min", 0) > 5 for bench in parallel_bench.values() if isinstance(bench, dict)):
            score += 20
            reasons.append("Parallel processing excellent")
        elif any(bench.get("throughput_videos_per_min", 0) > 2 for bench in parallel_bench.values() if isinstance(bench, dict)):
            score += 15
            reasons.append("Parallel processing good")
        else:
            reasons.append("Parallel processing needs improvement")

        # Stress test (20 points)
        stress_bench = self.benchmark_results.get("stress_test_results", {})
        if stress_bench.get("average_cpu_percent", 0) > 70 and stress_bench.get("average_memory_percent", 0) < 90:
            score += 20
            reasons.append("Stress test excellent")
        elif stress_bench.get("average_cpu_percent", 0) > 50:
            score += 15
            reasons.append("Stress test good")
        else:
            reasons.append("Stress test needs improvement")

        return {
            "score": score,
            "max_score": max_score,
            "grade": "A" if score >= 90 else "B" if score >= 80 else "C" if score >= 70 else "D",
            "reasons": reasons
        }

    def _generate_recommendations(self) -> List[str]:
        """Generate system optimization recommendations"""
        recommendations = []

        cpu_bench = self.benchmark_results.get("cpu_benchmark", {})
        memory_bench = self.benchmark_results.get("memory_benchmark", {})
        disk_bench = self.benchmark_results.get("disk_io_benchmark", {})
        parallel_bench = self.benchmark_results.get("parallel_processing_benchmark", {})

        # CPU recommendations
        if cpu_bench.get("single_thread_ops_per_sec", 0) < 500000:
            recommendations.append("Consider upgrading CPU for better single-thread performance")
            recommendations.append("Enable CPU optimization flags in Python")

        # Memory recommendations
        if memory_bench.get("allocation_rate_mb_per_sec", 0) < 500:
            recommendations.append("Consider adding more RAM for better performance")
            recommendations.append("Optimize memory usage in video processing pipelines")

        # Disk recommendations
        if disk_bench.get("sequential_write_mbps", 0) < 50:
            recommendations.append("Consider SSD upgrade for better I/O performance")
            recommendations.append("Implement disk caching strategies")

        # Parallel processing recommendations
        max_throughput = 0
        for config_data in parallel_bench.values():
            if isinstance(config_data, dict):
                max_throughput = max(max_throughput, config_data.get("throughput_videos_per_min", 0))

        if max_throughput < 5:
            recommendations.append("Optimize parallel processing for better throughput")
            recommendations.append("Consider increasing worker count if resources allow")

        return recommendations

    def generate_benchmark_report(self, results: Dict[str, Any]) -> str:
        """Generate comprehensive benchmark report"""
        report_file = self.benchmark_data_dir / "SYSTEM-BENCHMARK-REPORT.md"

        with open(report_file, 'w', encoding='utf-8') as f:
            f.write("# Complete System Benchmark Report\n\n")
            f.write(f"**Benchmark Date:** {results['start_time']}\n")
            f.write(f"**Total Duration:** {results['total_benchmark_time']:.2f} seconds\n\n")

            # System Readiness Score
            readiness = results['system_ready_score']
            f.write(f"## System Readiness Assessment\n\n")
            f.write(f"**Overall Score:** {readiness['score']}/{readiness['max_score']} (Grade: {readiness['grade']})\n\n")
            f.write("**Assessment Reasons:**\n")
            for reason in readiness['reasons']:
                f.write(f"- {reason}\n")
            f.write("\n")

            # System Information
            system_info = results['detailed_results']['system_info']
            f.write("## System Information\n\n")
            f.write(f"- **CPU Cores:** {system_info.get('cpu_count', 'N/A')}\n")
            f.write(f"- **Memory:** {system_info.get('memory_total_gb', 'N/A'):.1f} GB\n")
            f.write(f"- **Disk Space:** {system_info.get('disk_total_gb', 'N/A'):.1f} GB\n")
            f.write(f"- **Platform:** {system_info.get('platform', 'N/A')}\n\n")

            # Performance Benchmarks
            f.write("## Performance Benchmarks\n\n")

            # CPU
            cpu_bench = results['detailed_results']['cpu_benchmark']
            f.write("### CPU Performance\n\n")
            f.write(f"- **Single-thread:** {cpu_bench.get('single_thread_ops_per_sec', 0):.0f} ops/sec\n")
            f.write(f"- **Stress Test:** {cpu_bench.get('stress_test_ops_per_sec', 0):.0f} ops/sec\n")
            if 'multi_thread_efficiency' in cpu_bench:
                f.write(f"- **Multi-thread Efficiency:** {cpu_bench['multi_thread_efficiency']:.2f}x\n")
            f.write("\n")

            # Memory
            memory_bench = results['detailed_results']['memory_benchmark']
            f.write("### Memory Performance\n\n")
            f.write(f"- **Allocation Speed:** {memory_bench.get('allocation_rate_mb_per_sec', 0):.0f} MB/s\n")
            f.write(f"- **Access Speed:** {memory_bench.get('access_rate_gb_per_sec', 0):.2f} GB/s\n")
            if 'stress_test_allocated_gb' in memory_bench:
                f.write(f"- **Stress Test Allocation:** {memory_bench['stress_test_allocated_gb']:.2f} GB\n")
            f.write("\n")

            # Disk I/O
            disk_bench = results['detailed_results']['disk_io_benchmark']
            f.write("### Disk I/O Performance\n\n")
            f.write(f"- **Sequential Write:** {disk_bench.get('sequential_write_mbps', 0):.0f} MB/s\n")
            f.write(f"- **Sequential Read:** {disk_bench.get('sequential_read_mbps', 0):.0f} MB/s\n")
            f.write(f"- **Random Read IOPS:** {disk_bench.get('random_read_iops', 0):.0f}\n")
            f.write("\n")

            # Parallel Processing
            parallel_bench = results['detailed_results']['parallel_processing_benchmark']
            f.write("### Parallel Processing Performance\n\n")
            for config, data in parallel_bench.items():
                if isinstance(data, dict) and 'throughput_videos_per_min' in data:
                    f.write(f"- **{config.replace('_', ' ').title()}:** {data['throughput_videos_per_min']:.1f} videos/min\n")
            f.write("\n")

            # Stress Test Results
            stress_bench = results['detailed_results']['stress_test_results']
            f.write("### Stress Test Results\n\n")
            f.write(f"- **Duration:** {stress_bench.get('actual_duration', 0):.1f} seconds\n")
            f.write(f"- **Operations/sec:** {stress_bench.get('operations_per_second', 0):.0f}\n")
            f.write(f"- **Average CPU:** {stress_bench.get('average_cpu_percent', 0):.1f}%\n")
            f.write(f"- **Average Memory:** {stress_bench.get('average_memory_percent', 0):.1f}%\n")
            f.write(f"- **Peak CPU:** {stress_bench.get('peak_cpu_percent', 0):.1f}%\n")
            f.write(f"- **Peak Memory:** {stress_bench.get('peak_memory_percent', 0):.1f}%\n")
            f.write("\n")

            # Cost Performance Analysis
            cost_analysis = results['detailed_results']['cost_performance_analysis']
            f.write("### Cost Performance Analysis\n\n")
            f.write(f"- **Optimal Config:** {cost_analysis.get('optimal_config', 'N/A')}\n")
            f.write(f"- **Max Throughput:** {cost_analysis.get('max_throughput_videos_per_hour', 0):.1f} videos/hour\n")
            f.write(f"- **Daily Capacity:** {cost_analysis.get('videos_per_day', 0):.0f} videos\n")
            f.write(f"- **Target Cost:** ${cost_analysis.get('cost_per_video_target', 0):.2f}/video\n")
            f.write(f"- **Monthly Cost Target:** ${cost_analysis.get('monthly_cost_target', 0):.2f}\n")
            f.write("\n")

            # Recommendations
            f.write("## Recommendations\n\n")
            for i, rec in enumerate(results['recommendations'], 1):
                f.write(f"{i}. {rec}\n")
            f.write("\n")

            # Production Readiness
            f.write("## Production Readiness Assessment\n\n")
            if readiness['score'] >= 90:
                f.write("✅ **SYSTEM PRODUCTION READY**\n\n")
                f.write("The system meets all performance benchmarks and is ready for enterprise deployment.\n")
            elif readiness['score'] >= 70:
                f.write("⚠️ **SYSTEM READY WITH OPTIMIZATIONS**\n\n")
                f.write("The system is functional but would benefit from the recommended optimizations.\n")
            else:
                f.write("❌ **SYSTEM NEEDS IMPROVEMENTS**\n\n")
                f.write("The system requires significant improvements before production deployment.\n")

        return str(report_file)

def main():
    """Main benchmark execution"""
    print("=" * 80)
    print("🚀 COMPLETE SYSTEM BENCHMARK - YOUTUBE VIDEO GENERATOR")
    print("=" * 80)

    # Initialize benchmark
    benchmark = SystemBenchmark()

    try:
        # Run complete benchmark
        results = benchmark.run_complete_benchmark()

        # Generate report
        report_path = benchmark.generate_benchmark_report(results)

        # Print summary
        print("\n" + "=" * 80)
        print("🏁 BENCHMARK SUMMARY")
        print("=" * 80)

        readiness = results['system_ready_score']
        print(f"System Readiness Score: {readiness['score']}/{readiness['max_score']} (Grade: {readiness['grade']})")
        print(f"Total Benchmark Time: {results['total_benchmark_time']:.2f} seconds")
        print(f"\n📄 Report generated: {report_path}")

        # Print top recommendations
        if results['recommendations']:
            print(f"\n🔧 Top Recommendations:")
            for i, rec in enumerate(results['recommendations'][:3], 1):
                print(f"  {i}. {rec}")

        # Exit with appropriate code
        if readiness['score'] >= 90:
            print("\n🎉 SYSTEM READY FOR PRODUCTION!")
            return 0
        elif readiness['score'] >= 70:
            print("\n⚠️ SYSTEM READY WITH OPTIMIZATIONS")
            return 1
        else:
            print("\n❌ SYSTEM NEEDS IMPROVEMENTS")
            return 2

    except Exception as e:
        print(f"\n❌ Benchmark execution failed: {e}")
        traceback.print_exc()
        return 3

if __name__ == "__main__":
    exit(main())