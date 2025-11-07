#!/usr/bin/env python3
"""
Queue Manager for YouTube Video Generator
Manages topic queues, priority systems, and job scheduling
"""

import asyncio
import json
import logging
import sqlite3
import time
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Any, Callable
import schedule
import threading

class QueueStatus(Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    STOPPED = "stopped"

class TopicStatus(Enum):
    PENDING = "pending"
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class JobPriority(Enum):
    LOW = 1
    NORMAL = 3
    HIGH = 5
    URGENT = 8
    CRITICAL = 10

@dataclass
class Topic:
    id: Optional[int] = None
    title: str = ""
    description: Optional[str] = None
    keywords: Optional[str] = None
    priority: int = JobPriority.NORMAL.value
    status: TopicStatus = TopicStatus.PENDING
    google_sheet_id: Optional[str] = None
    row_number: Optional[int] = None
    estimated_duration: int = 1200  # seconds
    cost_estimate: int = 50  # cents
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    metadata: Optional[Dict[str, Any]] = None

@dataclass
class QueueConfig:
    max_concurrent_jobs: int = 5
    retry_attempts: int = 3
    retry_delay_minutes: int = 30
    max_queue_size: int = 100
    auto_start: bool = True
    priority_processing: bool = True
    cost_limit_daily: int = 10000  # cents ($100)
    processing_hours_start: int = 9
    processing_hours_end: int = 21

class QueueManager:
    """
    Manages the topic queue and job scheduling for batch video generation
    """

    def __init__(self, config_path: str = None):
        self.config_path = config_path or str(Path(__file__).parent.parent / ".env")
        self.db_path = Path(__file__).parent.parent / "data" / "queue_manager.db"

        # Configuration
        self.config = QueueConfig()
        self.status = QueueStatus.PAUSED

        # Runtime state
        self.current_jobs: Dict[int, Dict[str, Any]] = {}
        self.daily_cost_used = 0
        self.last_cost_reset = datetime.now().date()

        # Callbacks
        self.job_started_callback: Optional[Callable] = None
        self.job_completed_callback: Optional[Callable] = None
        self.job_failed_callback: Optional[Callable] = None
        self.queue_updated_callback: Optional[Callable] = None

        # Scheduling
        self.scheduler_thread = None
        self.scheduler_running = False

        # Logging
        self.logger = logging.getLogger(__name__)
        self._setup_logging()

        # Database
        self._init_database()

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
        """Initialize database for queue management"""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        with sqlite3.connect(self.db_path) as conn:
            # Topics table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS topics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    description TEXT,
                    keywords TEXT,
                    priority INTEGER DEFAULT 3,
                    status TEXT DEFAULT 'pending',
                    google_sheet_id TEXT,
                    row_number INTEGER,
                    estimated_duration INTEGER DEFAULT 1200,
                    cost_estimate INTEGER DEFAULT 50,
                    metadata TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Queue statistics table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS queue_stats (
                    date DATE PRIMARY KEY,
                    topics_added INTEGER DEFAULT 0,
                    topics_completed INTEGER DEFAULT 0,
                    topics_failed INTEGER DEFAULT 0,
                    total_cost_cents INTEGER DEFAULT 0,
                    avg_processing_time INTEGER DEFAULT 0
                )
            """)

            # Job history table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS job_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    topic_id INTEGER,
                    started_at TIMESTAMP,
                    completed_at TIMESTAMP,
                    status TEXT,
                    cost_cents INTEGER,
                    error_message TEXT,
                    FOREIGN KEY (topic_id) REFERENCES topics(id)
                )
            """)

            conn.commit()

    async def start(self):
        """Start the queue manager"""
        self.status = QueueStatus.ACTIVE
        self.scheduler_running = True

        # Start scheduler thread
        self.scheduler_thread = threading.Thread(target=self._scheduler_loop, daemon=True)
        self.scheduler_thread.start()

        # Reset daily cost if needed
        self._reset_daily_cost()

        self.logger.info("Queue manager started")

    async def stop(self):
        """Stop the queue manager"""
        self.status = QueueStatus.STOPPED
        self.scheduler_running = False

        if self.scheduler_thread:
            self.scheduler_thread.join(timeout=5)

        self.logger.info("Queue manager stopped")

    def add_topic(self, topic: Topic) -> int:
        """Add a new topic to the queue"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute("""
                    INSERT INTO topics (title, description, keywords, priority, status,
                                      google_sheet_id, row_number, estimated_duration,
                                      cost_estimate, metadata)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    topic.title,
                    topic.description,
                    topic.keywords,
                    topic.priority,
                    topic.status.value,
                    topic.google_sheet_id,
                    topic.row_number,
                    topic.estimated_duration,
                    topic.cost_estimate,
                    json.dumps(topic.metadata) if topic.metadata else None
                ))

                topic_id = cursor.lastrowid
                conn.commit()

            # Update queue statistics
            self._update_stats(topics_added=1)

            # Notify callback
            if self.queue_updated_callback:
                self.queue_updated_callback("topic_added", {"topic_id": topic_id})

            self.logger.info(f"Topic '{topic.title}' added to queue with ID {topic_id}")
            return topic_id

        except Exception as e:
            self.logger.error(f"Failed to add topic: {e}")
            raise

    def get_next_topic(self) -> Optional[Topic]:
        """Get the next topic to process"""
        try:
            # Check if we can process more jobs
            if len(self.current_jobs) >= self.config.max_concurrent_jobs:
                return None

            # Check daily cost limit
            if self.daily_cost_used >= self.config.cost_limit_daily:
                self.logger.warning("Daily cost limit reached")
                return None

            # Check processing hours
            current_hour = datetime.now().hour
            if not (self.config.processing_hours_start <= current_hour <= self.config.processing_hours_end):
                return None

            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute("""
                    SELECT * FROM topics
                    WHERE status = 'pending'
                    ORDER BY priority DESC, created_at ASC
                    LIMIT 1
                """)

                row = cursor.fetchone()
                if row:
                    # Update topic status to queued
                    conn.execute(
                        "UPDATE topics SET status = 'queued', updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                        (row[0],)
                    )
                    conn.commit()

                    # Create Topic object
                    topic = self._row_to_topic(row)
                    topic.status = TopicStatus.QUEUED

                    return topic

            return None

        except Exception as e:
            self.logger.error(f"Failed to get next topic: {e}")
            return None

    def mark_topic_processing(self, topic_id: int) -> bool:
        """Mark a topic as being processed"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute(
                    "UPDATE topics SET status = 'processing', updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                    (topic_id,)
                )

                if cursor.rowcount > 0:
                    # Add to current jobs
                    self.current_jobs[topic_id] = {
                        "started_at": datetime.now(),
                        "status": "processing"
                    }

                    # Notify callback
                    if self.job_started_callback:
                        self.job_started_callback(topic_id)

                    self.logger.info(f"Topic {topic_id} marked as processing")
                    return True

            return False

        except Exception as e:
            self.logger.error(f"Failed to mark topic {topic_id} as processing: {e}")
            return False

    def mark_topic_completed(self, topic_id: int, cost_cents: int = 0) -> bool:
        """Mark a topic as completed"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute("""
                    UPDATE topics SET status = 'completed', updated_at = CURRENT_TIMESTAMP WHERE id = ?
                """, (topic_id,))

                if cursor.rowcount > 0:
                    # Update job history
                    if topic_id in self.current_jobs:
                        job = self.current_jobs[topic_id]
                        conn.execute("""
                            INSERT INTO job_history (topic_id, started_at, completed_at,
                                                   status, cost_cents)
                            VALUES (?, ?, ?, 'completed', ?)
                        """, (
                            topic_id,
                            job["started_at"],
                            datetime.now(),
                            cost_cents
                        ))

                        # Remove from current jobs
                        del self.current_jobs[topic_id]

                    # Update daily cost
                    self.daily_cost_used += cost_cents

                    # Update statistics
                    self._update_stats(topics_completed=1, total_cost_cents=cost_cents)

                    # Notify callback
                    if self.job_completed_callback:
                        self.job_completed_callback(topic_id, cost_cents)

                    self.logger.info(f"Topic {topic_id} completed successfully")
                    return True

            return False

        except Exception as e:
            self.logger.error(f"Failed to mark topic {topic_id} as completed: {e}")
            return False

    def mark_topic_failed(self, topic_id: int, error_message: str = "") -> bool:
        """Mark a topic as failed"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute("""
                    UPDATE topics SET status = 'failed', updated_at = CURRENT_TIMESTAMP WHERE id = ?
                """, (topic_id,))

                if cursor.rowcount > 0:
                    # Update job history
                    if topic_id in self.current_jobs:
                        job = self.current_jobs[topic_id]
                        conn.execute("""
                            INSERT INTO job_history (topic_id, started_at, completed_at,
                                                   status, error_message)
                            VALUES (?, ?, ?, 'failed', ?)
                        """, (
                            topic_id,
                            job["started_at"],
                            datetime.now(),
                            error_message
                        ))

                        # Remove from current jobs
                        del self.current_jobs[topic_id]

                    # Update statistics
                    self._update_stats(topics_failed=1)

                    # Notify callback
                    if self.job_failed_callback:
                        self.job_failed_callback(topic_id, error_message)

                    self.logger.error(f"Topic {topic_id} failed: {error_message}")
                    return True

            return False

        except Exception as e:
            self.logger.error(f"Failed to mark topic {topic_id} as failed: {e}")
            return False

    def get_queue_status(self) -> Dict[str, Any]:
        """Get current queue status"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                # Count topics by status
                status_counts = {}
                for status in TopicStatus:
                    cursor = conn.execute(
                        "SELECT COUNT(*) FROM topics WHERE status = ?",
                        (status.value,)
                    )
                    status_counts[status.value] = cursor.fetchone()[0]

                # Get processing time statistics
                cursor = conn.execute("""
                    SELECT AVG(UNIXepoch(completed_at) - UNIXepoch(started_at))
                    FROM job_history
                    WHERE status = 'completed' AND started_at >= date('now', '-7 days')
                """)
                avg_processing_time = cursor.fetchone()[0] or 0

                return {
                    "status": self.status.value,
                    "current_jobs": len(self.current_jobs),
                    "max_concurrent_jobs": self.config.max_concurrent_jobs,
                    "daily_cost_used": self.daily_cost_used,
                    "daily_cost_limit": self.config.cost_limit_daily,
                    "cost_percentage": (self.daily_cost_used / self.config.cost_limit_daily) * 100,
                    "topic_counts": status_counts,
                    "avg_processing_time_seconds": avg_processing_time,
                    "active_job_ids": list(self.current_jobs.keys())
                }

        except Exception as e:
            self.logger.error(f"Failed to get queue status: {e}")
            return {"error": str(e)}

    def get_topics(self, status: Optional[TopicStatus] = None, limit: int = 50) -> List[Topic]:
        """Get topics from the queue"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                if status:
                    cursor = conn.execute("""
                        SELECT * FROM topics
                        WHERE status = ?
                        ORDER BY priority DESC, created_at ASC
                        LIMIT ?
                    """, (status.value, limit))
                else:
                    cursor = conn.execute("""
                        SELECT * FROM topics
                        ORDER BY priority DESC, created_at ASC
                        LIMIT ?
                    """, (limit,))

                rows = cursor.fetchall()
                return [self._row_to_topic(row) for row in rows]

        except Exception as e:
            self.logger.error(f"Failed to get topics: {e}")
            return []

    def retry_failed_topics(self) -> int:
        """Retry all failed topics"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute("""
                    UPDATE topics
                    SET status = 'pending', updated_at = CURRENT_TIMESTAMP
                    WHERE status = 'failed'
                """)

                retry_count = cursor.rowcount
                conn.commit()

                self.logger.info(f"Retrying {retry_count} failed topics")
                return retry_count

        except Exception as e:
            self.logger.error(f"Failed to retry failed topics: {e}")
            return 0

    def _row_to_topic(self, row) -> Topic:
        """Convert database row to Topic object"""
        return Topic(
            id=row[0],
            title=row[1],
            description=row[2],
            keywords=row[3],
            priority=row[4],
            status=TopicStatus(row[5]),
            google_sheet_id=row[6],
            row_number=row[7],
            estimated_duration=row[8],
            cost_estimate=row[9],
            metadata=json.loads(row[10]) if row[10] else None,
            created_at=datetime.fromisoformat(row[11]) if row[11] else None,
            updated_at=datetime.fromisoformat(row[12]) if row[12] else None
        )

    def _update_stats(self, topics_added: int = 0, topics_completed: int = 0,
                     topics_failed: int = 0, total_cost_cents: int = 0):
        """Update daily statistics"""
        try:
            today = datetime.now().date()

            with sqlite3.connect(self.db_path) as conn:
                # Check if today's stats exist
                cursor = conn.execute(
                    "SELECT COUNT(*) FROM queue_stats WHERE date = ?",
                    (today,)
                )
                exists = cursor.fetchone()[0] > 0

                if exists:
                    # Update existing stats
                    conn.execute("""
                        UPDATE queue_stats
                        SET topics_added = topics_added + ?,
                            topics_completed = topics_completed + ?,
                            topics_failed = topics_failed + ?,
                            total_cost_cents = total_cost_cents + ?
                        WHERE date = ?
                    """, (topics_added, topics_completed, topics_failed, total_cost_cents, today))
                else:
                    # Insert new stats
                    conn.execute("""
                        INSERT INTO queue_stats
                        (date, topics_added, topics_completed, topics_failed, total_cost_cents)
                        VALUES (?, ?, ?, ?, ?)
                    """, (today, topics_added, topics_completed, topics_failed, total_cost_cents))

                conn.commit()

        except Exception as e:
            self.logger.error(f"Failed to update statistics: {e}")

    def _reset_daily_cost(self):
        """Reset daily cost tracking if it's a new day"""
        today = datetime.now().date()
        if today > self.last_cost_reset:
            self.daily_cost_used = 0
            self.last_cost_reset = today
            self.logger.info("Daily cost tracking reset")

    def _scheduler_loop(self):
        """Background scheduler loop"""
        schedule.every().day.at("00:00").do(self._reset_daily_cost)
        schedule.every(5).minutes.do(self._cleanup_old_jobs)

        while self.scheduler_running:
            try:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
            except Exception as e:
                self.logger.error(f"Error in scheduler loop: {e}")
                time.sleep(60)

    def _cleanup_old_jobs(self):
        """Clean up old job history records"""
        try:
            cutoff_date = datetime.now() - timedelta(days=30)

            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute(
                    "DELETE FROM job_history WHERE completed_at < ?",
                    (cutoff_date.isoformat(),)
                )
                deleted_count = cursor.rowcount
                conn.commit()

                if deleted_count > 0:
                    self.logger.info(f"Cleaned up {deleted_count} old job records")

        except Exception as e:
            self.logger.error(f"Failed to cleanup old jobs: {e}")

    def set_callbacks(self,
                     job_started: Callable = None,
                     job_completed: Callable = None,
                     job_failed: Callable = None,
                     queue_updated: Callable = None):
        """Set callback functions"""
        self.job_started_callback = job_started
        self.job_completed_callback = job_completed
        self.job_failed_callback = job_failed
        self.queue_updated_callback = queue_updated

    def update_config(self, **kwargs):
        """Update queue configuration"""
        for key, value in kwargs.items():
            if hasattr(self.config, key):
                setattr(self.config, key, value)
                self.logger.info(f"Updated config: {key} = {value}")

    def export_topics(self, file_path: str, status: Optional[TopicStatus] = None) -> bool:
        """Export topics to JSON file"""
        try:
            topics = self.get_topics(status=status)

            export_data = {
                "export_date": datetime.now().isoformat(),
                "total_topics": len(topics),
                "topics": [asdict(topic) for topic in topics]
            }

            with open(file_path, 'w') as f:
                json.dump(export_data, f, indent=2, default=str)

            self.logger.info(f"Exported {len(topics)} topics to {file_path}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to export topics: {e}")
            return False

    def import_topics(self, file_path: str, clear_existing: bool = False) -> int:
        """Import topics from JSON file"""
        try:
            with open(file_path, 'r') as f:
                data = json.load(f)

            imported_count = 0

            with sqlite3.connect(self.db_path) as conn:
                if clear_existing:
                    conn.execute("DELETE FROM topics")
                    self.logger.warning("Cleared existing topics")

                for topic_data in data.get("topics", []):
                    # Convert data back to Topic object
                    topic = Topic(**topic_data)

                    cursor = conn.execute("""
                        INSERT INTO topics (title, description, keywords, priority, status,
                                          google_sheet_id, row_number, estimated_duration,
                                          cost_estimate, metadata)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        topic.title,
                        topic.description,
                        topic.keywords,
                        topic.priority,
                        topic.status.value,
                        topic.google_sheet_id,
                        topic.row_number,
                        topic.estimated_duration,
                        topic.cost_estimate,
                        json.dumps(topic.metadata) if topic.metadata else None
                    ))

                    imported_count += 1

                conn.commit()

            self.logger.info(f"Imported {imported_count} topics from {file_path}")
            return imported_count

        except Exception as e:
            self.logger.error(f"Failed to import topics: {e}")
            return 0

# Example usage
if __name__ == "__main__":
    async def main():
        manager = QueueManager()
        await manager.start()

        # Add sample topics
        sample_topics = [
            Topic(
                title="AI and the Future of Work",
                description="Exploring how artificial intelligence is changing the workplace",
                keywords="AI, future, work, automation",
                priority=JobPriority.HIGH.value
            ),
            Topic(
                title="Building Scalable Web Applications",
                description="Best practices for building web apps that can handle millions of users",
                keywords="web development, scalability, architecture",
                priority=JobPriority.NORMAL.value
            )
        ]

        for topic in sample_topics:
            manager.add_topic(topic)

        # Get queue status
        status = manager.get_queue_status()
        print(f"Queue Status: {json.dumps(status, indent=2)}")

        # Get next topic
        next_topic = manager.get_next_topic()
        if next_topic:
            print(f"Next topic: {next_topic.title}")

        await manager.stop()

    asyncio.run(main())