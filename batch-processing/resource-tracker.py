#!/usr/bin/env python3
"""
Resource Tracker for YouTube Video Generator
Monitors system resources, API usage, and performance metrics
"""

import asyncio
import json
import logging
import sqlite3
import time
import threading
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Any, Callable
import psutil
import GPUtil
from collections import defaultdict

class ResourceType(Enum):
    CPU = "cpu"
    MEMORY = "memory"
    DISK = "disk"
    GPU = "gpu"
    NETWORK = "network"
    API_QUOTA = "api_quota"

class AlertLevel(Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"

@dataclass
class ResourceMetric:
    resource_type: ResourceType
    name: str
    value: float
    unit: str
    threshold_warning: float
    threshold_critical: float
    timestamp: datetime

@dataclass
class APIUsage:
    service: str
    endpoint: str
    usage_count: int
    quota_limit: int
    reset_time: datetime
    cost_cents: float

@dataclass
class PerformanceMetric:
    job_id: str
    metric_name: str
    value: float
    unit: str
    timestamp: datetime

class ResourceTracker:
    """
    Tracks system resources, API usage, and performance metrics
    Provides alerts and recommendations for optimization
    """

    def __init__(self, config_path: str = None):
        self.config_path = config_path or str(Path(__file__).parent.parent / ".env")
        self.db_path = Path(__file__).parent.parent / "data" / "resource_tracker.db"

        # Resource tracking state
        self.monitoring = False
        self.monitoring_interval = 30  # seconds
        self.metrics_history: Dict[str, List[ResourceMetric]] = defaultdict(list)
        self.api_usage: Dict[str, APIUsage] = {}

        # Alert system
        self.alerts: List[Dict[str, Any]] = []
        self.alert_callbacks: List[Callable] = []

        # Performance tracking
        self.job_metrics: Dict[str, List[PerformanceMetric]] = defaultdict(list)

        # Threads
        self.monitoring_thread = None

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
        """Initialize database for resource tracking"""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        with sqlite3.connect(self.db_path) as conn:
            # Resource metrics table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS resource_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    resource_type TEXT NOT NULL,
                    name TEXT NOT NULL,
                    value REAL NOT NULL,
                    unit TEXT NOT NULL,
                    threshold_warning REAL,
                    threshold_critical REAL,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # API usage table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS api_usage (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    service TEXT NOT NULL,
                    endpoint TEXT NOT NULL,
                    usage_count INTEGER DEFAULT 0,
                    quota_limit INTEGER,
                    reset_time TIMESTAMP,
                    cost_cents REAL DEFAULT 0.0,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Performance metrics table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS performance_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    job_id TEXT NOT NULL,
                    metric_name TEXT NOT NULL,
                    value REAL NOT NULL,
                    unit TEXT NOT NULL,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Alerts table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    alert_level TEXT NOT NULL,
                    message TEXT NOT NULL,
                    resource_type TEXT,
                    current_value REAL,
                    threshold_value REAL,
                    resolved BOOLEAN DEFAULT FALSE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    resolved_at TIMESTAMP
                )
            """)

            conn.commit()

    def _load_config(self):
        """Load configuration from environment"""
        # Resource thresholds
        self.cpu_threshold_warning = 75.0
        self.cpu_threshold_critical = 90.0
        self.memory_threshold_warning = 80.0
        self.memory_threshold_critical = 95.0
        self.disk_threshold_warning = 85.0
        self.disk_threshold_critical = 95.0

        # API quotas (example values)
        self.api_quotas = {
            "claude": 1000,  # requests per hour
            "elevenlabs": 500,  # requests per hour
            "youtube": 10000,  # units per day
            "google_sheets": 100,  # requests per minute
        }

    def start_monitoring(self, interval: int = 30):
        """Start resource monitoring"""
        self.monitoring = True
        self.monitoring_interval = interval

        self.monitoring_thread = threading.Thread(
            target=self._monitoring_loop,
            daemon=True
        )
        self.monitoring_thread.start()

        self.logger.info(f"Started resource monitoring with {interval}s interval")

    def stop_monitoring(self):
        """Stop resource monitoring"""
        self.monitoring = False
        if self.monitoring_thread:
            self.monitoring_thread.join(timeout=10)

        self.logger.info("Stopped resource monitoring")

    def _monitoring_loop(self):
        """Main monitoring loop"""
        while self.monitoring:
            try:
                # Collect system metrics
                self._collect_system_metrics()

                # Check for alerts
                self._check_alerts()

                # Clean old data
                self._cleanup_old_data()

                time.sleep(self.monitoring_interval)

            except Exception as e:
                self.logger.error(f"Error in monitoring loop: {e}")
                time.sleep(60)

    def _collect_system_metrics(self):
        """Collect system resource metrics"""
        timestamp = datetime.now()

        # CPU metrics
        cpu_percent = psutil.cpu_percent(interval=1)
        self._save_metric(ResourceType.CPU, "cpu_usage", cpu_percent, "%",
                         self.cpu_threshold_warning, self.cpu_threshold_critical, timestamp)

        # Memory metrics
        memory = psutil.virtual_memory()
        self._save_metric(ResourceType.MEMORY, "memory_usage", memory.percent, "%",
                         self.memory_threshold_warning, self.memory_threshold_critical, timestamp)
        self._save_metric(ResourceType.MEMORY, "memory_available_gb", memory.available / (1024**3), "GB",
                         0, 0, timestamp)

        # Disk metrics
        disk = psutil.disk_usage('/')
        disk_usage_percent = (disk.used / disk.total) * 100
        self._save_metric(ResourceType.DISK, "disk_usage", disk_usage_percent, "%",
                         self.disk_threshold_warning, self.disk_threshold_critical, timestamp)

        # GPU metrics (if available)
        try:
            gpus = GPUtil.getGPUs()
            for i, gpu in enumerate(gpus):
                self._save_metric(ResourceType.GPU, f"gpu_{i}_usage", gpu.load * 100, "%",
                                 80.0, 95.0, timestamp)
                self._save_metric(ResourceType.GPU, f"gpu_{i}_memory", gpu.memoryUtil * 100, "%",
                                 80.0, 95.0, timestamp)
        except Exception:
            pass  # GPU monitoring not available

        # Network metrics
        network = psutil.net_io_counters()
        self._save_metric(ResourceType.NETWORK, "bytes_sent", network.bytes_sent, "bytes",
                         0, 0, timestamp)
        self._save_metric(ResourceType.NETWORK, "bytes_recv", network.bytes_recv, "bytes",
                         0, 0, timestamp)

    def _save_metric(self, resource_type: ResourceType, name: str, value: float,
                    unit: str, threshold_warning: float, threshold_critical: float,
                    timestamp: datetime):
        """Save a metric to database and memory"""
        metric = ResourceMetric(
            resource_type=resource_type,
            name=name,
            value=value,
            unit=unit,
            threshold_warning=threshold_warning,
            threshold_critical=threshold_critical,
            timestamp=timestamp
        )

        # Save to memory (keep last 1000 metrics per type)
        key = f"{resource_type.value}_{name}"
        self.metrics_history[key].append(metric)
        if len(self.metrics_history[key]) > 1000:
            self.metrics_history[key] = self.metrics_history[key][-1000:]

        # Save to database
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO resource_metrics
                (resource_type, name, value, unit, threshold_warning, threshold_critical, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                resource_type.value,
                name,
                value,
                unit,
                threshold_warning,
                threshold_critical,
                timestamp.isoformat()
            ))
            conn.commit()

    def track_api_usage(self, service: str, endpoint: str, cost_cents: float = 0.0):
        """Track API usage"""
        current_time = datetime.now()
        key = f"{service}_{endpoint}"

        if key not in self.api_usage:
            self.api_usage[key] = APIUsage(
                service=service,
                endpoint=endpoint,
                usage_count=0,
                quota_limit=self.api_quotas.get(service, 1000),
                reset_time=current_time + timedelta(hours=1),
                cost_cents=0.0
            )

        usage = self.api_usage[key]
        usage.usage_count += 1
        usage.cost_cents += cost_cents

        # Reset quota if time passed
        if current_time > usage.reset_time:
            usage.usage_count = 1
            usage.reset_time = current_time + timedelta(hours=1)

        # Save to database
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO api_usage
                (service, endpoint, usage_count, quota_limit, reset_time, cost_cents)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                service,
                endpoint,
                usage.usage_count,
                usage.quota_limit,
                usage.reset_time.isoformat(),
                usage.cost_cents
            ))
            conn.commit()

        # Check quota limits
        usage_percentage = (usage.usage_count / usage.quota_limit) * 100
        if usage_percentage > 90:
            self._create_alert(
                AlertLevel.CRITICAL,
                f"API quota nearly exceeded for {service}/{endpoint}",
                ResourceType.API_QUOTA,
                usage_percentage,
                90.0
            )
        elif usage_percentage > 75:
            self._create_alert(
                AlertLevel.WARNING,
                f"API quota running low for {service}/{endpoint}",
                ResourceType.API_QUOTA,
                usage_percentage,
                75.0
            )

    def track_job_performance(self, job_id: str, metric_name: str, value: float, unit: str):
        """Track job performance metrics"""
        metric = PerformanceMetric(
            job_id=job_id,
            metric_name=metric_name,
            value=value,
            unit=unit,
            timestamp=datetime.now()
        )

        # Save to memory
        self.job_metrics[job_id].append(metric)

        # Save to database
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO performance_metrics (job_id, metric_name, value, unit, timestamp)
                VALUES (?, ?, ?, ?, ?)
            """, (
                job_id,
                metric_name,
                value,
                unit,
                metric.timestamp.isoformat()
            ))
            conn.commit()

    def _check_alerts(self):
        """Check metrics against thresholds and create alerts"""
        current_time = datetime.now()

        for metrics in self.metrics_history.values():
            if not metrics:
                continue

            latest_metric = metrics[-1]

            # Check critical threshold
            if latest_metric.threshold_critical > 0 and latest_metric.value >= latest_metric.threshold_critical:
                self._create_alert(
                    AlertLevel.CRITICAL,
                    f"Critical: {latest_metric.name} is {latest_metric.value}{latest_metric.unit}",
                    latest_metric.resource_type,
                    latest_metric.value,
                    latest_metric.threshold_critical
                )

            # Check warning threshold
            elif latest_metric.threshold_warning > 0 and latest_metric.value >= latest_metric.threshold_warning:
                self._create_alert(
                    AlertLevel.WARNING,
                    f"Warning: {latest_metric.name} is {latest_metric.value}{latest_metric.unit}",
                    latest_metric.resource_type,
                    latest_metric.value,
                    latest_metric.threshold_warning
                )

    def _create_alert(self, level: AlertLevel, message: str,
                     resource_type: Optional[ResourceType] = None,
                     current_value: Optional[float] = None,
                     threshold_value: Optional[float] = None):
        """Create an alert"""
        alert = {
            "level": level.value,
            "message": message,
            "resource_type": resource_type.value if resource_type else None,
            "current_value": current_value,
            "threshold_value": threshold_value,
            "timestamp": datetime.now(),
            "resolved": False
        }

        self.alerts.append(alert)

        # Save to database
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO alerts
                (alert_level, message, resource_type, current_value, threshold_value)
                VALUES (?, ?, ?, ?, ?)
            """, (
                level.value,
                message,
                resource_type.value if resource_type else None,
                current_value,
                threshold_value
            ))
            conn.commit()

        # Trigger callbacks
        for callback in self.alert_callbacks:
            try:
                callback(alert)
            except Exception as e:
                self.logger.error(f"Error in alert callback: {e}")

        self.logger.warning(f"Alert created: {message}")

    def get_resource_status(self) -> Dict[str, Any]:
        """Get current resource status"""
        status = {
            "timestamp": datetime.now().isoformat(),
            "cpu": None,
            "memory": None,
            "disk": None,
            "gpu": [],
            "api_usage": {},
            "active_alerts": len([a for a in self.alerts if not a.get("resolved", False)])
        }

        # Get latest metrics for each resource
        for key, metrics in self.metrics_history.items():
            if not metrics:
                continue

            latest = metrics[-1]

            if latest.resource_type == ResourceType.CPU:
                status["cpu"] = {
                    "usage_percent": latest.value,
                    "status": self._get_status(latest)
                }
            elif latest.resource_type == ResourceType.MEMORY and "memory_usage" in key:
                status["memory"] = {
                    "usage_percent": latest.value,
                    "status": self._get_status(latest)
                }
            elif latest.resource_type == ResourceType.DISK:
                status["disk"] = {
                    "usage_percent": latest.value,
                    "status": self._get_status(latest)
                }
            elif latest.resource_type == ResourceType.GPU:
                gpu_id = key.split("_")[1] if "_" in key else "0"
                status["gpu"].append({
                    "id": gpu_id,
                    "usage_percent": latest.value,
                    "status": self._get_status(latest)
                })

        # Get API usage
        for key, usage in self.api_usage.items():
            status["api_usage"][key] = {
                "usage_count": usage.usage_count,
                "quota_limit": usage.quota_limit,
                "usage_percentage": (usage.usage_count / usage.quota_limit) * 100,
                "cost_cents": usage.cost_cents,
                "reset_time": usage.reset_time.isoformat()
            }

        return status

    def _get_status(self, metric: ResourceMetric) -> str:
        """Get status based on metric value"""
        if metric.threshold_critical > 0 and metric.value >= metric.threshold_critical:
            return "critical"
        elif metric.threshold_warning > 0 and metric.value >= metric.threshold_warning:
            return "warning"
        else:
            return "healthy"

    def get_job_performance(self, job_id: str) -> List[PerformanceMetric]:
        """Get performance metrics for a specific job"""
        return self.job_metrics.get(job_id, [])

    def get_alerts(self, resolved: Optional[bool] = None, limit: int = 50) -> List[Dict[str, Any]]:
        """Get alerts"""
        if resolved is None:
            return self.alerts[-limit:]
        else:
            return [a for a in self.alerts if a.get("resolved") == resolved][-limit:]

    def resolve_alert(self, alert_index: int) -> bool:
        """Resolve an alert"""
        if 0 <= alert_index < len(self.alerts):
            self.alerts[alert_index]["resolved"] = True
            self.alerts[alert_index]["resolved_at"] = datetime.now()

            # Update database
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    "UPDATE alerts SET resolved = TRUE, resolved_at = CURRENT_TIMESTAMP WHERE rowid = ?",
                    (alert_index + 1,)
                )
                conn.commit()

            return True
        return False

    def get_cost_analysis(self, days: int = 7) -> Dict[str, Any]:
        """Get cost analysis for the past N days"""
        cutoff_date = datetime.now() - timedelta(days=days)

        with sqlite3.connect(self.db_path) as conn:
            # Get API costs
            cursor = conn.execute("""
                SELECT service, SUM(cost_cents) as total_cost, COUNT(*) as usage_count
                FROM api_usage
                WHERE last_updated >= ?
                GROUP BY service
            """, (cutoff_date.isoformat(),))

            api_costs = {}
            total_api_cost = 0
            for row in cursor.fetchall():
                api_costs[row[0]] = {
                    "cost_cents": row[1],
                    "usage_count": row[2]
                }
                total_api_cost += row[1]

            # Get job count
            cursor = conn.execute("""
                SELECT COUNT(DISTINCT job_id)
                FROM performance_metrics
                WHERE timestamp >= ?
            """, (cutoff_date.isoformat(),))
            job_count = cursor.fetchone()[0]

            return {
                "period_days": days,
                "total_api_cost_cents": total_api_cost,
                "total_api_cost_dollars": total_api_cost / 100,
                "api_costs_by_service": api_costs,
                "total_jobs": job_count,
                "avg_cost_per_job": (total_api_cost / job_count) if job_count > 0 else 0,
                "daily_avg_cost": (total_api_cost / days) if days > 0 else 0
            }

    def get_recommendations(self) -> List[str]:
        """Get optimization recommendations"""
        recommendations = []

        # Resource recommendations
        status = self.get_resource_status()

        if status["cpu"] and status["cpu"]["status"] in ["warning", "critical"]:
            recommendations.append("Consider reducing concurrent video generation jobs or upgrading CPU")

        if status["memory"] and status["memory"]["status"] in ["warning", "critical"]:
            recommendations.append("Consider increasing RAM or optimizing memory usage in video processing")

        if status["disk"] and status["disk"]["status"] in ["warning", "critical"]:
            recommendations.append("Consider cleaning up old video files or expanding disk storage")

        # API cost recommendations
        cost_analysis = self.get_cost_analysis(days=7)
        if cost_analysis["daily_avg_cost"] > 500:  # $5 per day
            recommendations.append("Consider optimizing API usage to reduce daily costs below $5")

        # Alert recommendations
        unresolved_alerts = len([a for a in self.alerts if not a.get("resolved", False)])
        if unresolved_alerts > 5:
            recommendations.append("Multiple unresolved alerts - consider system maintenance")

        return recommendations

    def add_alert_callback(self, callback: Callable):
        """Add callback function for alerts"""
        self.alert_callbacks.append(callback)

    def _cleanup_old_data(self):
        """Clean up old data from database"""
        cutoff_date = datetime.now() - timedelta(days=30)

        with sqlite3.connect(self.db_path) as conn:
            # Clean old resource metrics
            conn.execute(
                "DELETE FROM resource_metrics WHERE timestamp < ?",
                (cutoff_date.isoformat(),)
            )

            # Clean old performance metrics
            conn.execute(
                "DELETE FROM performance_metrics WHERE timestamp < ?",
                (cutoff_date.isoformat(),)
            )

            # Clean old resolved alerts
            conn.execute(
                "DELETE FROM alerts WHERE resolved = TRUE AND created_at < ?",
                (cutoff_date.isoformat(),)
            )

            conn.commit()

    def export_metrics(self, file_path: str, days: int = 7) -> bool:
        """Export metrics to JSON file"""
        try:
            cutoff_date = datetime.now() - timedelta(days=days)

            with sqlite3.connect(self.db_path) as conn:
                # Get resource metrics
                cursor = conn.execute("""
                    SELECT * FROM resource_metrics
                    WHERE timestamp >= ?
                    ORDER BY timestamp
                """, (cutoff_date.isoformat(),))

                resource_metrics = []
                for row in cursor.fetchall():
                    resource_metrics.append({
                        "id": row[0],
                        "resource_type": row[1],
                        "name": row[2],
                        "value": row[3],
                        "unit": row[4],
                        "timestamp": row[7]
                    })

            export_data = {
                "export_date": datetime.now().isoformat(),
                "period_days": days,
                "resource_metrics": resource_metrics,
                "api_usage": {k: asdict(v) for k, v in self.api_usage.items()},
                "alerts": self.alerts[-100:]  # Last 100 alerts
            }

            with open(file_path, 'w') as f:
                json.dump(export_data, f, indent=2, default=str)

            self.logger.info(f"Exported metrics to {file_path}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to export metrics: {e}")
            return False

# Example usage
if __name__ == "__main__":
    def alert_callback(alert):
        print(f"ALERT: {alert['message']}")

    tracker = ResourceTracker()
    tracker.add_alert_callback(alert_callback)
    tracker.start_monitoring(interval=10)

    # Simulate API usage
    tracker.track_api_usage("claude", "generate", 25.0)
    tracker.track_api_usage("elevenlabs", "synthesize", 15.0)

    # Simulate job performance tracking
    tracker.track_job_performance("job-123", "processing_time", 120.5, "seconds")
    tracker.track_job_performance("job-123", "video_quality", 95.2, "score")

    # Get status
    status = tracker.get_resource_status()
    print(f"Resource Status: {json.dumps(status, indent=2)}")

    # Get cost analysis
    cost_analysis = tracker.get_cost_analysis(days=7)
    print(f"Cost Analysis: {json.dumps(cost_analysis, indent=2)}")

    # Get recommendations
    recommendations = tracker.get_recommendations()
    print(f"Recommendations: {recommendations}")

    # Run for 30 seconds
    time.sleep(30)
    tracker.stop_monitoring()