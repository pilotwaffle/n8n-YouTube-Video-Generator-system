#!/usr/bin/env python3
"""
YouTube Analytics Collector for YouTube Video Generator
Collects and processes YouTube Analytics API data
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

try:
    from googleapiclient.discovery import build
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from google_auth_oauthlib.flow import InstalledAppFlow
except ImportError:
    print("Google API client not installed. Run: pip install google-api-python-client google-auth-httplib2")
    exit(1)

class MetricType(Enum):
    VIEWS = "views"
    WATCH_TIME_MINUTES = "watch_time_minutes"
    AVERAGE_VIEW_DURATION = "average_view_duration"
    SUBSCRIBERS_GAINED = "subscribers_gained"
    SUBSCRIBERS_LOST = "subscribers_lost"
    LIKES = "likes"
    DISLIKES = "dislikes"
    COMMENTS = "comments"
    SHARES = "shares"
    CTR = "click_through_rate"
    IMPRESSIONS = "impressions"
    IMPRESSIONS_CTR = "impressions_ctr"
    REVENUE = "revenue"
    RPM = "rpm"

class Dimension(Enum):
    DAY = "day"
    VIDEO = "video"
    COUNTRY = "country"
    DEVICE_TYPE = "device_type"
    TRAFFIC_SOURCE = "traffic_source"
    DEMOGRAPHIC_AGE_GROUP = "age_group"
    DEMOGRAPHIC_GENDER = "gender"

@dataclass
class AnalyticsMetric:
    video_id: str
    metric_type: MetricType
    value: float
    dimension: Optional[Dimension] = None
    dimension_value: Optional[str] = None
    date: Optional[datetime] = None

@dataclass
class VideoPerformance:
    video_id: str
    title: str
    published_at: datetime
    metrics: Dict[MetricType, float]
    demographics: Dict[str, Any]
    traffic_sources: Dict[str, float]
    audience_retention: List[Dict[str, Any]]
    revenue_data: Dict[str, float]

class YouTubeAnalyticsCollector:
    """
    Collects and processes YouTube Analytics data for video performance tracking
    """

    def __init__(self, config_path: str = None):
        self.config_path = config_path or str(Path(__file__).parent.parent.parent / ".env")
        self.db_path = Path(__file__).parent.parent.parent / "data" / "youtube_analytics.db"

        # YouTube Analytics configuration
        self.scopes = [
            'https://www.googleapis.com/auth/yt-analytics.readonly',
            'https://www.googleapis.com/auth/yt-analytics-monetary.readonly',
            'https://www.googleapis.com/auth/youtube.readonly'
        ]
        self.client_secrets_file = None
        self.credentials_file = None
        self.channel_id = None

        # API clients
        self.youtube_client = None
        self.analytics_client = None
        self.credentials = None

        # Collection state
        self.collection_enabled = False
        self.collection_interval = 3600  # 1 hour
        self.last_collection_time = None

        # Data cache
        self.metrics_cache: Dict[str, List[AnalyticsMetric]] = {}
        self.video_performance_cache: Dict[str, VideoPerformance] = {}

        # Callbacks
        self.data_callbacks: List[Callable] = []

        # Background tasks
        self.collection_task = None
        self.running = False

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
        """Initialize database for analytics data"""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        with sqlite3.connect(self.db_path) as conn:
            # Video metadata table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS videos (
                    video_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    description TEXT,
                    published_at TIMESTAMP,
                    duration_seconds INTEGER,
                    thumbnail_url TEXT,
                    tags TEXT,
                    category_id INTEGER,
                    default_language TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Analytics metrics table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS analytics_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    video_id TEXT NOT NULL,
                    metric_type TEXT NOT NULL,
                    value REAL NOT NULL,
                    dimension TEXT,
                    dimension_value TEXT,
                    date DATE,
                    collected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (video_id) REFERENCES videos(video_id)
                )
            """)

            # Daily performance summary table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS daily_performance (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    video_id TEXT NOT NULL,
                    date DATE NOT NULL,
                    views INTEGER DEFAULT 0,
                    watch_time_minutes INTEGER DEFAULT 0,
                    subscribers_gained INTEGER DEFAULT 0,
                    likes INTEGER DEFAULT 0,
                    comments INTEGER DEFAULT 0,
                    revenue_cents INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(video_id, date)
                )
            """)

            # Traffic sources table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS traffic_sources (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    video_id TEXT NOT NULL,
                    source_type TEXT NOT NULL,
                    views INTEGER DEFAULT 0,
                    percentage REAL DEFAULT 0.0,
                    date DATE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Audience retention table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS audience_retention (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    video_id TEXT NOT NULL,
                    position_seconds INTEGER,
                    audience_percentage REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Collection log table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS collection_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    operation TEXT NOT NULL,
                    video_id TEXT,
                    status TEXT,
                    metrics_count INTEGER,
                    error_message TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            conn.commit()

    def _load_config(self):
        """Load configuration from environment"""
        try:
            import os
            self.client_secrets_file = os.getenv('YOUTUBE_CLIENT_SECRETS_FILE', 'client_secrets.json')
            self.credentials_file = os.getenv('YOUTUBE_CREDENTIALS_FILE', 'youtube_credentials.json')
            self.channel_id = os.getenv('YOUTUBE_CHANNEL_ID')

            if not all([self.client_secrets_file, self.channel_id]):
                self.logger.warning("YouTube Analytics configuration incomplete")

        except Exception as e:
            self.logger.error(f"Failed to load YouTube Analytics configuration: {e}")

    async def authenticate(self) -> bool:
        """Authenticate with YouTube Analytics API"""
        try:
            # Load existing credentials if available
            if self.credentials_file and Path(self.credentials_file).exists():
                self.credentials = Credentials.from_authorized_user_file(
                    self.credentials_file, self.scopes
                )

            # If credentials are invalid or don't exist, get new ones
            if not self.credentials or not self.credentials.valid:
                if self.credentials and self.credentials.expired and self.credentials.refresh_token:
                    self.credentials.refresh(Request())
                else:
                    if not self.client_secrets_file or not Path(self.client_secrets_file).exists():
                        raise FileNotFoundError("Client secrets file not found")

                    flow = InstalledAppFlow.from_client_secrets_file(
                        self.client_secrets_file, self.scopes
                    )
                    self.credentials = flow.run_local_server(port=0)

                # Save credentials for future use
                if self.credentials_file:
                    with open(self.credentials_file, 'w') as token:
                        token.write(self.credentials.to_json())

            # Build API clients
            self.youtube_client = build('youtube', 'v3', credentials=self.credentials)
            self.analytics_client = build('youtubeAnalytics', 'v2', credentials=self.credentials)

            # Test connection by getting channel info
            if self.channel_id:
                response = self.analytics_client.reports().query(
                    ids=f'channel=={self.channel_id}',
                    startDate='2023-01-01',
                    endDate='2023-01-02',
                    metrics='views'
                ).execute()

                self.logger.info("Successfully authenticated with YouTube Analytics")
                return True
            else:
                self.logger.warning("No channel ID configured")
                return False

        except Exception as e:
            self.logger.error(f"Failed to authenticate with YouTube Analytics: {e}")
            return False

    async def start_collection(self, interval: int = 3600):
        """Start automatic data collection"""
        try:
            if not await self.authenticate():
                self.collection_enabled = False
                return False

            self.collection_enabled = True
            self.collection_interval = interval
            self.running = True

            # Start background collection task
            self.collection_task = asyncio.create_task(self._collection_loop())

            self.logger.info(f"Started YouTube Analytics collection with {interval}s interval")
            return True

        except Exception as e:
            self.logger.error(f"Failed to start collection: {e}")
            self.collection_enabled = False
            return False

    async def stop_collection(self):
        """Stop automatic data collection"""
        self.collection_enabled = False
        self.running = False

        if self.collection_task:
            self.collection_task.cancel()
            try:
                await self.collection_task
            except asyncio.CancelledError:
                pass

        self.logger.info("Stopped YouTube Analytics collection")

    async def collect_video_metrics(self, video_id: str, start_date: datetime = None,
                                  end_date: datetime = None) -> List[AnalyticsMetric]:
        """Collect analytics metrics for a specific video"""
        try:
            if not self.analytics_client:
                raise ValueError("Analytics client not initialized")

            # Default to last 30 days if no dates provided
            if not start_date:
                start_date = datetime.now() - timedelta(days=30)
            if not end_date:
                end_date = datetime.now()

            start_date_str = start_date.strftime('%Y-%m-%d')
            end_date_str = end_date.strftime('%Y-%m-%d')

            metrics_list = [
                'views', 'estimatedMinutesWatched', 'averageViewDuration',
                'subscribersGained', 'likes', 'dislikes', 'comments',
                'shares', 'annotationClicks', 'annotationImpressions'
            ]

            # Query basic metrics
            response = self.analytics_client.reports().query(
                ids=f'channel=={self.channel_id}',
                startDate=start_date_str,
                endDate=end_date_str,
                metrics=','.join(metrics_list),
                dimensions='day,video',
                filters=f'video=={video_id}'
            ).execute()

            metrics = []
            if 'rows' in response:
                for row in response['rows']:
                    date = datetime.strptime(row[0], '%Y-%m-%d')

                    # Map response columns to metrics
                    metric_map = {
                        'views': MetricType.VIEWS,
                        'estimatedMinutesWatched': MetricType.WATCH_TIME_MINUTES,
                        'averageViewDuration': MetricType.AVERAGE_VIEW_DURATION,
                        'subscribersGained': MetricType.SUBSCRIBERS_GAINED,
                        'likes': MetricType.LIKES,
                        'dislikes': MetricType.DISLIKES,
                        'comments': MetricType.COMMENTS,
                        'shares': MetricType.SHARES
                    }

                    for i, metric_name in enumerate(response['columnHeaders'][2:]['name']):
                        metric_type = metric_map.get(metric_name)
                        if metric_type and i + 2 < len(row):
                            metric = AnalyticsMetric(
                                video_id=video_id,
                                metric_type=metric_type,
                                value=float(row[i + 2]),
                                dimension=Dimension.DAY,
                                dimension_value=date.strftime('%Y-%m-%d'),
                                date=date
                            )
                            metrics.append(metric)

            # Save to database
            self._save_metrics(metrics)

            # Update cache
            if video_id not in self.metrics_cache:
                self.metrics_cache[video_id] = []
            self.metrics_cache[video_id].extend(metrics)

            self._log_collection("collect_video_metrics", video_id, "success", len(metrics))

            self.logger.info(f"Collected {len(metrics)} metrics for video {video_id}")
            return metrics

        except Exception as e:
            self._log_collection("collect_video_metrics", video_id, "error", 0, str(e))
            self.logger.error(f"Failed to collect metrics for video {video_id}: {e}")
            return []

    async def collect_traffic_sources(self, video_id: str) -> Dict[str, float]:
        """Collect traffic source data for a video"""
        try:
            if not self.analytics_client:
                raise ValueError("Analytics client not initialized")

            end_date = datetime.now()
            start_date = end_date - timedelta(days=30)

            response = self.analytics_client.reports().query(
                ids=f'channel=={self.channel_id}',
                startDate=start_date.strftime('%Y-%m-%d'),
                endDate=end_date.strftime('%Y-%m-%d'),
                metrics='views',
                dimensions='insightTrafficSourceType',
                filters=f'video=={video_id}'
            ).execute()

            traffic_sources = {}
            if 'rows' in response:
                for row in response['rows']:
                    source_type = row[0]
                    views = int(row[1])
                    traffic_sources[source_type] = views

            # Save to database
            self._save_traffic_sources(video_id, traffic_sources)

            self._log_collection("collect_traffic_sources", video_id, "success", len(traffic_sources))

            self.logger.info(f"Collected traffic sources for video {video_id}: {len(traffic_sources)} sources")
            return traffic_sources

        except Exception as e:
            self._log_collection("collect_traffic_sources", video_id, "error", 0, str(e))
            self.logger.error(f"Failed to collect traffic sources for video {video_id}: {e}")
            return {}

    async def collect_audience_retention(self, video_id: str) -> List[Dict[str, Any]]:
        """Collect audience retention data for a video"""
        try:
            if not self.analytics_client:
                raise ValueError("Analytics client not initialized")

            response = self.analytics_client.reports().query(
                ids=f'channel=={self.channel_id}',
                startDate='2020-01-01',
                endDate=datetime.now().strftime('%Y-%m-%d'),
                metrics='audienceRetention',
                dimensions='elapsedVideoTimeRatio',
                filters=f'video=={video_id}'
            ).execute()

            retention_data = []
            if 'rows' in response:
                for row in response['rows']:
                    position_percentage = float(row[0]) * 100
                    audience_percentage = float(row[1]) * 100

                    retention_data.append({
                        'position_percentage': position_percentage,
                        'audience_percentage': audience_percentage
                    })

            # Save to database
            self._save_audience_retention(video_id, retention_data)

            self._log_collection("collect_audience_retention", video_id, "success", len(retention_data))

            self.logger.info(f"Collected audience retention for video {video_id}: {len(retention_data)} data points")
            return retention_data

        except Exception as e:
            self._log_collection("collect_audience_retention", video_id, "error", 0, str(e))
            self.logger.error(f"Failed to collect audience retention for video {video_id}: {e}")
            return []

    async def collect_video_metadata(self, video_id: str) -> Optional[Dict[str, Any]]:
        """Collect video metadata from YouTube Data API"""
        try:
            if not self.youtube_client:
                raise ValueError("YouTube client not initialized")

            response = self.youtube_client.videos().list(
                part='snippet,statistics,contentDetails',
                id=video_id
            ).execute()

            if not response['items']:
                return None

            video_data = response['items'][0]
            snippet = video_data['snippet']
            statistics = video_data['statistics']
            content_details = video_data['contentDetails']

            # Parse duration
            duration = content_details.get('duration', '')
            duration_seconds = self._parse_youtube_duration(duration)

            metadata = {
                'video_id': video_id,
                'title': snippet.get('title', ''),
                'description': snippet.get('description', ''),
                'published_at': snippet.get('publishedAt', ''),
                'duration_seconds': duration_seconds,
                'thumbnail_url': snippet.get('thumbnails', {}).get('high', {}).get('url', ''),
                'tags': snippet.get('tags', []),
                'category_id': int(snippet.get('categoryId', 0)),
                'default_language': snippet.get('defaultLanguage', ''),
                'view_count': int(statistics.get('viewCount', 0)),
                'like_count': int(statistics.get('likeCount', 0)),
                'comment_count': int(statistics.get('commentCount', 0))
            }

            # Save to database
            self._save_video_metadata(metadata)

            self.logger.info(f"Collected metadata for video {video_id}")
            return metadata

        except Exception as e:
            self.logger.error(f"Failed to collect metadata for video {video_id}: {e}")
            return None

    async def get_video_performance(self, video_id: str) -> Optional[VideoPerformance]:
        """Get comprehensive performance data for a video"""
        try:
            # Check cache first
            if video_id in self.video_performance_cache:
                cached_time = self.video_performance_cache[video_id].get('cached_at')
                if cached_time and (datetime.now() - cached_time).seconds < 3600:  # 1 hour cache
                    return self.video_performance_cache[video_id]

            # Collect all data
            metadata = await self.collect_video_metadata(video_id)
            if not metadata:
                return None

            metrics = await self.collect_video_metrics(video_id)
            traffic_sources = await self.collect_traffic_sources(video_id)
            retention = await self.collect_audience_retention(video_id)

            # Aggregate metrics
            metrics_dict = {}
            for metric in metrics:
                if metric.metric_type not in metrics_dict:
                    metrics_dict[metric.metric_type] = 0
                metrics_dict[metric.metric_type] += metric.value

            # Create performance object
            performance = VideoPerformance(
                video_id=video_id,
                title=metadata['title'],
                published_at=datetime.fromisoformat(metadata['published_at'].replace('Z', '+00:00')),
                metrics=metrics_dict,
                demographics={},  # Can be expanded later
                traffic_sources=traffic_sources,
                audience_retention=retention,
                revenue_data={}  # Can be added with monetization API
            )

            # Cache the result
            self.video_performance_cache[video_id] = performance

            return performance

        except Exception as e:
            self.logger.error(f"Failed to get performance for video {video_id}: {e}")
            return None

    def get_channel_metrics(self, days: int = 30) -> Dict[str, Any]:
        """Get channel-level metrics from database"""
        try:
            cutoff_date = datetime.now() - timedelta(days=days)

            with sqlite3.connect(self.db_path) as conn:
                # Get total views
                cursor = conn.execute("""
                    SELECT SUM(CAST(value AS INTEGER)) as total_views
                    FROM analytics_metrics
                    WHERE metric_type = 'views' AND date >= ?
                """, (cutoff_date.strftime('%Y-%m-%d'),))
                total_views = cursor.fetchone()[0] or 0

                # Get watch time
                cursor = conn.execute("""
                    SELECT SUM(CAST(value AS REAL)) as total_watch_time
                    FROM analytics_metrics
                    WHERE metric_type = 'watch_time_minutes' AND date >= ?
                """, (cutoff_date.strftime('%Y-%m-%d'),))
                total_watch_time = cursor.fetchone()[0] or 0

                # Get subscriber growth
                cursor = conn.execute("""
                    SELECT SUM(CAST(value AS INTEGER)) as total_subscribers_gained
                    FROM analytics_metrics
                    WHERE metric_type = 'subscribers_gained' AND date >= ?
                """, (cutoff_date.strftime('%Y-%m-%d'),))
                subscribers_gained = cursor.fetchone()[0] or 0

                # Get video count
                cursor = conn.execute("""
                    SELECT COUNT(DISTINCT video_id) as video_count
                    FROM analytics_metrics
                    WHERE date >= ?
                """, (cutoff_date.strftime('%Y-%m-%d'),))
                video_count = cursor.fetchone()[0] or 0

                return {
                    'period_days': days,
                    'total_views': total_views,
                    'total_watch_time_minutes': total_watch_time,
                    'subscribers_gained': subscribers_gained,
                    'video_count': video_count,
                    'avg_views_per_video': total_views / video_count if video_count > 0 else 0,
                    'avg_watch_time_per_video': total_watch_time / video_count if video_count > 0 else 0
                }

        except Exception as e:
            self.logger.error(f"Failed to get channel metrics: {e}")
            return {'error': str(e)}

    def get_top_performing_videos(self, metric: MetricType = MetricType.VIEWS,
                                days: int = 30, limit: int = 10) -> List[Dict[str, Any]]:
        """Get top performing videos by metric"""
        try:
            cutoff_date = datetime.now() - timedelta(days=days)

            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute("""
                    SELECT v.video_id, v.title, SUM(am.value) as total_value,
                           COUNT(*) as data_points
                    FROM analytics_metrics am
                    JOIN videos v ON am.video_id = v.video_id
                    WHERE am.metric_type = ? AND am.date >= ?
                    GROUP BY v.video_id, v.title
                    ORDER BY total_value DESC
                    LIMIT ?
                """, (metric.value, cutoff_date.strftime('%Y-%m-%d'), limit))

                results = []
                for row in cursor.fetchall():
                    results.append({
                        'video_id': row[0],
                        'title': row[1],
                        'total_value': float(row[2]),
                        'data_points': row[3]
                    })

                return results

        except Exception as e:
            self.logger.error(f"Failed to get top performing videos: {e}")
            return []

    async def _collection_loop(self):
        """Background collection loop"""
        while self.running and self.collection_enabled:
            try:
                # Get list of videos to update
                videos_to_update = self._get_videos_to_update()

                for video_id in videos_to_update:
                    await self.collect_video_metrics(video_id)
                    await asyncio.sleep(5)  # Rate limiting

                self.last_collection_time = datetime.now()

                # Wait for next collection
                await asyncio.sleep(self.collection_interval)

            except Exception as e:
                self.logger.error(f"Error in collection loop: {e}")
                await asyncio.sleep(60)

    def _get_videos_to_update(self) -> List[str]:
        """Get list of videos that need updating"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                # Get videos that haven't been updated in the last hour
                cursor = conn.execute("""
                    SELECT DISTINCT video_id
                    FROM analytics_metrics
                    WHERE collected_at < datetime('now', '-1 hour')
                    ORDER BY collected_at ASC
                    LIMIT 50
                """)

                return [row[0] for row in cursor.fetchall()]

        except Exception as e:
            self.logger.error(f"Failed to get videos to update: {e}")
            return []

    def _save_metrics(self, metrics: List[AnalyticsMetric]):
        """Save metrics to database"""
        with sqlite3.connect(self.db_path) as conn:
            for metric in metrics:
                conn.execute("""
                    INSERT INTO analytics_metrics
                    (video_id, metric_type, value, dimension, dimension_value, date)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    metric.video_id,
                    metric.metric_type.value,
                    metric.value,
                    metric.dimension.value if metric.dimension else None,
                    metric.dimension_value,
                    metric.date.strftime('%Y-%m-%d') if metric.date else None
                ))
            conn.commit()

    def _save_video_metadata(self, metadata: Dict[str, Any]):
        """Save video metadata to database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO videos
                (video_id, title, description, published_at, duration_seconds,
                 thumbnail_url, tags, category_id, default_language)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                metadata['video_id'],
                metadata['title'],
                metadata['description'],
                metadata['published_at'],
                metadata['duration_seconds'],
                metadata['thumbnail_url'],
                json.dumps(metadata['tags']),
                metadata['category_id'],
                metadata['default_language']
            ))
            conn.commit()

    def _save_traffic_sources(self, video_id: str, traffic_sources: Dict[str, float]):
        """Save traffic sources to database"""
        with sqlite3.connect(self.db_path) as conn:
            # Delete existing data for this video
            conn.execute("DELETE FROM traffic_sources WHERE video_id = ?", (video_id,))

            # Insert new data
            total_views = sum(traffic_sources.values())
            for source, views in traffic_sources.items():
                percentage = (views / total_views * 100) if total_views > 0 else 0
                conn.execute("""
                    INSERT INTO traffic_sources
                    (video_id, source_type, views, percentage)
                    VALUES (?, ?, ?, ?)
                """, (video_id, source, int(views), percentage))

            conn.commit()

    def _save_audience_retention(self, video_id: str, retention_data: List[Dict[str, Any]]):
        """Save audience retention data to database"""
        with sqlite3.connect(self.db_path) as conn:
            # Delete existing data for this video
            conn.execute("DELETE FROM audience_retention WHERE video_id = ?", (video_id,))

            # Insert new data
            for data_point in retention_data:
                position_seconds = int(data_point['position_percentage'] * 0.01 * 300)  # Assume 5 min video
                conn.execute("""
                    INSERT INTO audience_retention
                    (video_id, position_seconds, audience_percentage)
                    VALUES (?, ?, ?)
                """, (video_id, position_seconds, data_point['audience_percentage']))

            conn.commit()

    def _log_collection(self, operation: str, video_id: str, status: str,
                       metrics_count: int, error_message: str = None):
        """Log collection operation"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO collection_log
                (operation, video_id, status, metrics_count, error_message)
                VALUES (?, ?, ?, ?, ?)
            """, (operation, video_id, status, metrics_count, error_message))
            conn.commit()

    def _parse_youtube_duration(self, duration: str) -> int:
        """Parse YouTube duration format (PT4M13S) to seconds"""
        import re
        pattern = r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?'
        match = re.match(pattern, duration)
        if not match:
            return 0

        hours = int(match.group(1) or 0)
        minutes = int(match.group(2) or 0)
        seconds = int(match.group(3) or 0)

        return hours * 3600 + minutes * 60 + seconds

    def add_data_callback(self, callback: Callable):
        """Add callback for new data collection"""
        self.data_callbacks.append(callback)

    async def notify_data_callbacks(self, data_type: str, data: Any):
        """Notify all data callbacks"""
        for callback in self.data_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(data_type, data)
                else:
                    callback(data_type, data)
            except Exception as e:
                self.logger.error(f"Error in data callback: {e}")

    def export_analytics_data(self, file_path: str, days: int = 30) -> bool:
        """Export analytics data to JSON file"""
        try:
            cutoff_date = datetime.now() - timedelta(days=days)

            with sqlite3.connect(self.db_path) as conn:
                # Get metrics
                cursor = conn.execute("""
                    SELECT am.*, v.title
                    FROM analytics_metrics am
                    JOIN videos v ON am.video_id = v.video_id
                    WHERE am.date >= ?
                    ORDER BY am.date DESC
                """, (cutoff_date.strftime('%Y-%m-%d'),))

                metrics = []
                for row in cursor.fetchall():
                    metrics.append({
                        'video_id': row[1],
                        'title': row[-1],
                        'metric_type': row[2],
                        'value': row[3],
                        'dimension': row[4],
                        'dimension_value': row[5],
                        'date': row[6],
                        'collected_at': row[7]
                    })

            export_data = {
                'export_date': datetime.now().isoformat(),
                'period_days': days,
                'channel_metrics': self.get_channel_metrics(days),
                'top_videos': self.get_top_performing_videos(MetricType.VIEWS, days, 20),
                'metrics': metrics
            }

            with open(file_path, 'w') as f:
                json.dump(export_data, f, indent=2, default=str)

            self.logger.info(f"Exported analytics data to {file_path}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to export analytics data: {e}")
            return False

# Example usage
if __name__ == "__main__":
    async def main():
        # Create analytics collector
        collector = YouTubeAnalyticsCollector()

        # Start collection (this will prompt for OAuth authentication)
        if await collector.start_collection():
            print("Analytics collection started")

            # Collect data for a specific video (you'll need a real video ID)
            video_id = "your-video-id-here"
            performance = await collector.get_video_performance(video_id)
            if performance:
                print(f"Video Performance: {performance.title}")
                print(f"Views: {performance.metrics.get(MetricType.VIEWS, 0)}")

            # Get channel metrics
            channel_metrics = collector.get_channel_metrics(days=7)
            print(f"Channel Metrics (7 days): {json.dumps(channel_metrics, indent=2)}")

            # Get top videos
            top_videos = collector.get_top_performing_videos(MetricType.VIEWS, days=30, limit=5)
            print(f"Top Videos: {json.dumps(top_videos, indent=2)}")

            # Run for a bit to allow data collection
            await asyncio.sleep(60)

            await collector.stop_collection()
        else:
            print("Failed to start analytics collection")

    asyncio.run(main())