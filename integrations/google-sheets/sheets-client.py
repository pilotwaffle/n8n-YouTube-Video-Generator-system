#!/usr/bin/env python3
"""
Google Sheets Client for YouTube Video Generator
Handles Google Sheets API integration for topic queue management
"""

import asyncio
import json
import logging
import time
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Any, Callable
import gspread
from google.oauth2.service_account import Credentials
from google.auth.transport.requests import Request
import sqlite3

class SyncStatus(Enum):
    IDLE = "idle"
    SYNCING = "syncing"
    ERROR = "error"
    PAUSED = "paused"

class SheetOperation(Enum):
    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"

class GoogleSheetsClient:
    """
    Google Sheets API client for managing topic queues and status tracking
    """

    def __init__(self, config_path: str = None):
        self.config_path = config_path or str(Path(__file__).parent.parent.parent / ".env")
        self.db_path = Path(__file__).parent.parent.parent / "data" / "google_sheets.db"

        # Google Sheets configuration
        self.spreadsheet_id = None
        self.service_account_file = None
        self.scopes = [
            'https://www.googleapis.com/auth/spreadsheets',
            'https://www.googleapis.com/auth/drive'
        ]

        # Client state
        self.client = None
        self.spreadsheet = None
        self.worksheets = {}
        self.sync_status = SyncStatus.IDLE

        # Sync configuration
        self.auto_sync_enabled = True
        self.sync_interval = 300  # 5 minutes
        self.last_sync_time = None
        self.sync_callbacks: List[Callable] = []

        # Columns configuration
        self.default_columns = [
            "ID", "Title", "Description", "Keywords", "Priority",
            "Status", "Estimated_Duration", "Cost_Estimate",
            "Created_Date", "Updated_Date", "Video_ID", "Processing_Time",
            "Error_Message", "Notes"
        ]

        # Logging
        self.logger = logging.getLogger(__name__)
        self._setup_logging()

        # Database
        self._init_database()

        # Load configuration
        self._load_config()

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
        """Initialize database for sync tracking"""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS sheet_sync_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    operation TEXT NOT NULL,
                    row_id TEXT,
                    data TEXT,
                    status TEXT,
                    error_message TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            conn.execute("""
                CREATE TABLE IF NOT EXISTS sheet_cache (
                    id TEXT PRIMARY KEY,
                    data TEXT NOT NULL,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            conn.commit()

    def _load_config(self):
        """Load configuration from environment"""
        # These should be loaded from .env file
        # In production, use proper credential management
        try:
            # For development, you can set these environment variables
            import os
            self.service_account_file = os.getenv('GOOGLE_SERVICE_ACCOUNT_FILE', 'service-account.json')
            self.spreadsheet_id = os.getenv('GOOGLE_SHEET_ID')

            if not self.spreadsheet_id:
                self.logger.warning("GOOGLE_SHEET_ID not configured")

        except Exception as e:
            self.logger.error(f"Failed to load Google Sheets configuration: {e}")

    async def authenticate(self) -> bool:
        """Authenticate with Google Sheets API"""
        try:
            # Try service account authentication first
            if self.service_account_file and Path(self.service_account_file).exists():
                creds = Credentials.from_service_account_file(
                    self.service_account_file,
                    scopes=self.scopes
                )
            else:
                # Fall back to OAuth flow (simplified)
                self.logger.warning("Service account file not found, using alternative auth method")
                # In production, implement proper OAuth flow
                return False

            self.client = gspread.authorize(creds)

            # Test connection
            if self.spreadsheet_id:
                self.spreadsheet = self.client.open_by_key(self.spreadsheet_id)
                await self._load_worksheets()
                self.logger.info(f"Connected to spreadsheet: {self.spreadsheet.title}")
                return True
            else:
                self.logger.warning("No spreadsheet ID configured")
                return False

        except Exception as e:
            self.logger.error(f"Failed to authenticate with Google Sheets: {e}")
            return False

    async def create_spreadsheet(self, title: str, share_email: Optional[str] = None) -> str:
        """Create a new Google Spreadsheet"""
        try:
            if not self.client:
                await self.authenticate()

            # Create spreadsheet
            spreadsheet = self.client.create(title)
            self.spreadsheet_id = spreadsheet.id
            self.spreadsheet = spreadsheet

            # Share if email provided
            if share_email:
                spreadsheet.share(share_email, perm_type='user', role='writer')

            # Create default worksheet
            await self.create_worksheet("Topics", self.default_columns)

            self.logger.info(f"Created spreadsheet: {title} (ID: {spreadsheet.id})")
            return spreadsheet.id

        except Exception as e:
            self.logger.error(f"Failed to create spreadsheet: {e}")
            raise

    async def create_worksheet(self, title: str, columns: List[str]) -> bool:
        """Create a new worksheet with specified columns"""
        try:
            if not self.spreadsheet:
                raise ValueError("No spreadsheet selected")

            # Check if worksheet already exists
            try:
                worksheet = self.spreadsheet.worksheet(title)
                self.logger.warning(f"Worksheet '{title}' already exists")
                return False
            except gspread.WorksheetNotFound:
                pass

            # Create new worksheet
            worksheet = self.spreadsheet.add_worksheet(title=title, rows="1000", cols=len(columns))

            # Add header row
            worksheet.append_row(columns)

            # Store worksheet reference
            self.worksheets[title] = worksheet

            self.logger.info(f"Created worksheet '{title}' with columns: {columns}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to create worksheet '{title}': {e}")
            return False

    async def _load_worksheets(self):
        """Load all worksheets from the spreadsheet"""
        try:
            if not self.spreadsheet:
                return

            worksheets = self.spreadsheet.worksheets()
            self.worksheets = {ws.title: ws for ws in worksheets}
            self.logger.info(f"Loaded {len(self.worksheets)} worksheets")

        except Exception as e:
            self.logger.error(f"Failed to load worksheets: {e}")

    async def sync_topics_to_sheet(self, topics: List[Dict[str, Any]],
                                  worksheet_name: str = "Topics") -> bool:
        """Sync topics list to Google Sheet"""
        try:
            self.sync_status = SyncStatus.SYNCING

            if worksheet_name not in self.worksheets:
                await self.create_worksheet(worksheet_name, self.default_columns)

            worksheet = self.worksheets[worksheet_name]

            # Clear existing data (except header)
            worksheet.clear()
            worksheet.append_row(self.default_columns)

            # Add topics data
            for topic in topics:
                row = self._topic_to_row(topic)
                worksheet.append_row(row)

            # Log operation
            self._log_operation("sync_topics", None, json.dumps({"count": len(topics)}), "success")

            self.last_sync_time = datetime.now()
            self.sync_status = SyncStatus.IDLE

            # Notify callbacks
            await self._notify_sync_callbacks("topics_synced", len(topics))

            self.logger.info(f"Synced {len(topics)} topics to worksheet '{worksheet_name}'")
            return True

        except Exception as e:
            self.sync_status = SyncStatus.ERROR
            self._log_operation("sync_topics", None, json.dumps({"error": str(e)}), "error")
            self.logger.error(f"Failed to sync topics to sheet: {e}")
            return False

    async def sync_sheet_to_topics(self, worksheet_name: str = "Topics") -> List[Dict[str, Any]]:
        """Sync topics from Google Sheet to local data"""
        try:
            self.sync_status = SyncStatus.SYNCING

            if worksheet_name not in self.worksheets:
                raise ValueError(f"Worksheet '{worksheet_name}' not found")

            worksheet = self.worksheets[worksheet_name]

            # Get all data
            all_data = worksheet.get_all_records()
            topics = []

            for row_data in all_data:
                topic = self._row_to_topic(row_data)
                topics.append(topic)

            # Cache the data
            cache_key = f"{worksheet_name}_topics"
            self._cache_data(cache_key, json.dumps(topics))

            # Log operation
            self._log_operation("sync_from_sheet", None, json.dumps({"count": len(topics)}), "success")

            self.last_sync_time = datetime.now()
            self.sync_status = SyncStatus.IDLE

            # Notify callbacks
            await self._notify_sync_callbacks("topics_loaded", len(topics))

            self.logger.info(f"Loaded {len(topics)} topics from worksheet '{worksheet_name}'")
            return topics

        except Exception as e:
            self.sync_status = SyncStatus.ERROR
            self._log_operation("sync_from_sheet", None, json.dumps({"error": str(e)}), "error")
            self.logger.error(f"Failed to sync topics from sheet: {e}")
            return []

    async def add_topic_row(self, topic: Dict[str, Any],
                           worksheet_name: str = "Topics") -> bool:
        """Add a single topic row to the worksheet"""
        try:
            if worksheet_name not in self.worksheets:
                await self.create_worksheet(worksheet_name, self.default_columns)

            worksheet = self.worksheets[worksheet_name]
            row = self._topic_to_row(topic)
            worksheet.append_row(row)

            # Log operation
            self._log_operation("add_topic", str(topic.get('id', '')), json.dumps(topic), "success")

            self.logger.info(f"Added topic '{topic.get('title', 'Unknown')}' to worksheet")
            return True

        except Exception as e:
            self._log_operation("add_topic", str(topic.get('id', '')), json.dumps({"error": str(e)}), "error")
            self.logger.error(f"Failed to add topic to worksheet: {e}")
            return False

    async def update_topic_row(self, topic_id: str, updates: Dict[str, Any],
                              worksheet_name: str = "Topics") -> bool:
        """Update a specific topic row in the worksheet"""
        try:
            if worksheet_name not in self.worksheets:
                raise ValueError(f"Worksheet '{worksheet_name}' not found")

            worksheet = self.worksheets[worksheet_name]

            # Find the row with the matching ID
            cell = worksheet.find(str(topic_id))
            if not cell:
                self.logger.warning(f"Topic ID '{topic_id}' not found in worksheet")
                return False

            row_number = cell.row
            current_row = worksheet.row_values(row_number)

            # Update row data
            updated_row = self._update_row_data(current_row, updates)
            worksheet.update_row(row_number, updated_row)

            # Log operation
            self._log_operation("update_topic", topic_id, json.dumps(updates), "success")

            self.logger.info(f"Updated topic ID '{topic_id}' in worksheet")
            return True

        except Exception as e:
            self._log_operation("update_topic", topic_id, json.dumps({"error": str(e)}), "error")
            self.logger.error(f"Failed to update topic in worksheet: {e}")
            return False

    async def delete_topic_row(self, topic_id: str, worksheet_name: str = "Topics") -> bool:
        """Delete a specific topic row from the worksheet"""
        try:
            if worksheet_name not in self.worksheets:
                raise ValueError(f"Worksheet '{worksheet_name}' not found")

            worksheet = self.worksheets[worksheet_name]

            # Find the row with the matching ID
            cell = worksheet.find(str(topic_id))
            if not cell:
                self.logger.warning(f"Topic ID '{topic_id}' not found in worksheet")
                return False

            row_number = cell.row
            worksheet.delete_rows(row_number)

            # Log operation
            self._log_operation("delete_topic", topic_id, None, "success")

            self.logger.info(f"Deleted topic ID '{topic_id}' from worksheet")
            return True

        except Exception as e:
            self._log_operation("delete_topic", topic_id, json.dumps({"error": str(e)}), "error")
            self.logger.error(f"Failed to delete topic from worksheet: {e}")
            return False

    def _topic_to_row(self, topic: Dict[str, Any]) -> List[str]:
        """Convert topic dict to worksheet row format"""
        return [
            str(topic.get('id', '')),
            str(topic.get('title', '')),
            str(topic.get('description', '')),
            str(topic.get('keywords', '')),
            str(topic.get('priority', 0)),
            str(topic.get('status', 'pending')),
            str(topic.get('estimated_duration', 1200)),
            str(topic.get('cost_estimate', 50)),
            str(topic.get('created_at', datetime.now().isoformat())),
            str(topic.get('updated_at', datetime.now().isoformat())),
            str(topic.get('video_id', '')),
            str(topic.get('processing_time', 0)),
            str(topic.get('error_message', '')),
            str(topic.get('notes', ''))
        ]

    def _row_to_topic(self, row_data: Dict[str, Any]) -> Dict[str, Any]:
        """Convert worksheet row data to topic dict format"""
        # Handle variations in column names
        id_val = row_data.get('ID', row_data.get('id', ''))
        title_val = row_data.get('Title', row_data.get('title', ''))
        desc_val = row_data.get('Description', row_data.get('description', ''))
        keywords_val = row_data.get('Keywords', row_data.get('keywords', ''))
        priority_val = row_data.get('Priority', row_data.get('priority', 0))
        status_val = row_data.get('Status', row_data.get('status', 'pending'))
        duration_val = row_data.get('Estimated_Duration', row_data.get('estimated_duration', 1200))
        cost_val = row_data.get('Cost_Estimate', row_data.get('cost_estimate', 50))

        try:
            priority_val = int(priority_val)
            duration_val = int(duration_val)
            cost_val = int(cost_val)
        except (ValueError, TypeError):
            priority_val = 0
            duration_val = 1200
            cost_val = 50

        return {
            'id': id_val,
            'title': title_val,
            'description': desc_val,
            'keywords': keywords_val,
            'priority': priority_val,
            'status': status_val,
            'estimated_duration': duration_val,
            'cost_estimate': cost_val,
            'created_at': row_data.get('Created_Date', row_data.get('created_at', datetime.now().isoformat())),
            'updated_at': row_data.get('Updated_Date', row_data.get('updated_at', datetime.now().isoformat())),
            'video_id': row_data.get('Video_ID', row_data.get('video_id', '')),
            'processing_time': row_data.get('Processing_Time', row_data.get('processing_time', 0)),
            'error_message': row_data.get('Error_Message', row_data.get('error_message', '')),
            'notes': row_data.get('Notes', row_data.get('notes', ''))
        }

    def _update_row_data(self, current_row: List[str], updates: Dict[str, Any]) -> List[str]:
        """Update row data with provided updates"""
        # Create a mapping of column names to indices
        column_map = {col.lower().replace(' ', '_'): i for i, col in enumerate(self.default_columns)}

        # Apply updates
        updated_row = current_row.copy()
        for key, value in updates.items():
            column_key = key.lower().replace(' ', '_')
            if column_key in column_map:
                index = column_map[column_key]
                updated_row[index] = str(value)

        return updated_row

    def _log_operation(self, operation: str, row_id: str, data: str, status: str):
        """Log operation to database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO sheet_sync_log
                (operation, row_id, data, status, timestamp)
                VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
            """, (operation, row_id, data, status))
            conn.commit()

    def _cache_data(self, key: str, data: str):
        """Cache data in database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO sheet_cache
                (id, data, last_updated)
                VALUES (?, ?, CURRENT_TIMESTAMP)
            """, (key, data))
            conn.commit()

    def get_cached_data(self, key: str) -> Optional[str]:
        """Get cached data"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                "SELECT data FROM sheet_cache WHERE id = ?",
                (key,)
            )
            row = cursor.fetchone()
            return row[0] if row else None

    async def _notify_sync_callbacks(self, event_type: str, data: Any):
        """Notify all sync callbacks"""
        for callback in self.sync_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(event_type, data)
                else:
                    callback(event_type, data)
            except Exception as e:
                self.logger.error(f"Error in sync callback: {e}")

    def add_sync_callback(self, callback: Callable):
        """Add callback for sync events"""
        self.sync_callbacks.append(callback)

    def get_sync_status(self) -> Dict[str, Any]:
        """Get current sync status"""
        return {
            "status": self.sync_status.value,
            "auto_sync_enabled": self.auto_sync_enabled,
            "sync_interval": self.sync_interval,
            "last_sync_time": self.last_sync_time.isoformat() if self.last_sync_time else None,
            "spreadsheet_id": self.spreadsheet_id,
            "worksheets": list(self.worksheets.keys())
        }

    async def start_auto_sync(self, interval: int = None):
        """Start automatic synchronization"""
        if interval:
            self.sync_interval = interval

        self.auto_sync_enabled = True
        self.logger.info(f"Started auto-sync with {self.sync_interval}s interval")

    async def stop_auto_sync(self):
        """Stop automatic synchronization"""
        self.auto_sync_enabled = False
        self.logger.info("Stopped auto-sync")

    async def auto_sync_loop(self):
        """Auto-sync loop"""
        while self.auto_sync_enabled:
            try:
                if self.spreadsheet and self.sync_status == SyncStatus.IDLE:
                    # Perform sync
                    topics = await self.sync_sheet_to_topics()
                    if topics:
                        self.logger.info(f"Auto-synced {len(topics)} topics")

                await asyncio.sleep(self.sync_interval)

            except Exception as e:
                self.logger.error(f"Error in auto-sync loop: {e}")
                await asyncio.sleep(60)

    def get_sync_history(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get synchronization history"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT operation, row_id, data, status, timestamp
                FROM sheet_sync_log
                ORDER BY timestamp DESC
                LIMIT ?
            """, (limit,))

            history = []
            for row in cursor.fetchall():
                history.append({
                    "operation": row[0],
                    "row_id": row[1],
                    "data": json.loads(row[2]) if row[2] else None,
                    "status": row[3],
                    "timestamp": row[4]
                })

            return history

    async def export_worksheet(self, worksheet_name: str, file_path: str) -> bool:
        """Export worksheet to CSV file"""
        try:
            if worksheet_name not in self.worksheets:
                raise ValueError(f"Worksheet '{worksheet_name}' not found")

            worksheet = self.worksheets[worksheet_name]

            # Export to CSV
            with open(file_path, 'w', encoding='utf-8') as f:
                for row in worksheet.get_all_values():
                    f.write(','.join(f'"{cell}"' for cell in row) + '\n')

            self.logger.info(f"Exported worksheet '{worksheet_name}' to {file_path}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to export worksheet: {e}")
            return False

# Example usage
if __name__ == "__main__":
    async def main():
        # Create client
        client = GoogleSheetsClient()

        # Authenticate (you'll need to configure credentials first)
        if await client.authenticate():
            # Create a new spreadsheet
            spreadsheet_id = await client.create_spreadsheet("YouTube Topics Queue")

            # Add sample topics
            sample_topics = [
                {
                    "id": "topic-1",
                    "title": "AI and the Future of Work",
                    "description": "Exploring how AI is changing workplaces",
                    "keywords": "AI, future, work",
                    "priority": 5,
                    "status": "pending"
                },
                {
                    "id": "topic-2",
                    "title": "Building Scalable Web Apps",
                    "description": "Best practices for web scalability",
                    "keywords": "web, dev, scaling",
                    "priority": 3,
                    "status": "pending"
                }
            ]

            # Sync topics to sheet
            await client.sync_topics_to_sheet(sample_topics)

            # Read topics back
            loaded_topics = await client.sync_sheet_to_topics()
            print(f"Loaded {len(loaded_topics)} topics from sheet")

            # Get sync status
            status = client.get_sync_status()
            print(f"Sync Status: {json.dumps(status, indent=2)}")

        else:
            print("Failed to authenticate with Google Sheets")

    asyncio.run(main())