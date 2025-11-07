#!/usr/bin/env python3
"""
Parallel Processor for YouTube Video Generator
Coordinates parallel processing of multiple video generation tasks
"""

import asyncio
import json
import logging
import sqlite3
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Any, Callable
import threading
import queue

from worker_manager import WorkerManager, WorkerTask
from queue_manager import QueueManager, TopicStatus

class ProcessingStatus(Enum):
    IDLE = "idle"
    INITIALIZING = "initializing"
    RUNNING = "running"
    PAUSED = "paused"
    STOPPING = "stopping"
    STOPPED = "stopped"
    ERROR = "error"

class TaskStatus(Enum):
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

@dataclass
class ProcessingTask:
    id: str
    topic_id: int
    topic_data: Dict[str, Any]
    priority: int = 0
    status: TaskStatus = TaskStatus.QUEUED
    progress: int = 0
    current_stage: str = "queued"
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    result_data: Optional[Dict[str, Any]] = None
    cost_cents: int = 0
    worker_id: Optional[str] = None

@dataclass
class ProcessingConfig:
    max_parallel_tasks: int = 5
    retry_attempts: int = 3
    retry_delay_minutes: int = 30
    timeout_per_task_minutes: int = 60
    progress_update_interval: int = 5
    enable_cost_tracking: bool = True
    enable_progress_callbacks: bool = True

class ParallelProcessor:
    """
    Coordinates parallel processing of video generation tasks
    Manages worker coordination, progress tracking, and error handling
    """

    def __init__(self, config_path: str = None):
        self.config_path = config_path or str(Path(__file__).parent.parent / ".env")
        self.db_path = Path(__file__).parent.parent / "data" / "parallel_processor.db"

        # Configuration
        self.config = ProcessingConfig()
        self.status = ProcessingStatus.IDLE

        # Components
        self.worker_manager = WorkerManager(max_workers=self.config.max_parallel_tasks)
        self.queue_manager = QueueManager()

        # Processing state
        self.current_tasks: Dict[str, ProcessingTask] = {}
        self.task_queue: asyncio.Queue = asyncio.Queue()
        self.completed_tasks: List[ProcessingTask] = []

        # Callbacks
        self.task_started_callbacks: List[Callable] = []
        self.task_progress_callbacks: List[Callable] = []
        self.task_completed_callbacks: List[Callable] = []
        self.task_failed_callbacks: List[Callable] = []
        self.batch_completed_callbacks: List[Callable] = []

        # Statistics
        self.stats = {
            "total_processed": 0,
            "successful": 0,
            "failed": 0,
            "total_cost_cents": 0,
            "avg_processing_time": 0.0,
            "start_time": None
        }

        # Threads and async tasks
        self.processing_thread = None
        self.progress_updater_task = None
        self.running = False

        # Logging
        self.logger = logging.getLogger(__name__)
        self._setup_logging()

        # Database
        self._init_database()

        # Setup callbacks
        self._setup_callbacks()

    def _setup_logging(self):
        """Setup structured logging"""
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        self.logger.addHandler(handler)
        self.logger.setLevel(logging.INFO)

    def _init_database(self):
        """Initialize database for parallel processing"""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        with sqlite3.connect(self.db_path) as conn:
            # Processing tasks table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS processing_tasks (
                    id TEXT PRIMARY KEY,
                    topic_id INTEGER,
                    topic_data TEXT,
                    priority INTEGER DEFAULT 0,
                    status TEXT DEFAULT 'queued',
                    progress INTEGER DEFAULT 0,
                    current_stage TEXT,
                    started_at TIMESTAMP,
                    completed_at TIMESTAMP,
                    error_message TEXT,
                    result_data TEXT,
                    cost_cents INTEGER DEFAULT 0,
                    worker_id TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Processing statistics table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS processing_stats (
                    date DATE PRIMARY KEY,
                    total_tasks INTEGER DEFAULT 0,
                    successful_tasks INTEGER DEFAULT 0,
                    failed_tasks INTEGER DEFAULT 0,
                    total_cost_cents INTEGER DEFAULT 0,
                    avg_processing_time_seconds REAL DEFAULT 0.0,
                    peak_parallel_tasks INTEGER DEFAULT 0
                )
            """)

            conn.commit()

    def _setup_callbacks(self):
        """Setup callbacks for worker manager and queue manager"""
        # Worker manager callbacks
        self.worker_manager.set_callbacks(
            completed_callback=self._on_task_completed,
            failed_callback=self._on_task_failed,
            progress_callback=self._on_task_progress
        )

        # Queue manager callbacks
        self.queue_manager.set_callbacks(
            job_started=self._on_job_started,
            job_completed=self._on_job_completed,
            job_failed=self._on_job_failed
        )

    async def start(self):
        """Start the parallel processor"""
        try:
            self.status = ProcessingStatus.INITIALIZING
            self.running = True
            self.stats["start_time"] = datetime.now()

            # Start components
            await self.worker_manager.start()
            await self.queue_manager.start()

            # Start processing thread
            self.processing_thread = threading.Thread(
                target=self._processing_loop,
                daemon=True
            )
            self.processing_thread.start()

            # Start progress updater
            self.progress_updater_task = asyncio.create_task(self._progress_updater())

            self.status = ProcessingStatus.RUNNING
            self.logger.info("Parallel processor started successfully")

        except Exception as e:
            self.status = ProcessingStatus.ERROR
            self.logger.error(f"Failed to start parallel processor: {e}")
            raise

    async def stop(self):
        """Stop the parallel processor"""
        try:
            self.status = ProcessingStatus.STOPPING
            self.running = False

            # Cancel progress updater
            if self.progress_updater_task:
                self.progress_updater_task.cancel()
                try:
                    await self.progress_updater_task
                except asyncio.CancelledError:
                    pass

            # Stop components
            await self.queue_manager.stop()
            await self.worker_manager.stop()

            # Wait for processing thread
            if self.processing_thread:
                self.processing_thread.join(timeout=10)

            # Update final statistics
            self._update_daily_stats()

            self.status = ProcessingStatus.STOPPED
            self.logger.info("Parallel processor stopped")

        except Exception as e:
            self.status = ProcessingStatus.ERROR
            self.logger.error(f"Error stopping parallel processor: {e}")

    async def add_task(self, topic_id: int, topic_data: Dict[str, Any],
                      priority: int = 0) -> str:
        """Add a task to the processing queue"""
        task_id = str(uuid.uuid4())

        task = ProcessingTask(
            id=task_id,
            topic_id=topic_id,
            topic_data=topic_data,
            priority=priority
        )

        # Save to database
        self._save_task_to_db(task)

        # Add to queue
        await self.task_queue.put(task)
        self.current_tasks[task_id] = task

        self.logger.info(f"Added task {task_id} for topic {topic_id}")
        return task_id

    def add_callback(self, callback_type: str, callback: Callable):
        """Add callback function"""
        if callback_type == "task_started":
            self.task_started_callbacks.append(callback)
        elif callback_type == "task_progress":
            self.task_progress_callbacks.append(callback)
        elif callback_type == "task_completed":
            self.task_completed_callbacks.append(callback)
        elif callback_type == "task_failed":
            self.task_failed_callbacks.append(callback)
        elif callback_type == "batch_completed":
            self.batch_completed_callbacks.append(callback)

    def get_task_status(self, task_id: str) -> Optional[ProcessingTask]:
        """Get status of a specific task"""
        return self.current_tasks.get(task_id)

    def get_all_tasks(self, status: Optional[TaskStatus] = None) -> List[ProcessingTask]:
        """Get all tasks, optionally filtered by status"""
        tasks = list(self.current_tasks.values())
        if status:
            tasks = [t for t in tasks if t.status == status]
        return tasks

    def get_processing_stats(self) -> Dict[str, Any]:
        """Get processing statistics"""
        current_time = datetime.now()
        uptime = (current_time - self.stats["start_time"]).total_seconds() if self.stats["start_time"] else 0

        # Calculate average processing time for completed tasks
        completed_tasks = [t for t in self.completed_tasks if t.status == TaskStatus.COMPLETED]
        if completed_tasks:
            total_time = sum([
                (t.completed_at - t.started_at).total_seconds()
                for t in completed_tasks
                if t.started_at and t.completed_at
            ])
            self.stats["avg_processing_time"] = total_time / len(completed_tasks)

        return {
            "status": self.status.value,
            "uptime_seconds": uptime,
            "current_tasks_count": len(self.current_tasks),
            "completed_tasks_count": len(self.completed_tasks),
            "total_processed": self.stats["total_processed"],
            "successful": self.stats["successful"],
            "failed": self.stats["failed"],
            "success_rate": (self.stats["successful"] / self.stats["total_processed"] * 100) if self.stats["total_processed"] > 0 else 0,
            "total_cost_dollars": self.stats["total_cost_cents"] / 100,
            "avg_processing_time_seconds": self.stats["avg_processing_time"],
            "tasks_by_status": {
                status.value: len([t for t in self.current_tasks.values() if t.status == status])
                for status in TaskStatus
            },
            "worker_manager_status": self.worker_manager.get_status(),
            "queue_manager_status": self.queue_manager.get_queue_status()
        }

    async def cancel_task(self, task_id: str) -> bool:
        """Cancel a task"""
        task = self.current_tasks.get(task_id)
        if not task or task.status not in [TaskStatus.QUEUED, TaskStatus.PROCESSING]:
            return False

        task.status = TaskStatus.CANCELLED
        task.completed_at = datetime.now()

        # Update database
        self._update_task_in_db(task)

        self.logger.info(f"Cancelled task {task_id}")
        return True

    async def retry_failed_task(self, task_id: str) -> bool:
        """Retry a failed task"""
        task = self.current_tasks.get(task_id)
        if not task or task.status != TaskStatus.FAILED:
            return False

        # Reset task
        task.status = TaskStatus.QUEUED
        task.progress = 0
        task.current_stage = "queued"
        task.started_at = None
        task.completed_at = None
        task.error_message = None
        task.worker_id = None

        # Update database
        self._update_task_in_db(task)

        # Add back to queue
        await self.task_queue.put(task)

        self.logger.info(f"Retrying task {task_id}")
        return True

    def _processing_loop(self):
        """Main processing loop (runs in thread)"""
        while self.running:
            try:
                # Get next topic from queue manager
                topic = self.queue_manager.get_next_topic()
                if topic:
                    # Convert to worker task
                    worker_task = WorkerTask(
                        id=f"topic-{topic.id}",
                        topic_data={
                            "id": topic.id,
                            "title": topic.title,
                            "description": topic.description,
                            "keywords": topic.keywords,
                            "estimated_duration": topic.estimated_duration
                        },
                        priority=topic.priority
                    )

                    # Add to worker manager
                    self.worker_manager.add_task(worker_task)

                time.sleep(5)  # Check every 5 seconds

            except Exception as e:
                self.logger.error(f"Error in processing loop: {e}")
                time.sleep(10)

    async def _progress_updater(self):
        """Periodic progress updates"""
        while self.running:
            try:
                # Update all current tasks
                for task in self.current_tasks.values():
                    if task.status == TaskStatus.PROCESSING:
                        # Calculate progress based on current stage
                        progress = self._calculate_task_progress(task)
                        if progress != task.progress:
                            task.progress = progress
                            await self._notify_task_progress(task.id, progress, task.current_stage)

                await asyncio.sleep(self.config.progress_update_interval)

            except Exception as e:
                self.logger.error(f"Error in progress updater: {e}")
                await asyncio.sleep(10)

    def _calculate_task_progress(self, task: ProcessingTask) -> int:
        """Calculate task progress based on current stage"""
        stage_progress = {
            "queued": 0,
            "asset_download": 15,
            "audio_processing": 35,
            "video_graphics": 60,
            "seo_optimization": 80,
            "thumbnail_generation": 95,
            "upload": 99,
            "completed": 100
        }
        return stage_progress.get(task.current_stage, 0)

    async def _on_task_completed(self, task_id: str, result: Dict[str, Any]):
        """Handle task completion from worker manager"""
        try:
            # Find corresponding processing task
            processing_task = None
            for task in self.current_tasks.values():
                if f"topic-{task.topic_id}" == task_id:
                    processing_task = task
                    break

            if not processing_task:
                return

            # Update task
            processing_task.status = TaskStatus.COMPLETED
            processing_task.completed_at = datetime.now()
            processing_task.result_data = result
            processing_task.cost_cents = result.get("cost_cents", 0)

            # Update queue manager
            self.queue_manager.mark_topic_completed(
                processing_task.topic_id,
                processing_task.cost_cents
            )

            # Update statistics
            self.stats["total_processed"] += 1
            self.stats["successful"] += 1
            self.stats["total_cost_cents"] += processing_task.cost_cents

            # Add to completed tasks
            self.completed_tasks.append(processing_task)

            # Update database
            self._update_task_in_db(processing_task)

            # Notify callbacks
            await self._notify_task_completed(processing_task.id, result)

            self.logger.info(f"Task {processing_task.id} completed successfully")

        except Exception as e:
            self.logger.error(f"Error handling task completion: {e}")

    async def _on_task_failed(self, task_id: str, error_message: str):
        """Handle task failure from worker manager"""
        try:
            # Find corresponding processing task
            processing_task = None
            for task in self.current_tasks.values():
                if f"topic-{task.topic_id}" == task_id:
                    processing_task = task
                    break

            if not processing_task:
                return

            # Update task
            processing_task.status = TaskStatus.FAILED
            processing_task.completed_at = datetime.now()
            processing_task.error_message = error_message

            # Update queue manager
            self.queue_manager.mark_topic_failed(processing_task.topic_id, error_message)

            # Update statistics
            self.stats["total_processed"] += 1
            self.stats["failed"] += 1

            # Update database
            self._update_task_in_db(processing_task)

            # Notify callbacks
            await self._notify_task_failed(processing_task.id, error_message)

            self.logger.error(f"Task {processing_task.id} failed: {error_message}")

        except Exception as e:
            self.logger.error(f"Error handling task failure: {e}")

    async def _on_task_progress(self, task_id: str, progress: int, message: str):
        """Handle task progress update from worker manager"""
        try:
            # Find corresponding processing task
            processing_task = None
            for task in self.current_tasks.values():
                if f"topic-{task.topic_id}" == task_id:
                    processing_task = task
                    break

            if not processing_task:
                return

            # Update task
            processing_task.progress = progress
            processing_task.current_stage = message

            # Update database
            self._update_task_in_db(processing_task)

            # Notify callbacks
            await self._notify_task_progress(processing_task.id, progress, message)

        except Exception as e:
            self.logger.error(f"Error handling task progress: {e}")

    async def _on_job_started(self, topic_id: int):
        """Handle job started from queue manager"""
        self.logger.info(f"Job started for topic {topic_id}")

    async def _on_job_completed(self, topic_id: int, cost_cents: int):
        """Handle job completed from queue manager"""
        self.logger.info(f"Job completed for topic {topic_id}, cost: {cost_cents}c")

    async def _on_job_failed(self, topic_id: int, error_message: str):
        """Handle job failed from queue manager"""
        self.logger.error(f"Job failed for topic {topic_id}: {error_message}")

    async def _notify_task_progress(self, task_id: str, progress: int, stage: str):
        """Notify all progress callbacks"""
        for callback in self.task_progress_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(task_id, progress, stage)
                else:
                    callback(task_id, progress, stage)
            except Exception as e:
                self.logger.error(f"Error in progress callback: {e}")

    async def _notify_task_completed(self, task_id: str, result: Dict[str, Any]):
        """Notify all completion callbacks"""
        for callback in self.task_completed_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(task_id, result)
                else:
                    callback(task_id, result)
            except Exception as e:
                self.logger.error(f"Error in completion callback: {e}")

    async def _notify_task_failed(self, task_id: str, error_message: str):
        """Notify all failure callbacks"""
        for callback in self.task_failed_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(task_id, error_message)
                else:
                    callback(task_id, error_message)
            except Exception as e:
                self.logger.error(f"Error in failure callback: {e}")

    def _save_task_to_db(self, task: ProcessingTask):
        """Save task to database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO processing_tasks
                (id, topic_id, topic_data, priority, status, progress, current_stage,
                 started_at, completed_at, error_message, result_data, cost_cents, worker_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                task.id,
                task.topic_id,
                json.dumps(task.topic_data),
                task.priority,
                task.status.value,
                task.progress,
                task.current_stage,
                task.started_at.isoformat() if task.started_at else None,
                task.completed_at.isoformat() if task.completed_at else None,
                task.error_message,
                json.dumps(task.result_data) if task.result_data else None,
                task.cost_cents,
                task.worker_id
            ))
            conn.commit()

    def _update_task_in_db(self, task: ProcessingTask):
        """Update task in database"""
        self._save_task_to_db(task)

    def _update_daily_stats(self):
        """Update daily statistics"""
        try:
            today = datetime.now().date()

            with sqlite3.connect(self.db_path) as conn:
                # Check if today's stats exist
                cursor = conn.execute(
                    "SELECT COUNT(*) FROM processing_stats WHERE date = ?",
                    (today,)
                )
                exists = cursor.fetchone()[0] > 0

                if exists:
                    # Update existing stats
                    conn.execute("""
                        UPDATE processing_stats
                        SET total_tasks = ?, successful_tasks = ?, failed_tasks = ?,
                            total_cost_cents = ?, avg_processing_time_seconds = ?,
                            peak_parallel_tasks = ?
                        WHERE date = ?
                    """, (
                        self.stats["total_processed"],
                        self.stats["successful"],
                        self.stats["failed"],
                        self.stats["total_cost_cents"],
                        self.stats["avg_processing_time"],
                        self.config.max_parallel_tasks,
                        today
                    ))
                else:
                    # Insert new stats
                    conn.execute("""
                        INSERT INTO processing_stats
                        (date, total_tasks, successful_tasks, failed_tasks,
                         total_cost_cents, avg_processing_time_seconds, peak_parallel_tasks)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (
                        today,
                        self.stats["total_processed"],
                        self.stats["successful"],
                        self.stats["failed"],
                        self.stats["total_cost_cents"],
                        self.stats["avg_processing_time"],
                        self.config.max_parallel_tasks
                    ))

                conn.commit()

        except Exception as e:
            self.logger.error(f"Failed to update daily stats: {e}")

    def export_processing_data(self, file_path: str, days: int = 30) -> bool:
        """Export processing data to JSON file"""
        try:
            cutoff_date = datetime.now() - timedelta(days=days)

            with sqlite3.connect(self.db_path) as conn:
                # Get tasks
                cursor = conn.execute("""
                    SELECT * FROM processing_tasks
                    WHERE created_at >= ?
                    ORDER BY created_at DESC
                """, (cutoff_date.isoformat(),))

                tasks = []
                for row in cursor.fetchall():
                    tasks.append({
                        "id": row[0],
                        "topic_id": row[1],
                        "status": row[4],
                        "progress": row[5],
                        "current_stage": row[6],
                        "started_at": row[7],
                        "completed_at": row[8],
                        "error_message": row[9],
                        "cost_cents": row[11],
                        "created_at": row[12]
                    })

            export_data = {
                "export_date": datetime.now().isoformat(),
                "period_days": days,
                "tasks": tasks,
                "statistics": self.get_processing_stats()
            }

            with open(file_path, 'w') as f:
                json.dump(export_data, f, indent=2, default=str)

            self.logger.info(f"Exported processing data to {file_path}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to export processing data: {e}")
            return False

# Example usage
if __name__ == "__main__":
    async def main():
        processor = ParallelProcessor()
        await processor.start()

        # Add sample tasks
        sample_topics = [
            {
                "id": 1,
                "title": "AI and Machine Learning Trends",
                "description": "Latest trends in AI and ML",
                "keywords": "AI, ML, technology",
                "estimated_duration": 1200
            },
            {
                "id": 2,
                "title": "Web Development Best Practices",
                "description": "Modern web development techniques",
                "keywords": "web, development, programming",
                "estimated_duration": 900
            }
        ]

        for topic in sample_topics:
            await processor.add_task(topic["id"], topic)

        # Monitor progress
        for i in range(60):  # Monitor for 1 minute
            stats = processor.get_processing_stats()
            print(f"Stats: {json.dumps(stats, indent=2)}")
            await asyncio.sleep(10)

        await processor.stop()

    asyncio.run(main())