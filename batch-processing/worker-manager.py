#!/usr/bin/env python3
"""
Worker Manager for YouTube Video Generator Batch Processing
Handles worker pool management and resource allocation
"""

import asyncio
import logging
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from typing import Dict, List, Optional, Callable, Any
from enum import Enum
import psutil
import json
import sqlite3
from pathlib import Path

# Add project root to path for imports
import sys
sys.path.append(str(Path(__file__).parent.parent.parent))

from scripts.phase2.asset_downloader import AssetDownloader
from scripts.phase2.audio_processor import AudioProcessor
from scripts.phase2.video_graphics import VideoGraphicsGenerator
from scripts.phase2.seo_optimizer import SEOOptimizer
from scripts.phase2.thumbnail_generator import ThumbnailGenerator

class WorkerStatus(Enum):
    IDLE = "idle"
    BUSY = "busy"
    ERROR = "error"
    STOPPING = "stopping"

@dataclass
class WorkerTask:
    id: str
    topic_data: Dict[str, Any]
    priority: int = 0
    created_at: float = time.time()

@dataclass
class Worker:
    id: str
    status: WorkerStatus = WorkerStatus.IDLE
    current_task: Optional[WorkerTask] = None
    cpu_usage: float = 0.0
    memory_usage: float = 0.0
    tasks_completed: int = 0
    error_count: int = 0
    last_activity: float = time.time()

class WorkerManager:
    """
    Manages a pool of workers for parallel video generation
    Handles resource allocation, load balancing, and task distribution
    """

    def __init__(self, max_workers: int = 5, config_path: str = None):
        self.max_workers = max_workers
        self.config_path = config_path or str(Path(__file__).parent.parent / ".env")

        # Worker pool
        self.workers: Dict[str, Worker] = {}
        self.executor = ThreadPoolExecutor(max_workers=max_workers)

        # Task queues
        self.task_queue: asyncio.Queue = asyncio.Queue()
        self.priority_queue: asyncio.Queue = asyncio.Queue()

        # Resource tracking
        self.max_cpu_threshold = 80.0  # CPU usage threshold
        self.max_memory_threshold = 85.0  # Memory usage threshold

        # Callbacks
        self.task_completed_callback: Optional[Callable] = None
        self.task_failed_callback: Optional[Callable] = None
        self.progress_callback: Optional[Callable] = None

        # Database connection
        self.db_path = Path(__file__).parent.parent / "data" / "batch_processing.db"
        self._init_database()

        # Logging
        self.logger = logging.getLogger(__name__)
        self._setup_logging()

        # Management thread
        self.management_thread = None
        self.running = False

    def _init_database(self):
        """Initialize database for tracking workers and tasks"""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS worker_tasks (
                    id TEXT PRIMARY KEY,
                    worker_id TEXT,
                    topic_id INTEGER,
                    status TEXT DEFAULT 'pending',
                    progress INTEGER DEFAULT 0,
                    started_at TIMESTAMP,
                    completed_at TIMESTAMP,
                    error_message TEXT,
                    cost_cents INTEGER DEFAULT 0
                )
            """)

            conn.execute("""
                CREATE TABLE IF NOT EXISTS workers (
                    id TEXT PRIMARY KEY,
                    status TEXT DEFAULT 'idle',
                    cpu_usage REAL DEFAULT 0.0,
                    memory_usage REAL DEFAULT 0.0,
                    tasks_completed INTEGER DEFAULT 0,
                    error_count INTEGER DEFAULT 0,
                    last_activity TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            conn.commit()

    def _setup_logging(self):
        """Setup structured logging"""
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        self.logger.addHandler(handler)
        self.logger.setLevel(logging.INFO)

    async def start(self):
        """Start the worker manager"""
        self.running = True

        # Initialize workers
        for i in range(self.max_workers):
            worker_id = f"worker-{i+1}"
            self.workers[worker_id] = Worker(id=worker_id)

        # Start management thread
        self.management_thread = threading.Thread(
            target=self._management_loop,
            daemon=True
        )
        self.management_thread.start()

        # Start task dispatcher
        asyncio.create_task(self._task_dispatcher())

        self.logger.info(f"Worker manager started with {self.max_workers} workers")

    async def stop(self):
        """Stop the worker manager"""
        self.running = False

        # Stop all workers
        for worker in self.workers.values():
            worker.status = WorkerStatus.STOPPING

        # Wait for tasks to complete
        await asyncio.sleep(5)

        # Shutdown executor
        self.executor.shutdown(wait=True)

        self.logger.info("Worker manager stopped")

    def add_task(self, task: WorkerTask) -> bool:
        """Add a task to the queue"""
        try:
            if task.priority > 5:
                asyncio.create_task(self.priority_queue.put(task))
            else:
                asyncio.create_task(self.task_queue.put(task))

            # Log to database
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    "INSERT INTO worker_tasks (id, topic_id, status) VALUES (?, ?, ?)",
                    (task.id, task.topic_data.get('id'), 'pending')
                )
                conn.commit()

            self.logger.info(f"Task {task.id} added to queue")
            return True
        except Exception as e:
            self.logger.error(f"Failed to add task {task.id}: {e}")
            return False

    def get_available_workers(self) -> List[Worker]:
        """Get list of available workers"""
        available = []
        for worker in self.workers.values():
            if worker.status == WorkerStatus.IDLE:
                # Check if worker has enough resources
                if (worker.cpu_usage < self.max_cpu_threshold and
                    worker.memory_usage < self.max_memory_threshold):
                    available.append(worker)
        return available

    async def _task_dispatcher(self):
        """Dispatch tasks to available workers"""
        while self.running:
            try:
                # Check for priority tasks first
                task = None
                try:
                    task = await asyncio.wait_for(self.priority_queue.get(), timeout=1.0)
                except asyncio.TimeoutError:
                    try:
                        task = await asyncio.wait_for(self.task_queue.get(), timeout=1.0)
                    except asyncio.TimeoutError:
                        continue

                if task:
                    available_workers = self.get_available_workers()
                    if available_workers:
                        worker = available_workers[0]
                        await self._assign_task_to_worker(worker, task)
                    else:
                        # No available workers, put task back in queue
                        await self.task_queue.put(task)
                        await asyncio.sleep(5)  # Wait before retrying

            except Exception as e:
                self.logger.error(f"Error in task dispatcher: {e}")
                await asyncio.sleep(1)

    async def _assign_task_to_worker(self, worker: Worker, task: WorkerTask):
        """Assign a task to a worker"""
        worker.status = WorkerStatus.BUSY
        worker.current_task = task
        worker.last_activity = time.time()

        # Update database
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "UPDATE worker_tasks SET worker_id = ?, status = ?, started_at = CURRENT_TIMESTAMP WHERE id = ?",
                (worker.id, 'processing', task.id)
            )
            conn.commit()

        self.logger.info(f"Assigned task {task.id} to worker {worker.id}")

        # Submit task to executor
        future = self.executor.submit(self._process_task, worker, task)

        # Handle completion asynchronously
        asyncio.create_task(self._handle_task_completion(future, worker, task))

    def _process_task(self, worker: Worker, task: WorkerTask) -> Dict[str, Any]:
        """Process a video generation task"""
        start_time = time.time()
        result = {
            "task_id": task.id,
            "worker_id": worker.id,
            "success": False,
            "error": None,
            "cost_cents": 0,
            "output_files": [],
            "processing_time": 0
        }

        try:
            # Update worker resource usage
            self._update_worker_resources(worker)

            topic_data = task.topic_data

            # Phase 1: Asset Download
            self.logger.info(f"Worker {worker.id}: Starting asset download for {topic_data['title']}")
            asset_downloader = AssetDownloader()
            assets = asset_downloader.download_assets(topic_data)

            # Phase 2: Audio Processing
            self.logger.info(f"Worker {worker.id}: Starting audio processing")
            audio_processor = AudioProcessor()
            audio_files = audio_processor.process_audio(topic_data)

            # Phase 3: Video Graphics Generation
            self.logger.info(f"Worker {worker.id}: Starting video graphics generation")
            video_graphics = VideoGraphicsGenerator()
            graphics = video_graphics.generate_graphics(topic_data)

            # Phase 4: SEO Optimization
            self.logger.info(f"Worker {worker.id}: Starting SEO optimization")
            seo_optimizer = SEOOptimizer()
            seo_data = seo_optimizer.optimize_content(topic_data)

            # Phase 5: Thumbnail Generation
            self.logger.info(f"Worker {worker.id}: Starting thumbnail generation")
            thumbnail_generator = ThumbnailGenerator()
            thumbnails = thumbnail_generator.generate_thumbnails(topic_data)

            # Calculate cost (estimated)
            cost_cents = self._calculate_task_cost(topic_data)

            result.update({
                "success": True,
                "cost_cents": cost_cents,
                "output_files": {
                    "assets": assets,
                    "audio": audio_files,
                    "graphics": graphics,
                    "seo": seo_data,
                    "thumbnails": thumbnails
                }
            })

            # Update progress callback
            if self.progress_callback:
                self.progress_callback(task.id, 100, "Task completed successfully")

        except Exception as e:
            self.logger.error(f"Worker {worker.id}: Error processing task {task.id}: {e}")
            result["error"] = str(e)
            worker.error_count += 1

            # Update progress callback
            if self.progress_callback:
                self.progress_callback(task.id, 0, f"Error: {str(e)}")

        finally:
            result["processing_time"] = time.time() - start_time
            worker.current_task = None
            worker.status = WorkerStatus.IDLE
            worker.tasks_completed += 1
            worker.last_activity = time.time()

        return result

    async def _handle_task_completion(self, future, worker: Worker, task: WorkerTask):
        """Handle task completion"""
        try:
            result = future.result(timeout=3600)  # 1 hour timeout

            # Update database
            with sqlite3.connect(self.db_path) as conn:
                if result["success"]:
                    conn.execute("""
                        UPDATE worker_tasks
                        SET status = 'completed',
                            completed_at = CURRENT_TIMESTAMP,
                            cost_cents = ?
                        WHERE id = ?
                    """, (result["cost_cents"], task.id))

                    # Call success callback
                    if self.task_completed_callback:
                        await self.task_completed_callback(task.id, result)
                else:
                    conn.execute("""
                        UPDATE worker_tasks
                        SET status = 'failed',
                            completed_at = CURRENT_TIMESTAMP,
                            error_message = ?
                        WHERE id = ?
                    """, (result["error"], task.id))

                    # Call failure callback
                    if self.task_failed_callback:
                        await self.task_failed_callback(task.id, result["error"])

                conn.commit()

            self.logger.info(f"Task {task.id} completed by worker {worker.id}")

        except Exception as e:
            self.logger.error(f"Error handling task completion for {task.id}: {e}")

    def _update_worker_resources(self, worker: Worker):
        """Update worker resource usage"""
        try:
            process = psutil.Process()
            worker.cpu_usage = process.cpu_percent()
            worker.memory_usage = process.memory_percent()
        except Exception:
            pass

    def _management_loop(self):
        """Management loop for resource monitoring and cleanup"""
        while self.running:
            try:
                # Update worker resources
                for worker in self.workers.values():
                    self._update_worker_resources(worker)

                    # Update database
                    with sqlite3.connect(self.db_path) as conn:
                        conn.execute("""
                            UPDATE workers
                            SET status = ?, cpu_usage = ?, memory_usage = ?,
                                tasks_completed = ?, error_count = ?,
                                last_activity = CURRENT_TIMESTAMP
                            WHERE id = ?
                        """, (
                            worker.status.value,
                            worker.cpu_usage,
                            worker.memory_usage,
                            worker.tasks_completed,
                            worker.error_count,
                            worker.id
                        ))
                        conn.commit()

                # Clean up old tasks
                self._cleanup_old_tasks()

                time.sleep(30)  # Update every 30 seconds

            except Exception as e:
                self.logger.error(f"Error in management loop: {e}")
                time.sleep(60)

    def _cleanup_old_tasks(self):
        """Clean up old completed tasks"""
        cutoff_time = time.time() - (7 * 24 * 3600)  # 7 days ago

        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "DELETE FROM worker_tasks WHERE completed_at < datetime(?, 'unixepoch')",
                (cutoff_time,)
            )
            conn.commit()

    def _calculate_task_cost(self, topic_data: Dict[str, Any]) -> int:
        """Calculate estimated cost for a task in cents"""
        base_cost = 50  # Base cost per video

        # Add cost based on complexity
        if topic_data.get('duration_seconds', 0) > 1800:  # > 30 minutes
            base_cost += 30

        if len(topic_data.get('keywords', '').split(',')) > 10:
            base_cost += 20

        # Add API usage costs
        api_costs = {
            'claude': 25,  # Claude API cost
            'elevenlabs': 15,  # Voice synthesis
            'youtube': 10,  # YouTube API
            'google_sheets': 5  # Google Sheets API
        }

        for api, cost in api_costs.items():
            if topic_data.get(f'use_{api}', True):
                base_cost += cost

        return base_cost

    def get_status(self) -> Dict[str, Any]:
        """Get current status of worker manager"""
        total_tasks = sum(1 for w in self.workers.values() if w.status == WorkerStatus.BUSY)
        idle_workers = sum(1 for w in self.workers.values() if w.status == WorkerStatus.IDLE)

        return {
            "running": self.running,
            "total_workers": len(self.workers),
            "busy_workers": total_tasks,
            "idle_workers": idle_workers,
            "tasks_in_queue": self.task_queue.qsize(),
            "priority_tasks": self.priority_queue.qsize(),
            "workers": [
                {
                    "id": w.id,
                    "status": w.status.value,
                    "cpu_usage": w.cpu_usage,
                    "memory_usage": w.memory_usage,
                    "tasks_completed": w.tasks_completed,
                    "error_count": w.error_count,
                    "current_task": w.current_task.id if w.current_task else None
                }
                for w in self.workers.values()
            ]
        }

    def set_callbacks(self,
                     completed_callback: Callable = None,
                     failed_callback: Callable = None,
                     progress_callback: Callable = None):
        """Set callback functions for task events"""
        self.task_completed_callback = completed_callback
        self.task_failed_callback = failed_callback
        self.progress_callback = progress_callback

# Example usage
if __name__ == "__main__":
    async def main():
        manager = WorkerManager(max_workers=3)
        await manager.start()

        # Add sample task
        sample_task = WorkerTask(
            id="test-task-1",
            topic_data={
                "id": 1,
                "title": "Sample Video Topic",
                "description": "This is a sample topic",
                "keywords": "technology, AI, future",
                "duration_seconds": 1200
            }
        )

        manager.add_task(sample_task)

        # Run for 30 seconds
        await asyncio.sleep(30)
        await manager.stop()

    asyncio.run(main())