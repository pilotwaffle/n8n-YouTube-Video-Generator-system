#!/usr/bin/env python3
"""
Topic Queue Manager for YouTube Video Generator
Integrates with Google Sheets for topic queue management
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
import uuid

from sheets_client import GoogleSheetsClient, SyncStatus

class QueueEventType(Enum):
    TOPIC_ADDED = "topic_added"
    TOPIC_UPDATED = "topic_updated"
    TOPIC_DELETED = "topic_deleted"
    TOPIC_STATUS_CHANGED = "topic_status_changed"
    QUEUE_SYNCED = "queue_synced"
    QUEUE_ERROR = "queue_error"

class TopicQueueStatus(Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    STOPPED = "stopped"
    ERROR = "error"

class TopicPriority(Enum):
    LOW = 1
    NORMAL = 3
    HIGH = 5
    URGENT = 8
    CRITICAL = 10

class TopicQueueManager:
    """
    Manages topic queue with Google Sheets integration
    Handles topic lifecycle, priority management, and synchronization
    """

    def __init__(self, config_path: str = None):
        self.config_path = config_path or str(Path(__file__).parent.parent.parent / ".env")
        self.db_path = Path(__file__).parent.parent.parent / "data" / "topic_queue.db"

        # Google Sheets client
        self.sheets_client = GoogleSheetsClient(config_path)

        # Queue state
        self.queue_status = TopicQueueStatus.ACTIVE
        self.topics: Dict[str, Dict[str, Any]] = {}
        self.worksheet_name = "Topics"
        self.sync_interval = 300  # 5 minutes
        self.auto_sync_enabled = True

        # Event callbacks
        self.event_callbacks: Dict[QueueEventType, List[Callable]] = {
            event_type: [] for event_type in QueueEventType
        }

        # Configuration
        self.max_queue_size = 1000
        self.default_priority = TopicPriority.NORMAL.value
        self.max_retries = 3

        # Sync state
        self.last_sync_time = None
        self.sync_in_progress = False
        self.pending_sync_operations = []

        # Background tasks
        self.sync_task = None
        self.running = False

        # Logging
        self.logger = logging.getLogger(__name__)
        self._setup_logging()

        # Database
        self._init_database()

        # Setup sheets client callbacks
        self.sheets_client.add_sync_callback(self._on_sheet_sync)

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
        """Initialize database for topic queue"""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        with sqlite3.connect(self.db_path) as conn:
            # Topics table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS topics (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    description TEXT,
                    keywords TEXT,
                    priority INTEGER DEFAULT 3,
                    status TEXT DEFAULT 'pending',
                    estimated_duration INTEGER DEFAULT 1200,
                    cost_estimate INTEGER DEFAULT 50,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    video_id TEXT,
                    processing_time INTEGER DEFAULT 0,
                    error_message TEXT,
                    notes TEXT,
                    google_sheet_row INTEGER,
                    retry_count INTEGER DEFAULT 0,
                    metadata TEXT
                )
            """)

            # Queue statistics table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS queue_stats (
                    date DATE PRIMARY KEY,
                    topics_added INTEGER DEFAULT 0,
                    topics_processed INTEGER DEFAULT 0,
                    topics_completed INTEGER DEFAULT 0,
                    topics_failed INTEGER DEFAULT 0,
                    avg_processing_time INTEGER DEFAULT 0,
                    total_cost_cents INTEGER DEFAULT 0
                )
            """)

            # Sync log table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS sync_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    operation TEXT NOT NULL,
                    topic_id TEXT,
                    data TEXT,
                    status TEXT,
                    error_message TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            conn.commit()

    async def start(self, spreadsheet_id: str = None, worksheet_name: str = None):
        """Start the topic queue manager"""
        try:
            self.running = True

            # Authenticate with Google Sheets
            if not await self.sheets_client.authenticate():
                self.queue_status = TopicQueueStatus.ERROR
                self.logger.error("Failed to authenticate with Google Sheets")
                return False

            # Set spreadsheet and worksheet
            if spreadsheet_id:
                self.sheets_client.spreadsheet_id = spreadsheet_id

            if worksheet_name:
                self.worksheet_name = worksheet_name

            # Load existing topics from database
            await self._load_topics_from_db()

            # Sync with Google Sheets if configured
            if self.sheets_client.spreadsheet_id:
                await self._sync_from_sheets()

            # Start auto-sync if enabled
            if self.auto_sync_enabled:
                self.sync_task = asyncio.create_task(self._auto_sync_loop())

            self.queue_status = TopicQueueStatus.ACTIVE
            self.logger.info("Topic queue manager started")
            return True

        except Exception as e:
            self.queue_status = TopicQueueStatus.ERROR
            self.logger.error(f"Failed to start topic queue manager: {e}")
            return False

    async def stop(self):
        """Stop the topic queue manager"""
        try:
            self.running = False
            self.queue_status = TopicQueueStatus.STOPPED

            # Cancel sync task
            if self.sync_task:
                self.sync_task.cancel()
                try:
                    await self.sync_task
                except asyncio.CancelledError:
                    pass

            # Final sync to sheets
            if self.sheets_client.spreadsheet_id:
                await self._sync_to_sheets()

            self.logger.info("Topic queue manager stopped")

        except Exception as e:
            self.logger.error(f"Error stopping topic queue manager: {e}")

    async def add_topic(self, topic_data: Dict[str, Any],
                       sync_to_sheets: bool = True) -> str:
        """Add a new topic to the queue"""
        try:
            # Validate topic data
            if not topic_data.get('title'):
                raise ValueError("Topic title is required")

            # Generate ID if not provided
            topic_id = topic_data.get('id') or str(uuid.uuid4())

            # Create topic object
            topic = {
                'id': topic_id,
                'title': topic_data['title'],
                'description': topic_data.get('description', ''),
                'keywords': topic_data.get('keywords', ''),
                'priority': topic_data.get('priority', self.default_priority),
                'status': topic_data.get('status', 'pending'),
                'estimated_duration': topic_data.get('estimated_duration', 1200),
                'cost_estimate': topic_data.get('cost_estimate', 50),
                'created_at': datetime.now().isoformat(),
                'updated_at': datetime.now().isoformat(),
                'video_id': topic_data.get('video_id', ''),
                'processing_time': topic_data.get('processing_time', 0),
                'error_message': topic_data.get('error_message', ''),
                'notes': topic_data.get('notes', ''),
                'metadata': json.dumps(topic_data.get('metadata', {})),
                'retry_count': 0
            }

            # Add to memory
            self.topics[topic_id] = topic

            # Save to database
            self._save_topic_to_db(topic)

            # Sync to sheets if enabled
            if sync_to_sheets and self.sheets_client.spreadsheet_id:
                await self.sheets_client.add_topic_row(topic, self.worksheet_name)

            # Update statistics
            self._update_stats(topics_added=1)

            # Notify callbacks
            await self._notify_event(QueueEventType.TOPIC_ADDED, topic)

            self.logger.info(f"Added topic '{topic['title']}' to queue")
            return topic_id

        except Exception as e:
            self.logger.error(f"Failed to add topic: {e}")
            raise

    async def update_topic(self, topic_id: str, updates: Dict[str, Any],
                          sync_to_sheets: bool = True) -> bool:
        """Update an existing topic"""
        try:
            if topic_id not in self.topics:
                raise ValueError(f"Topic '{topic_id}' not found")

            topic = self.topics[topic_id]

            # Update topic data
            old_status = topic.get('status')
            for key, value in updates.items():
                if key in topic:
                    topic[key] = value

            topic['updated_at'] = datetime.now().isoformat()

            # Save to database
            self._save_topic_to_db(topic)

            # Sync to sheets if enabled
            if sync_to_sheets and self.sheets_client.spreadsheet_id:
                await self.sheets_client.update_topic_row(topic_id, updates, self.worksheet_name)

            # Check if status changed
            if old_status != updates.get('status') and updates.get('status'):
                await self._notify_event(QueueEventType.TOPIC_STATUS_CHANGED, {
                    'topic_id': topic_id,
                    'old_status': old_status,
                    'new_status': updates['status']
                })

            # Notify callbacks
            await self._notify_event(QueueEventType.TOPIC_UPDATED, topic)

            self.logger.info(f"Updated topic '{topic_id}'")
            return True

        except Exception as e:
            self.logger.error(f"Failed to update topic '{topic_id}': {e}")
            return False

    async def delete_topic(self, topic_id: str, sync_to_sheets: bool = True) -> bool:
        """Delete a topic from the queue"""
        try:
            if topic_id not in self.topics:
                raise ValueError(f"Topic '{topic_id}' not found")

            topic = self.topics[topic_id]

            # Remove from memory
            del self.topics[topic_id]

            # Remove from database
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("DELETE FROM topics WHERE id = ?", (topic_id,))
                conn.commit()

            # Sync to sheets if enabled
            if sync_to_sheets and self.sheets_client.spreadsheet_id:
                await self.sheets_client.delete_topic_row(topic_id, self.worksheet_name)

            # Notify callbacks
            await self._notify_event(QueueEventType.TOPIC_DELETED, topic)

            self.logger.info(f"Deleted topic '{topic_id}'")
            return True

        except Exception as e:
            self.logger.error(f"Failed to delete topic '{topic_id}': {e}")
            return False

    def get_topic(self, topic_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific topic by ID"""
        return self.topics.get(topic_id)

    def get_topics(self, status: Optional[str] = None, priority: Optional[int] = None,
                   limit: int = 100) -> List[Dict[str, Any]]:
        """Get topics with optional filtering"""
        topics = list(self.topics.values())

        # Apply filters
        if status:
            topics = [t for t in topics if t.get('status') == status]

        if priority is not None:
            topics = [t for t in topics if t.get('priority') == priority]

        # Sort by priority (descending) and created_at (ascending)
        topics.sort(key=lambda t: (-t.get('priority', 0), t.get('created_at', '')))

        return topics[:limit]

    def get_next_topic(self) -> Optional[Dict[str, Any]]:
        """Get the next topic to process"""
        # Filter for pending topics
        pending_topics = [t for t in self.topics.values() if t.get('status') == 'pending']

        if not pending_topics:
            return None

        # Sort by priority (descending) and created_at (ascending)
        pending_topics.sort(key=lambda t: (-t.get('priority', 0), t.get('created_at', '')))

        return pending_topics[0]

    def get_queue_stats(self) -> Dict[str, Any]:
        """Get queue statistics"""
        total_topics = len(self.topics)
        status_counts = {}
        priority_counts = {}

        for topic in self.topics.values():
            status = topic.get('status', 'unknown')
            priority = topic.get('priority', 0)

            status_counts[status] = status_counts.get(status, 0) + 1
            priority_counts[priority] = priority_counts.get(priority, 0) + 1

        return {
            'total_topics': total_topics,
            'status_counts': status_counts,
            'priority_counts': priority_counts,
            'queue_status': self.queue_status.value,
            'last_sync_time': self.last_sync_time.isoformat() if self.last_sync_time else None,
            'auto_sync_enabled': self.auto_sync_enabled,
            'sync_interval': self.sync_interval
        }

    async def mark_topic_processing(self, topic_id: str) -> bool:
        """Mark a topic as being processed"""
        return await self.update_topic(topic_id, {'status': 'processing'})

    async def mark_topic_completed(self, topic_id: str, video_id: str = None,
                                  processing_time: int = 0) -> bool:
        """Mark a topic as completed"""
        updates = {'status': 'completed', 'error_message': ''}
        if video_id:
            updates['video_id'] = video_id
        if processing_time > 0:
            updates['processing_time'] = processing_time

        success = await self.update_topic(topic_id, updates)
        if success:
            self._update_stats(topics_completed=1)

        return success

    async def mark_topic_failed(self, topic_id: str, error_message: str,
                               retry: bool = True) -> bool:
        """Mark a topic as failed"""
        topic = self.get_topic(topic_id)
        if not topic:
            return False

        retry_count = topic.get('retry_count', 0)

        # Check if we should retry
        if retry and retry_count < self.max_retries:
            updates = {
                'status': 'pending',
                'error_message': f"Retry {retry_count + 1}: {error_message}",
                'retry_count': retry_count + 1
            }
        else:
            updates = {
                'status': 'failed',
                'error_message': f"Failed after {retry_count} retries: {error_message}"
            }

        success = await self.update_topic(topic_id, updates)
        if success and updates['status'] == 'failed':
            self._update_stats(topics_failed=1)

        return success

    def add_event_callback(self, event_type: QueueEventType, callback: Callable):
        """Add callback for specific event types"""
        self.event_callbacks[event_type].append(callback)

    async def _notify_event(self, event_type: QueueEventType, data: Any):
        """Notify all callbacks for an event type"""
        for callback in self.event_callbacks[event_type]:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(data)
                else:
                    callback(data)
            except Exception as e:
                self.logger.error(f"Error in event callback for {event_type}: {e}")

    async def _load_topics_from_db(self):
        """Load topics from database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute("""
                    SELECT * FROM topics
                    ORDER BY priority DESC, created_at ASC
                """)

                for row in cursor.fetchall():
                    topic = {
                        'id': row[0],
                        'title': row[1],
                        'description': row[2],
                        'keywords': row[3],
                        'priority': row[4],
                        'status': row[5],
                        'estimated_duration': row[6],
                        'cost_estimate': row[7],
                        'created_at': row[8],
                        'updated_at': row[9],
                        'video_id': row[10],
                        'processing_time': row[11],
                        'error_message': row[12],
                        'notes': row[13],
                        'google_sheet_row': row[14],
                        'retry_count': row[15],
                        'metadata': json.loads(row[16]) if row[16] else {}
                    }

                    self.topics[topic['id']] = topic

            self.logger.info(f"Loaded {len(self.topics)} topics from database")

        except Exception as e:
            self.logger.error(f"Failed to load topics from database: {e}")

    def _save_topic_to_db(self, topic: Dict[str, Any]):
        """Save topic to database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO topics
                (id, title, description, keywords, priority, status, estimated_duration,
                 cost_estimate, created_at, updated_at, video_id, processing_time,
                 error_message, notes, google_sheet_row, retry_count, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                topic['id'],
                topic['title'],
                topic['description'],
                topic['keywords'],
                topic['priority'],
                topic['status'],
                topic['estimated_duration'],
                topic['cost_estimate'],
                topic['created_at'],
                topic['updated_at'],
                topic['video_id'],
                topic['processing_time'],
                topic['error_message'],
                topic['notes'],
                topic.get('google_sheet_row'),
                topic.get('retry_count', 0),
                topic.get('metadata')
            ))
            conn.commit()

    async def _sync_from_sheets(self):
        """Sync topics from Google Sheets"""
        try:
            if not self.sheets_client.spreadsheet_id:
                return

            self.sync_in_progress = True
            sheet_topics = await self.sheets_client.sync_sheet_to_topics(self.worksheet_name)

            # Merge sheet topics with local topics
            for sheet_topic in sheet_topics:
                topic_id = sheet_topic.get('id')
                if topic_id and topic_id not in self.topics:
                    # New topic from sheets
                    self.topics[topic_id] = sheet_topic
                    self._save_topic_to_db(sheet_topic)
                    await self._notify_event(QueueEventType.TOPIC_ADDED, sheet_topic)

            self.last_sync_time = datetime.now()
            await self._notify_event(QueueEventType.QUEUE_SYNCED, {
                'direction': 'from_sheets',
                'count': len(sheet_topics)
            })

            self.logger.info(f"Synced {len(sheet_topics)} topics from Google Sheets")

        except Exception as e:
            self.logger.error(f"Failed to sync from Google Sheets: {e}")
            await self._notify_event(QueueEventType.QUEUE_ERROR, {
                'operation': 'sync_from_sheets',
                'error': str(e)
            })
        finally:
            self.sync_in_progress = False

    async def _sync_to_sheets(self):
        """Sync topics to Google Sheets"""
        try:
            if not self.sheets_client.spreadsheet_id:
                return

            self.sync_in_progress = True
            topics_list = list(self.topics.values())

            await self.sheets_client.sync_topics_to_sheet(topics_list, self.worksheet_name)

            self.last_sync_time = datetime.now()
            await self._notify_event(QueueEventType.QUEUE_SYNCED, {
                'direction': 'to_sheets',
                'count': len(topics_list)
            })

            self.logger.info(f"Synced {len(topics_list)} topics to Google Sheets")

        except Exception as e:
            self.logger.error(f"Failed to sync to Google Sheets: {e}")
            await self._notify_event(QueueEventType.QUEUE_ERROR, {
                'operation': 'sync_to_sheets',
                'error': str(e)
            })
        finally:
            self.sync_in_progress = False

    async def _auto_sync_loop(self):
        """Automatic synchronization loop"""
        while self.running and self.auto_sync_enabled:
            try:
                if not self.sync_in_progress:
                    # Perform bidirectional sync
                    await self._sync_from_sheets()
                    await asyncio.sleep(60)  # Small delay between directions
                    await self._sync_to_sheets()

                await asyncio.sleep(self.sync_interval)

            except Exception as e:
                self.logger.error(f"Error in auto-sync loop: {e}")
                await asyncio.sleep(60)

    async def _on_sheet_sync(self, event_type: str, data: Any):
        """Handle sheet sync events"""
        self.logger.debug(f"Sheet sync event: {event_type} - {data}")

    def _update_stats(self, topics_added: int = 0, topics_completed: int = 0,
                     topics_failed: int = 0):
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
                            topics_failed = topics_failed + ?
                        WHERE date = ?
                    """, (topics_added, topics_completed, topics_failed, today))
                else:
                    # Insert new stats
                    conn.execute("""
                        INSERT INTO queue_stats
                        (date, topics_added, topics_completed, topics_failed)
                        VALUES (?, ?, ?, ?)
                    """, (today, topics_added, topics_completed, topics_failed))

                conn.commit()

        except Exception as e:
            self.logger.error(f"Failed to update statistics: {e}")

    async def import_topics_from_json(self, file_path: str) -> int:
        """Import topics from JSON file"""
        try:
            with open(file_path, 'r') as f:
                data = json.load(f)

            topics = data.get('topics', [])
            imported_count = 0

            for topic_data in topics:
                try:
                    await self.add_topic(topic_data, sync_to_sheets=False)
                    imported_count += 1
                except Exception as e:
                    self.logger.error(f"Failed to import topic: {e}")

            # Sync all imported topics to sheets
            if self.sheets_client.spreadsheet_id:
                await self._sync_to_sheets()

            self.logger.info(f"Imported {imported_count} topics from {file_path}")
            return imported_count

        except Exception as e:
            self.logger.error(f"Failed to import topics from {file_path}: {e}")
            return 0

    async def export_topics_to_json(self, file_path: str) -> bool:
        """Export topics to JSON file"""
        try:
            export_data = {
                'export_date': datetime.now().isoformat(),
                'total_topics': len(self.topics),
                'queue_stats': self.get_queue_stats(),
                'topics': list(self.topics.values())
            }

            with open(file_path, 'w') as f:
                json.dump(export_data, f, indent=2)

            self.logger.info(f"Exported {len(self.topics)} topics to {file_path}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to export topics: {e}")
            return False

# Example usage
if __name__ == "__main__":
    async def main():
        # Create queue manager
        queue_manager = TopicQueueManager()

        # Start with sample spreadsheet ID (you'll need to configure this)
        await queue_manager.start(spreadsheet_id="your-spreadsheet-id")

        # Add sample topics
        sample_topics = [
            {
                "title": "AI and Machine Learning Fundamentals",
                "description": "Introduction to AI and ML concepts",
                "keywords": "AI, ML, machine learning, artificial intelligence",
                "priority": TopicPriority.HIGH.value
            },
            {
                "title": "Modern Web Development Practices",
                "description": "Current best practices in web development",
                "keywords": "web dev, javascript, react, nodejs",
                "priority": TopicPriority.NORMAL.value
            }
        ]

        for topic_data in sample_topics:
            topic_id = await queue_manager.add_topic(topic_data)
            print(f"Added topic: {topic_id}")

        # Get queue statistics
        stats = queue_manager.get_queue_stats()
        print(f"Queue Stats: {json.dumps(stats, indent=2)}")

        # Get next topic
        next_topic = queue_manager.get_next_topic()
        if next_topic:
            print(f"Next topic: {next_topic['title']}")

        # Run for a bit to allow sync operations
        await asyncio.sleep(10)

        await queue_manager.stop()

    asyncio.run(main())