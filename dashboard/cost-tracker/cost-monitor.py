#!/usr/bin/env python3
"""
Cost Monitor for YouTube Video Generator
Tracks and analyzes costs for video generation operations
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
from dataclasses import dataclass, asdict

class CostCategory(Enum):
    AI_GENERATION = "ai_generation"
    AUDIO_SYNTHESIS = "audio_synthesis"
    VIDEO_PROCESSING = "video_processing"
    API_CALLS = "api_calls"
    STORAGE = "storage"
    BANDWIDTH = "bandwidth"
    OVERHEAD = "overhead"

@dataclass
class CostEntry:
    id: Optional[str] = None
    video_id: str = ""
    category: CostCategory = CostCategory.AI_GENERATION
    amount_cents: int = 0
    description: str = ""
    timestamp: datetime = None
    metadata: Optional[Dict[str, Any]] = None

@dataclass
class BudgetLimit:
    daily_limit_cents: int = 1000  # $10 per day
    weekly_limit_cents: int = 5000  # $50 per week
    monthly_limit_cents: int = 15000  # $150 per month

@dataclass
class CostForecast:
    daily_forecast: float = 0.0
    weekly_forecast: float = 0.0
    monthly_forecast: float = 0.0
    confidence_score: float = 0.0

class CostMonitor:
    """
    Monitors and analyzes costs for video generation operations
    Provides budget tracking and cost optimization recommendations
    """

    def __init__(self, config_path: str = None):
        self.config_path = config_path or str(Path(__file__).parent.parent.parent / ".env")
        self.db_path = Path(__file__).parent.parent / "data" / "cost_monitor.db"

        # Cost tracking state
        self.monitoring = False
        self.cost_entries: List[CostEntry] = []
        self.budget_limits = BudgetLimit()

        # Current costs
        self.daily_cost = 0
        self.weekly_cost = 0
        self.monthly_cost = 0

        # Cost rates (per operation in cents)
        self.cost_rates = {
            CostCategory.AI_GENERATION: {
                'claude_per_1k_tokens': 25,
                'topic_generation': 15,
                'script_generation': 30
            },
            CostCategory.AUDIO_SYNTHESIS: {
                'elevenlabs_per_1k_chars': 10,
                'voice_synthesis': 20
            },
            CostCategory.VIDEO_PROCESSING: {
                'per_minute_video': 5,
                'thumbnail_generation': 5,
                'video_assembly': 10
            },
            CostCategory.API_CALLS: {
                'youtube_api': 1,
                'google_sheets': 1,
                'analytics': 2
            },
            CostCategory.STORAGE: {
                'per_gb_month': 1
            },
            CostCategory.BANDWIDTH: {
                'per_gb': 5
            }
        }

        # Alerts and notifications
        self.alert_thresholds = {
            'daily_warning': 0.8,  # 80% of daily budget
            'daily_critical': 0.95,  # 95% of daily budget
            'weekly_warning': 0.85,
            'weekly_critical': 0.98,
            'monthly_warning': 0.9,
            'monthly_critical': 0.98
        }

        # Callbacks
        self.cost_callbacks: List[Callable] = []
        self.budget_alert_callbacks: List[Callable] = []

        # Background monitoring
        self.monitoring_task = None
        self.running = False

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
        """Initialize database for cost tracking"""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        with sqlite3.connect(self.db_path) as conn:
            # Cost entries table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS cost_entries (
                    id TEXT PRIMARY KEY,
                    video_id TEXT NOT NULL,
                    category TEXT NOT NULL,
                    amount_cents INTEGER NOT NULL,
                    description TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    metadata TEXT
                )
            """)

            # Daily cost summary table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS daily_cost_summary (
                    date DATE PRIMARY KEY,
                    total_cents INTEGER DEFAULT 0,
                    ai_generation_cents INTEGER DEFAULT 0,
                    audio_synthesis_cents INTEGER DEFAULT 0,
                    video_processing_cents INTEGER DEFAULT 0,
                    api_calls_cents INTEGER DEFAULT 0,
                    storage_cents INTEGER DEFAULT 0,
                    bandwidth_cents INTEGER DEFAULT 0,
                    overhead_cents INTEGER DEFAULT 0,
                    videos_processed INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Budget limits table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS budget_limits (
                    id INTEGER PRIMARY KEY,
                    daily_limit_cents INTEGER DEFAULT 1000,
                    weekly_limit_cents INTEGER DEFAULT 5000,
                    monthly_limit_cents INTEGER DEFAULT 15000,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Cost alerts table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS cost_alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    alert_type TEXT NOT NULL,
                    period TEXT NOT NULL,
                    current_cents INTEGER,
                    limit_cents INTEGER,
                    percentage REAL,
                    message TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Initialize budget limits if not exist
            cursor = conn.execute("SELECT COUNT(*) FROM budget_limits")
            if cursor.fetchone()[0] == 0:
                conn.execute("""
                    INSERT INTO budget_limits
                    (daily_limit_cents, weekly_limit_cents, monthly_limit_cents)
                    VALUES (?, ?, ?)
                """, (self.budget_limits.daily_limit_cents,
                      self.budget_limits.weekly_limit_cents,
                      self.budget_limits.monthly_limit_cents))

            conn.commit()

    async def start_monitoring(self):
        """Start cost monitoring"""
        self.monitoring = True
        self.running = True

        # Load existing data
        await self._load_cost_data()

        # Start background monitoring
        self.monitoring_task = asyncio.create_task(self._monitoring_loop())

        self.logger.info("Cost monitoring started")

    async def stop_monitoring(self):
        """Stop cost monitoring"""
        self.monitoring = False
        self.running = False

        if self.monitoring_task:
            self.monitoring_task.cancel()
            try:
                await self.monitoring_task
            except asyncio.CancelledError:
                pass

        self.logger.info("Cost monitoring stopped")

    async def add_cost_entry(self, video_id: str, category: CostCategory,
                            amount_cents: int, description: str = "",
                            metadata: Optional[Dict[str, Any]] = None) -> str:
        """Add a new cost entry"""
        try:
            import uuid
            entry_id = str(uuid.uuid4())

            entry = CostEntry(
                id=entry_id,
                video_id=video_id,
                category=category,
                amount_cents=amount_cents,
                description=description,
                timestamp=datetime.now(),
                metadata=metadata
            )

            # Add to memory
            self.cost_entries.append(entry)

            # Save to database
            self._save_cost_entry(entry)

            # Update current costs
            await self._update_current_costs()

            # Check budget limits
            await self._check_budget_limits()

            # Notify callbacks
            await self._notify_cost_callbacks(entry)

            self.logger.info(f"Added cost entry: {category.value} - ${amount_cents/100:.2f}")
            return entry_id

        except Exception as e:
            self.logger.error(f"Failed to add cost entry: {e}")
            raise

    async def estimate_video_cost(self, topic_data: Dict[str, Any]) -> Dict[str, Any]:
        """Estimate cost for video generation"""
        try:
            total_cost_cents = 0
            cost_breakdown = {}

            # AI generation costs
            estimated_tokens = len(topic_data.get('description', '')) * 1.5  # Rough estimate
            script_cost = self.cost_rates[CostCategory.AI_GENERATION]['script_generation']
            cost_breakdown['script_generation'] = script_cost
            total_cost_cents += script_cost

            # Audio synthesis costs
            estimated_chars = len(topic_data.get('description', '')) * 8  # Rough estimate
            audio_cost = self.cost_rates[CostCategory.AUDIO_SYNTHESIS]['voice_synthesis']
            cost_breakdown['audio_synthesis'] = audio_cost
            total_cost_cents += audio_cost

            # Video processing costs
            duration_minutes = topic_data.get('estimated_duration', 1200) / 60
            video_cost = int(duration_minutes * self.cost_rates[CostCategory.VIDEO_PROCESSING]['per_minute_video'])
            cost_breakdown['video_processing'] = video_cost
            total_cost_cents += video_cost

            # Thumbnail generation
            thumbnail_cost = self.cost_rates[CostCategory.VIDEO_PROCESSING]['thumbnail_generation']
            cost_breakdown['thumbnail_generation'] = thumbnail_cost
            total_cost_cents += thumbnail_cost

            # API calls overhead
            api_cost = self.cost_rates[CostCategory.API_CALLS]['youtube_api'] + \
                      self.cost_rates[CostCategory.API_CALLS]['google_sheets'] + \
                      self.cost_rates[CostCategory.API_CALLS]['analytics']
            cost_breakdown['api_calls'] = api_cost
            total_cost_cents += api_cost

            # Add overhead (10%)
            overhead = int(total_cost_cents * 0.1)
            cost_breakdown['overhead'] = overhead
            total_cost_cents += overhead

            return {
                'total_cost_cents': total_cost_cents,
                'total_cost_dollars': total_cost_cents / 100,
                'cost_breakdown': cost_breakdown,
                'confidence': 0.85  # 85% confidence in estimate
            }

        except Exception as e:
            self.logger.error(f"Failed to estimate video cost: {e}")
            return {
                'total_cost_cents': 50,
                'total_cost_dollars': 0.50,
                'cost_breakdown': {'default': 50},
                'confidence': 0.1
            }

    def get_current_costs(self) -> Dict[str, Any]:
        """Get current cost information"""
        return {
            'today_cost': self.daily_cost / 100,
            'weekly_cost': self.weekly_cost / 100,
            'monthly_cost': self.monthly_cost / 100,
            'today_cost_cents': self.daily_cost,
            'weekly_cost_cents': self.weekly_cost,
            'monthly_cost_cents': self.monthly_cost,
            'budget_limits': {
                'daily_limit': self.budget_limits.daily_limit_cents / 100,
                'weekly_limit': self.budget_limits.weekly_limit_cents / 100,
                'monthly_limit': self.budget_limits.monthly_limit_cents / 100
            },
            'budget_percentages': {
                'daily_percentage': (self.daily_cost / self.budget_limits.daily_limit_cents) * 100 if self.budget_limits.daily_limit_cents > 0 else 0,
                'weekly_percentage': (self.weekly_cost / self.budget_limits.weekly_limit_cents) * 100 if self.budget_limits.weekly_limit_cents > 0 else 0,
                'monthly_percentage': (self.monthly_cost / self.budget_limits.monthly_limit_cents) * 100 if self.budget_limits.monthly_limit_cents > 0 else 0
            },
            'total_entries': len(self.cost_entries)
        }

    def get_cost_analytics(self, days: int = 30) -> Dict[str, Any]:
        """Get cost analytics for specified period"""
        try:
            cutoff_date = datetime.now() - timedelta(days=days)

            with sqlite3.connect(self.db_path) as conn:
                # Get daily cost summaries
                cursor = conn.execute("""
                    SELECT * FROM daily_cost_summary
                    WHERE date >= ?
                    ORDER BY date DESC
                """, (cutoff_date.strftime('%Y-%m-%d'),))

                daily_summaries = []
                for row in cursor.fetchall():
                    daily_summaries.append({
                        'date': row[0],
                        'total_cents': row[1],
                        'videos_processed': row[9],
                        'avg_cost_per_video': row[1] / row[9] if row[9] > 0 else 0
                    })

                # Get category breakdown
                cursor = conn.execute("""
                    SELECT category, SUM(amount_cents) as total_cents, COUNT(*) as entry_count
                    FROM cost_entries
                    WHERE timestamp >= ?
                    GROUP BY category
                    ORDER BY total_cents DESC
                """, (cutoff_date.isoformat(),))

                category_breakdown = {}
                for row in cursor.fetchall():
                    category_breakdown[row[0]] = {
                        'total_cents': row[1],
                        'total_dollars': row[1] / 100,
                        'entry_count': row[2],
                        'avg_cost_per_entry': row[1] / row[2] if row[2] > 0 else 0
                    }

                # Calculate averages
                total_cents = sum(summary['total_cents'] for summary in daily_summaries)
                total_days = len(daily_summaries)
                avg_daily_cost = total_cents / total_days if total_days > 0 else 0

                return {
                    'period_days': days,
                    'total_cost_cents': total_cents,
                    'total_cost_dollars': total_cents / 100,
                    'avg_daily_cost_cents': avg_daily_cost,
                    'avg_daily_cost_dollars': avg_daily_cost / 100,
                    'daily_summaries': daily_summaries,
                    'category_breakdown': category_breakdown,
                    'total_videos_processed': sum(summary['videos_processed'] for summary in daily_summaries),
                    'avg_cost_per_video_cents': total_cents / sum(summary['videos_processed'] for summary in daily_summaries) if sum(summary['videos_processed'] for summary in daily_summaries) > 0 else 0
                }

        except Exception as e:
            self.logger.error(f"Failed to get cost analytics: {e}")
            return {'error': str(e)}

    def get_cost_forecast(self, days: int = 30) -> CostForecast:
        """Generate cost forecast based on historical data"""
        try:
            analytics = self.get_cost_analytics(days=days)

            if 'error' in analytics:
                return CostForecast()

            # Simple forecasting based on average daily cost
            avg_daily_cents = analytics['avg_daily_cost_cents']

            # Calculate trend (simple linear trend)
            daily_summaries = analytics['daily_summaries']
            if len(daily_summaries) >= 7:
                recent_avg = sum(s['total_cents'] for s in daily_summaries[:7]) / 7
                older_avg = sum(s['total_cents'] for s in daily_summaries[7:14]) / 7 if len(daily_summaries) >= 14 else recent_avg
                trend_factor = recent_avg / older_avg if older_avg > 0 else 1.0
            else:
                trend_factor = 1.0

            # Apply trend factor
            forecast_daily_cents = avg_daily_cents * trend_factor

            return CostForecast(
                daily_forecast=forecast_daily_cents / 100,
                weekly_forecast=(forecast_daily_cents * 7) / 100,
                monthly_forecast=(forecast_daily_cents * 30) / 100,
                confidence_score=min(0.9, max(0.1, len(daily_summaries) / 30))  # Confidence based on data amount
            )

        except Exception as e:
            self.logger.error(f"Failed to generate cost forecast: {e}")
            return CostForecast()

    def set_budget_limits(self, daily_limit: int = None, weekly_limit: int = None,
                         monthly_limit: int = None) -> bool:
        """Set budget limits"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                updates = []
                params = []

                if daily_limit is not None:
                    updates.append("daily_limit_cents = ?")
                    params.append(daily_limit)
                    self.budget_limits.daily_limit_cents = daily_limit

                if weekly_limit is not None:
                    updates.append("weekly_limit_cents = ?")
                    params.append(weekly_limit)
                    self.budget_limits.weekly_limit_cents = weekly_limit

                if monthly_limit is not None:
                    updates.append("monthly_limit_cents = ?")
                    params.append(monthly_limit)
                    self.budget_limits.monthly_limit_cents = monthly_limit

                if updates:
                    conn.execute(f"""
                        UPDATE budget_limits
                        SET {', '.join(updates)}, updated_at = CURRENT_TIMESTAMP
                    """, params)
                    conn.commit()

                self.logger.info("Budget limits updated")
                return True

        except Exception as e:
            self.logger.error(f"Failed to set budget limits: {e}")
            return False

    async def _load_cost_data(self):
        """Load existing cost data"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                # Load recent cost entries
                cursor = conn.execute("""
                    SELECT * FROM cost_entries
                    WHERE timestamp >= date('now', '-30 days')
                    ORDER BY timestamp DESC
                """)

                for row in cursor.fetchall():
                    entry = CostEntry(
                        id=row[0],
                        video_id=row[1],
                        category=CostCategory(row[2]),
                        amount_cents=row[3],
                        description=row[4],
                        timestamp=datetime.fromisoformat(row[5]) if row[5] else None,
                        metadata=json.loads(row[6]) if row[6] else None
                    )
                    self.cost_entries.append(entry)

            # Update current costs
            await self._update_current_costs()

            self.logger.info(f"Loaded {len(self.cost_entries)} cost entries")

        except Exception as e:
            self.logger.error(f"Failed to load cost data: {e}")

    async def _update_current_costs(self):
        """Update current cost calculations"""
        try:
            now = datetime.now()

            # Calculate daily cost
            daily_cutoff = now.replace(hour=0, minute=0, second=0, microsecond=0)
            self.daily_cost = sum(
                entry.amount_cents for entry in self.cost_entries
                if entry.timestamp and entry.timestamp >= daily_cutoff
            )

            # Calculate weekly cost
            weekly_cutoff = daily_cutoff - timedelta(days=now.weekday())
            self.weekly_cost = sum(
                entry.amount_cents for entry in self.cost_entries
                if entry.timestamp and entry.timestamp >= weekly_cutoff
            )

            # Calculate monthly cost
            monthly_cutoff = daily_cutoff.replace(day=1)
            self.monthly_cost = sum(
                entry.amount_cents for entry in self.cost_entries
                if entry.timestamp and entry.timestamp >= monthly_cutoff
            )

        except Exception as e:
            self.logger.error(f"Failed to update current costs: {e}")

    async def _check_budget_limits(self):
        """Check if current costs exceed budget limits"""
        try:
            alerts = []

            # Check daily budget
            daily_percentage = (self.daily_cost / self.budget_limits.daily_limit_cents) * 100 if self.budget_limits.daily_limit_cents > 0 else 0
            if daily_percentage >= self.alert_thresholds['daily_critical']:
                alerts.append({
                    'type': 'critical',
                    'period': 'daily',
                    'percentage': daily_percentage,
                    'message': f'Daily budget {daily_percentage:.1f}% used!'
                })
            elif daily_percentage >= self.alert_thresholds['daily_warning']:
                alerts.append({
                    'type': 'warning',
                    'period': 'daily',
                    'percentage': daily_percentage,
                    'message': f'Daily budget {daily_percentage:.1f}% used'
                })

            # Check weekly budget
            weekly_percentage = (self.weekly_cost / self.budget_limits.weekly_limit_cents) * 100 if self.budget_limits.weekly_limit_cents > 0 else 0
            if weekly_percentage >= self.alert_thresholds['weekly_critical']:
                alerts.append({
                    'type': 'critical',
                    'period': 'weekly',
                    'percentage': weekly_percentage,
                    'message': f'Weekly budget {weekly_percentage:.1f}% used!'
                })
            elif weekly_percentage >= self.alert_thresholds['weekly_warning']:
                alerts.append({
                    'type': 'warning',
                    'period': 'weekly',
                    'percentage': weekly_percentage,
                    'message': f'Weekly budget {weekly_percentage:.1f}% used'
                })

            # Check monthly budget
            monthly_percentage = (self.monthly_cost / self.budget_limits.monthly_limit_cents) * 100 if self.budget_limits.monthly_limit_cents > 0 else 0
            if monthly_percentage >= self.alert_thresholds['monthly_critical']:
                alerts.append({
                    'type': 'critical',
                    'period': 'monthly',
                    'percentage': monthly_percentage,
                    'message': f'Monthly budget {monthly_percentage:.1f}% used!'
                })
            elif monthly_percentage >= self.alert_thresholds['monthly_warning']:
                alerts.append({
                    'type': 'warning',
                    'period': 'monthly',
                    'percentage': monthly_percentage,
                    'message': f'Monthly budget {monthly_percentage:.1f}% used'
                })

            # Send alerts
            for alert in alerts:
                await self._send_budget_alert(alert)

        except Exception as e:
            self.logger.error(f"Failed to check budget limits: {e}")

    async def _send_budget_alert(self, alert: Dict[str, Any]):
        """Send budget alert"""
        try:
            # Save alert to database
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    INSERT INTO cost_alerts
                    (alert_type, period, current_cents, limit_cents, percentage, message)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    alert['type'],
                    alert['period'],
                    self.daily_cost if alert['period'] == 'daily' else
                    self.weekly_cost if alert['period'] == 'weekly' else
                    self.monthly_cost,
                    self.budget_limits.daily_limit_cents if alert['period'] == 'daily' else
                    self.budget_limits.weekly_limit_cents if alert['period'] == 'weekly' else
                    self.budget_limits.monthly_limit_cents,
                    alert['percentage'],
                    alert['message']
                ))
                conn.commit()

            # Notify callbacks
            for callback in self.budget_alert_callbacks:
                try:
                    if asyncio.iscoroutinefunction(callback):
                        await callback(alert)
                    else:
                        callback(alert)
                except Exception as e:
                    self.logger.error(f"Error in budget alert callback: {e}")

            self.logger.warning(f"Budget alert: {alert['message']}")

        except Exception as e:
            self.logger.error(f"Failed to send budget alert: {e}")

    def _save_cost_entry(self, entry: CostEntry):
        """Save cost entry to database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO cost_entries
                (id, video_id, category, amount_cents, description, timestamp, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                entry.id,
                entry.video_id,
                entry.category.value,
                entry.amount_cents,
                entry.description,
                entry.timestamp.isoformat(),
                json.dumps(entry.metadata) if entry.metadata else None
            ))
            conn.commit()

    async def _notify_cost_callbacks(self, entry: CostEntry):
        """Notify cost callbacks"""
        for callback in self.cost_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(entry)
                else:
                    callback(entry)
            except Exception as e:
                self.logger.error(f"Error in cost callback: {e}")

    async def _monitoring_loop(self):
        """Background monitoring loop"""
        while self.running:
            try:
                # Update daily cost summary
                await self._update_daily_summary()

                # Clean old data
                self._clean_old_data()

                # Check budget limits
                await self._check_budget_limits()

                await asyncio.sleep(3600)  # Check every hour

            except Exception as e:
                self.logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(300)  # Wait 5 minutes on error

    async def _update_daily_summary(self):
        """Update daily cost summary"""
        try:
            today = datetime.now().date()

            # Calculate today's costs by category
            category_costs = {}
            videos_processed = set()

            daily_cutoff = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

            for entry in self.cost_entries:
                if entry.timestamp and entry.timestamp >= daily_cutoff:
                    category = entry.category.value
                    category_costs[category] = category_costs.get(category, 0) + entry.amount_cents
                    videos_processed.add(entry.video_id)

            # Save to database
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    INSERT OR REPLACE INTO daily_cost_summary
                    (date, total_cents, ai_generation_cents, audio_synthesis_cents,
                     video_processing_cents, api_calls_cents, storage_cents,
                     bandwidth_cents, overhead_cents, videos_processed)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    today,
                    sum(category_costs.values()),
                    category_costs.get('ai_generation', 0),
                    category_costs.get('audio_synthesis', 0),
                    category_costs.get('video_processing', 0),
                    category_costs.get('api_calls', 0),
                    category_costs.get('storage', 0),
                    category_costs.get('bandwidth', 0),
                    category_costs.get('overhead', 0),
                    len(videos_processed)
                ))
                conn.commit()

        except Exception as e:
            self.logger.error(f"Failed to update daily summary: {e}")

    def _clean_old_data(self):
        """Clean old cost data"""
        try:
            cutoff_date = datetime.now() - timedelta(days=90)

            with sqlite3.connect(self.db_path) as conn:
                # Clean old cost entries
                conn.execute(
                    "DELETE FROM cost_entries WHERE timestamp < ?",
                    (cutoff_date.isoformat(),)
                )

                # Clean old alerts
                conn.execute(
                    "DELETE FROM cost_alerts WHERE created_at < ?",
                    (cutoff_date.isoformat(),)
                )

                conn.commit()

        except Exception as e:
            self.logger.error(f"Failed to clean old data: {e}")

    def add_cost_callback(self, callback: Callable):
        """Add callback for cost events"""
        self.cost_callbacks.append(callback)

    def add_budget_alert_callback(self, callback: Callable):
        """Add callback for budget alerts"""
        self.budget_alert_callbacks.append(callback)

    def export_cost_data(self, file_path: str, days: int = 30) -> bool:
        """Export cost data to JSON file"""
        try:
            analytics = self.get_cost_analytics(days)

            export_data = {
                'export_date': datetime.now().isoformat(),
                'period_days': days,
                'current_costs': self.get_current_costs(),
                'analytics': analytics,
                'forecast': asdict(self.get_cost_forecast(days)),
                'budget_limits': {
                    'daily_limit': self.budget_limits.daily_limit_cents,
                    'weekly_limit': self.budget_limits.weekly_limit_cents,
                    'monthly_limit': self.budget_limits.monthly_limit_cents
                }
            }

            with open(file_path, 'w') as f:
                json.dump(export_data, f, indent=2, default=str)

            self.logger.info(f"Exported cost data to {file_path}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to export cost data: {e}")
            return False

# Example usage
if __name__ == "__main__":
    async def main():
        # Create cost monitor
        cost_monitor = CostMonitor()
        await cost_monitor.start_monitoring()

        # Add sample cost entry
        await cost_monitor.add_cost_entry(
            video_id="test-video-1",
            category=CostCategory.AI_GENERATION,
            amount_cents=25,
            description="Script generation for test video"
        )

        # Get current costs
        current_costs = cost_monitor.get_current_costs()
        print(f"Current costs: {json.dumps(current_costs, indent=2)}")

        # Estimate video cost
        topic_data = {
            "title": "Test Video",
            "description": "This is a test video for demonstration",
            "estimated_duration": 1200
        }

        estimate = await cost_monitor.estimate_video_cost(topic_data)
        print(f"Video cost estimate: {json.dumps(estimate, indent=2)}")

        # Get analytics
        analytics = cost_monitor.get_cost_analytics(days=7)
        print(f"7-day analytics: {json.dumps(analytics, indent=2)}")

        # Get forecast
        forecast = cost_monitor.get_cost_forecast(days=7)
        print(f"Cost forecast: {json.dumps(asdict(forecast), indent=2)}")

        await cost_monitor.stop_monitoring()

    asyncio.run(main())