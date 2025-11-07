#!/usr/bin/env python3
"""
Status Tracker for YouTube Video Generator
Tracks and manages topic processing status with Google Sheets integration
"""

import asyncio
import json
import logging
import sqlite3
import time
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Any, Callable
import threading

from topic_queue import TopicQueueManager, QueueEventType

class ProcessingStage(Enum):
    QUEUED = "queued"
    ASSET_DOWNLOAD = "asset_download"
    AUDIO_PROCESSING = "audio_processing"
    VIDEO_GRAPHICS = "video_graphics"
    SEO_OPTIMIZATION = "seo_optimization"
    THUMBNAIL_GENERATION = "thumbnail_generation"
    FINAL_ASSEMBLY = "final_assembly"
    UPLOAD_TO_YOUTUBE = "upload_to_youtube"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class StatusUpdateType(Enum):
    PROGRESS = "progress"
    STAGE_CHANGE = "stage_change"
    ERROR = "error"
    COMPLETION = "completion"
    CANCELLATION = "cancellation"

@dataclass
class StatusUpdate:
    topic_id: str
    update_type: StatusUpdateType
    stage: ProcessingStage
    progress: int  # 0-100
    message: str
    timestamp: datetime
    metadata: Optional[Dict[str, Any]] = None
    duration_seconds: Optional[int] = None
    cost_cents: Optional[int] = None

class StatusTracker:
    """
    Tracks processing status for topics and provides real-time updates
    Integrates with Google Sheets for status visibility
    """

    def __init__(self, queue_manager: TopicQueueManager, config_path: str = None):
        self.queue_manager = queue_manager
        self.config_path = config_path or str(Path(__file__).parent.parent.parent / ".env")
        self.db_path = Path(__file__).parent.parent.parent / "data" / "status_tracker.db"

        # Status tracking state
        self.topic_status: Dict[str, Dict[str, Any]] = {}
        self.stage_progress: Dict[str, Dict[ProcessingStage, int]] = {}
        self.active_updates: List[StatusUpdate] = []

        # Configuration
        self.status_update_interval = 30  # seconds
        self.sync_to_sheets_enabled = True
        self.max_history_entries = 1000

        # Callbacks
        self.status_callbacks: List[Callable] = []

        # Background tasks
        self.update_thread = None
        self.running = False

        # Statistics
        self.stats = {
            "total_updates": 0,
            "topics_completed": 0,
            "topics_failed": 0,
            "avg_processing_time": 0.0,
            "total_cost_cents": 0
        }

        # Logging
        self.logger = logging.getLogger(__name__)
        self._setup_logging()

        # Database
        self._init_database()

        # Setup queue manager callbacks
        self._setup_queue_callbacks()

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
        """Initialize database for status tracking"""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        with sqlite3.connect(self.db_path) as conn:
            # Status updates table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS status_updates (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    topic_id TEXT NOT NULL,
                    update_type TEXT NOT NULL,
                    stage TEXT NOT NULL,
                    progress INTEGER NOT NULL,
                    message TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    metadata TEXT,
                    duration_seconds INTEGER,
                    cost_cents INTEGER
                )
            """)

            # Topic status summary table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS topic_status_summary (
                    topic_id TEXT PRIMARY KEY,
                    current_stage TEXT,
                    overall_progress INTEGER,
                    status TEXT,
                    started_at TIMESTAMP,
                    completed_at TIMESTAMP,
                    total_duration_seconds INTEGER,
                    total_cost_cents INTEGER,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Stage performance table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS stage_performance (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    topic_id TEXT NOT NULL,
                    stage TEXT NOT NULL,
                    duration_seconds INTEGER,
                    success BOOLEAN,
                    error_message TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            conn.commit()

    def _setup_queue_callbacks(self):
        """Setup callbacks from queue manager"""
        self.queue_manager.add_event_callback(
            QueueEventType.TOPIC_ADDED,
            self._on_topic_added
        )
        self.queue_manager.add_event_callback(
            QueueEventType.TOPIC_STATUS_CHANGED,
            self._on_topic_status_changed
        )

    async def start(self):
        """Start the status tracker"""
        self.running = True

        # Load existing status data
        await self._load_status_data()

        # Start background update thread
        self.update_thread = threading.Thread(
            target=self._background_update_loop,
            daemon=True
        )
        self.update_thread.start()

        self.logger.info("Status tracker started")

    def stop(self):
        """Stop the status tracker"""
        self.running = False

        if self.update_thread:
            self.update_thread.join(timeout=10)

        self.logger.info("Status tracker stopped")

    async def update_topic_status(self, topic_id: str, stage: ProcessingStage,
                                progress: int, message: str = "",
                                metadata: Optional[Dict[str, Any]] = None,
                                duration_seconds: Optional[int] = None,
                                cost_cents: Optional[int] = None) -> bool:
        """Update status for a specific topic"""
        try:
            # Create status update
            update = StatusUpdate(
                topic_id=topic_id,
                update_type=StatusUpdateType.PROGRESS,
                stage=stage,
                progress=max(0, min(100, progress)),
                message=message,
                timestamp=datetime.now(),
                metadata=metadata,
                duration_seconds=duration_seconds,
                cost_cents=cost_cents
            )

            # Update topic status
            if topic_id not in self.topic_status:
                self.topic_status[topic_id] = {
                    'started_at': datetime.now(),
                    'current_stage': stage,
                    'overall_progress': progress,
                    'total_duration': 0,
                    'total_cost': 0
                }

            self.topic_status[topic_id].update({
                'current_stage': stage,
                'overall_progress': progress,
                'last_updated': datetime.now()
            })

            # Update stage progress
            if topic_id not in self.stage_progress:
                self.stage_progress[topic_id] = {}
            self.stage_progress[topic_id][stage] = progress

            # Add to active updates
            self.active_updates.append(update)
            if len(self.active_updates) > self.max_history_entries:
                self.active_updates = self.active_updates[-self.max_history_entries:]

            # Save to database
            self._save_status_update(update)
            self._update_topic_summary(topic_id)

            # Update statistics
            if stage == ProcessingStage.COMPLETED:
                self.stats["topics_completed"] += 1
            elif stage == ProcessingStage.FAILED:
                self.stats["topics_failed"] += 1

            if cost_cents:
                self.stats["total_cost_cents"] += cost_cents

            # Sync to sheets if enabled
            if self.sync_to_sheets_enabled:
                await self._sync_status_to_sheets(topic_id, update)

            # Notify callbacks
            await self._notify_status_callbacks(update)

            self.logger.debug(f"Updated status for topic {topic_id}: {stage.value} - {progress}%")
            return True

        except Exception as e:
            self.logger.error(f"Failed to update status for topic {topic_id}: {e}")
            return False

    async def mark_stage_completed(self, topic_id: str, stage: ProcessingStage,
                                 success: bool = True, error_message: str = "",
                                 duration_seconds: int = 0) -> bool:
        """Mark a processing stage as completed"""
        try:
            # Record stage performance
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    INSERT INTO stage_performance
                    (topic_id, stage, duration_seconds, success, error_message)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    topic_id,
                    stage.value,
                    duration_seconds,
                    success,
                    error_message
                ))
                conn.commit()

            # Update status
            if success:
                await self.update_topic_status(
                    topic_id,
                    stage,
                    100,
                    f"Completed {stage.value}",
                    duration_seconds=duration_seconds
                )
            else:
                await self.update_topic_status(
                    topic_id,
                    ProcessingStage.FAILED,
                    0,
                    f"Failed at {stage.value}: {error_message}"
                )

            self.logger.info(f"Stage {stage.value} for topic {topic_id} marked as {'completed' if success else 'failed'}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to mark stage completion for topic {topic_id}: {e}")
            return False

    async def mark_topic_completed(self, topic_id: str, video_id: str = None,
                                 total_duration_seconds: int = 0,
                                 total_cost_cents: int = 0) -> bool:
        """Mark a topic as fully completed"""
        try:
            # Update topic status
            status_update = StatusUpdate(
                topic_id=topic_id,
                update_type=StatusUpdateType.COMPLETION,
                stage=ProcessingStage.COMPLETED,
                progress=100,
                message="Topic processing completed successfully",
                timestamp=datetime.now(),
                duration_seconds=total_duration_seconds,
                cost_cents=total_cost_cents
            )

            # Update queue manager
            await self.queue_manager.mark_topic_completed(
                topic_id, video_id, total_duration_seconds
            )

            # Update local status
            if topic_id in self.topic_status:
                self.topic_status[topic_id].update({
                    'current_stage': ProcessingStage.COMPLETED,
                    'overall_progress': 100,
                    'completed_at': datetime.now(),
                    'total_duration': total_duration_seconds,
                    'total_cost': total_cost_cents,
                    'video_id': video_id
                })

            # Save to database
            self._save_status_update(status_update)
            self._update_topic_summary(topic_id)

            # Notify callbacks
            await self._notify_status_callbacks(status_update)

            self.logger.info(f"Topic {topic_id} marked as completed")
            return True

        except Exception as e:
            self.logger.error(f"Failed to mark topic {topic_id} as completed: {e}")
            return False

    async def mark_topic_failed(self, topic_id: str, error_message: str,
                              stage: ProcessingStage = ProcessingStage.FAILED) -> bool:
        """Mark a topic as failed"""
        try:
            # Update topic status
            status_update = StatusUpdate(
                topic_id=topic_id,
                update_type=StatusUpdateType.ERROR,
                stage=stage,
                progress=0,
                message=f"Failed: {error_message}",
                timestamp=datetime.now()
            )

            # Update queue manager
            await self.queue_manager.mark_topic_failed(topic_id, error_message)

            # Update local status
            if topic_id in self.topic_status:
                self.topic_status[topic_id].update({
                    'current_stage': ProcessingStage.FAILED,
                    'error_message': error_message,
                    'failed_at': datetime.now()
                })

            # Save to database
            self._save_status_update(status_update)
            self._update_topic_summary(topic_id)

            # Notify callbacks
            await self._notify_status_callbacks(status_update)

            self.logger.error(f"Topic {topic_id} marked as failed: {error_message}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to mark topic {topic_id} as failed: {e}")
            return False

    def get_topic_status(self, topic_id: str) -> Optional[Dict[str, Any]]:
        """Get current status for a specific topic"""
        return self.topic_status.get(topic_id)

    def get_all_topic_status(self) -> Dict[str, Dict[str, Any]]:
        """Get status for all topics"""
        return self.topic_status.copy()

    def get_active_updates(self, limit: int = 50) -> List[StatusUpdate]:
        """Get recent status updates"""
        return self.active_updates[-limit:]

    def get_topic_updates(self, topic_id: str, limit: int = 20) -> List[StatusUpdate]:
        """Get status updates for a specific topic"""
        topic_updates = [u for u in self.active_updates if u.topic_id == topic_id]
        return topic_updates[-limit:]

    def get_stage_performance(self, stage: ProcessingStage, days: int = 7) -> Dict[str, Any]:
        """Get performance statistics for a specific stage"""
        try:
            cutoff_date = datetime.now() - timedelta(days=days)

            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute("""
                    SELECT COUNT(*) as total_attempts,
                           SUM(CASE WHEN success = 1 THEN 1 ELSE 0 END) as successful,
                           AVG(duration_seconds) as avg_duration,
                           MIN(duration_seconds) as min_duration,
                           MAX(duration_seconds) as max_duration
                    FROM stage_performance
                    WHERE stage = ? AND timestamp >= ?
                """, (stage.value, cutoff_date.isoformat()))

                row = cursor.fetchone()
                if not row or row[0] == 0:
                    return {
                        "stage": stage.value,
                        "total_attempts": 0,
                        "success_rate": 0.0,
                        "avg_duration_seconds": 0
                    }

                total_attempts = row[0]
                successful = row[1]
                avg_duration = row[2] or 0

                return {
                    "stage": stage.value,
                    "total_attempts": total_attempts,
                    "successful": successful,
                    "failed": total_attempts - successful,
                    "success_rate": (successful / total_attempts) * 100,
                    "avg_duration_seconds": round(avg_duration, 2),
                    "min_duration_seconds": row[3] or 0,
                    "max_duration_seconds": row[4] or 0
                }

        except Exception as e:
            self.logger.error(f"Failed to get stage performance for {stage.value}: {e}")
            return {
                "stage": stage.value,
                "error": str(e)
            }

    def get_overall_stats(self) -> Dict[str, Any]:
        """Get overall performance statistics"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                # Get completed topics stats
                cursor = conn.execute("""
                    SELECT AVG(total_duration_seconds) as avg_duration,
                           AVG(total_cost_cents) as avg_cost,
                           COUNT(*) as total_completed
                    FROM topic_status_summary
                    WHERE status = 'completed'
                """)

                completed_stats = cursor.fetchone()

                # Get failure rate
                cursor = conn.execute("""
                    SELECT COUNT(*) as total_failed
                    FROM topic_status_summary
                    WHERE status = 'failed'
                """)

                failed_stats = cursor.fetchone()

                total_completed = completed_stats[2] or 0
                total_failed = failed_stats[0] or 0
                total_processed = total_completed + total_failed

                return {
                    "topics_completed": total_completed,
                    "topics_failed": total_failed,
                    "topics_processed": total_processed,
                    "success_rate": (total_completed / total_processed * 100) if total_processed > 0 else 0,
                    "avg_processing_time_seconds": round(completed_stats[0] or 0, 2),
                    "avg_cost_cents": round(completed_stats[1] or 0, 2),
                    "total_updates": self.stats["total_updates"],
                    "active_topics": len([
                        t for t in self.topic_status.values()
                        if t.get('current_stage') not in [ProcessingStage.COMPLETED, ProcessingStage.FAILED]
                    ])
                }

        except Exception as e:
            self.logger.error(f"Failed to get overall stats: {e}")
            return {"error": str(e)}

    def _save_status_update(self, update: StatusUpdate):
        """Save status update to database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO status_updates
                (topic_id, update_type, stage, progress, message, timestamp,
                 metadata, duration_seconds, cost_cents)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                update.topic_id,
                update.update_type.value,
                update.stage.value,
                update.progress,
                update.message,
                update.timestamp.isoformat(),
                json.dumps(update.metadata) if update.metadata else None,
                update.duration_seconds,
                update.cost_cents
            ))
            conn.commit()

        self.stats["total_updates"] += 1

    def _update_topic_summary(self, topic_id: str):
        """Update topic status summary"""
        if topic_id not in self.topic_status:
            return

        topic_data = self.topic_status[topic_id]

        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO topic_status_summary
                (topic_id, current_stage, overall_progress, status,
                 started_at, completed_at, total_duration_seconds,
                 total_cost_cents, last_updated)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            """, (
                topic_id,
                topic_data.get('current_stage', ProcessingStage.QUEUED.value),
                topic_data.get('overall_progress', 0),
                topic_data.get('status', 'processing'),
                topic_data.get('started_at'),
                topic_data.get('completed_at'),
                topic_data.get('total_duration', 0),
                topic_data.get('total_cost', 0)
            ))
            conn.commit()

    async def _load_status_data(self):
        """Load existing status data from database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                # Load topic summaries
                cursor = conn.execute("SELECT * FROM topic_status_summary")
                for row in cursor.fetchall():
                    topic_id = row[0]
                    self.topic_status[topic_id] = {
                        'current_stage': ProcessingStage(row[1]),
                        'overall_progress': row[2],
                        'status': row[3],
                        'started_at': datetime.fromisoformat(row[4]) if row[4] else None,
                        'completed_at': datetime.fromisoformat(row[5]) if row[5] else None,
                        'total_duration': row[6] or 0,
                        'total_cost': row[7] or 0,
                        'last_updated': datetime.fromisoformat(row[8]) if row[8] else None
                    }

                # Load recent updates
                cursor = conn.execute("""
                    SELECT * FROM status_updates
                    ORDER BY timestamp DESC
                    LIMIT 100
                """)

                for row in cursor.fetchall():
                    update = StatusUpdate(
                        topic_id=row[1],
                        update_type=StatusUpdateType(row[2]),
                        stage=ProcessingStage(row[3]),
                        progress=row[4],
                        message=row[5],
                        timestamp=datetime.fromisoformat(row[6]),
                        metadata=json.loads(row[7]) if row[7] else None,
                        duration_seconds=row[8],
                        cost_cents=row[9]
                    )
                    self.active_updates.append(update)

            self.logger.info(f"Loaded status data for {len(self.topic_status)} topics")

        except Exception as e:
            self.logger.error(f"Failed to load status data: {e}")

    async def _sync_status_to_sheets(self, topic_id: str, update: StatusUpdate):
        """Sync status update to Google Sheets"""
        try:
            # Update topic in queue manager (which handles sheets sync)
            updates = {
                'status': update.stage.value,
                'updated_at': update.timestamp.isoformat()
            }

            if update.cost_cents:
                updates['cost_estimate'] = update.cost_cents

            if update.message:
                updates['notes'] = update.message

            await self.queue_manager.update_topic(topic_id, updates, sync_to_sheets=True)

        except Exception as e:
            self.logger.error(f"Failed to sync status to sheets for topic {topic_id}: {e}")

    async def _notify_status_callbacks(self, update: StatusUpdate):
        """Notify all status callbacks"""
        for callback in self.status_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(update)
                else:
                    callback(update)
            except Exception as e:
                self.logger.error(f"Error in status callback: {e}")

    async def _on_topic_added(self, topic_data: Dict[str, Any]):
        """Handle topic added event"""
        topic_id = topic_data.get('id')
        if topic_id:
            await self.update_topic_status(
                topic_id,
                ProcessingStage.QUEUED,
                0,
                "Topic added to queue"
            )

    async def _on_topic_status_changed(self, event_data: Dict[str, Any]):
        """Handle topic status changed event"""
        topic_id = event_data.get('topic_id')
        new_status = event_data.get('new_status')

        if topic_id and new_status:
            # Map queue status to processing stage
            stage_mapping = {
                'pending': ProcessingStage.QUEUED,
                'processing': ProcessingStage.ASSET_DOWNLOAD,
                'completed': ProcessingStage.COMPLETED,
                'failed': ProcessingStage.FAILED
            }

            stage = stage_mapping.get(new_status, ProcessingStage.QUEUED)
            progress = 100 if new_status == 'completed' else 0

            await self.update_topic_status(
                topic_id,
                stage,
                progress,
                f"Status changed to {new_status}"
            )

    def _background_update_loop(self):
        """Background loop for periodic updates"""
        while self.running:
            try:
                # Clean old updates
                if len(self.active_updates) > self.max_history_entries:
                    self.active_updates = self.active_updates[-self.max_history_entries:]

                # Update average processing time
                self._update_average_processing_time()

                time.sleep(self.status_update_interval)

            except Exception as e:
                self.logger.error(f"Error in background update loop: {e}")
                time.sleep(60)

    def _update_average_processing_time(self):
        """Update average processing time statistic"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute("""
                    SELECT AVG(total_duration_seconds)
                    FROM topic_status_summary
                    WHERE status = 'completed' AND completed_at >= date('now', '-7 days')
                """)
                avg_time = cursor.fetchone()[0]
                if avg_time:
                    self.stats["avg_processing_time"] = avg_time

        except Exception as e:
            self.logger.error(f"Failed to update average processing time: {e}")

    def add_status_callback(self, callback: Callable):
        """Add callback for status updates"""
        self.status_callbacks.append(callback)

    def export_status_data(self, file_path: str, days: int = 30) -> bool:
        """Export status data to JSON file"""
        try:
            cutoff_date = datetime.now() - timedelta(days=days)

            with sqlite3.connect(self.db_path) as conn:
                # Get status updates
                cursor = conn.execute("""
                    SELECT * FROM status_updates
                    WHERE timestamp >= ?
                    ORDER BY timestamp DESC
                """, (cutoff_date.isoformat(),))

                updates = []
                for row in cursor.fetchall():
                    updates.append({
                        "topic_id": row[1],
                        "update_type": row[2],
                        "stage": row[3],
                        "progress": row[4],
                        "message": row[5],
                        "timestamp": row[6],
                        "metadata": json.loads(row[7]) if row[7] else None,
                        "duration_seconds": row[8],
                        "cost_cents": row[9]
                    })

            export_data = {
                "export_date": datetime.now().isoformat(),
                "period_days": days,
                "status_updates": updates,
                "current_topic_status": self.get_all_topic_status(),
                "overall_stats": self.get_overall_stats()
            }

            with open(file_path, 'w') as f:
                json.dump(export_data, f, indent=2, default=str)

            self.logger.info(f"Exported status data to {file_path}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to export status data: {e}")
            return False

# Example usage
if __name__ == "__main__":
    async def main():
        # Create queue manager
        queue_manager = TopicQueueManager()
        await queue_manager.start()

        # Create status tracker
        status_tracker = StatusTracker(queue_manager)
        await status_tracker.start()

        # Add a sample topic
        topic_data = {
            "title": "Sample Video Topic",
            "description": "This is a sample topic for testing",
            "keywords": "sample, test, video",
            "priority": 5
        }

        topic_id = await queue_manager.add_topic(topic_data)
        print(f"Added topic: {topic_id}")

        # Simulate processing stages
        stages = [
            (ProcessingStage.ASSET_DOWNLOAD, 25),
            (ProcessingStage.AUDIO_PROCESSING, 50),
            (ProcessingStage.VIDEO_GRAPHICS, 75),
            (ProcessingStage.SEO_OPTIMIZATION, 90),
            (ProcessingStage.COMPLETED, 100)
        ]

        for stage, progress in stages:
            await status_tracker.update_topic_status(
                topic_id, stage, progress, f"Processing {stage.value}"
            )
            print(f"Updated {topic_id} to {stage.value} - {progress}%")
            await asyncio.sleep(2)

        # Mark as completed
        await status_tracker.mark_topic_completed(topic_id, total_duration_seconds=300, total_cost_cents=150)

        # Get statistics
        stats = status_tracker.get_overall_stats()
        print(f"Overall Stats: {json.dumps(stats, indent=2)}")

        # Get topic status
        topic_status = status_tracker.get_topic_status(topic_id)
        print(f"Topic Status: {json.dumps(topic_status, indent=2, default=str)}")

        await status_tracker.stop()
        await queue_manager.stop()

    asyncio.run(main())