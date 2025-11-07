#!/usr/bin/env python3
"""
Content Calendar Integration for YouTube Video Generator
Phase 4: Google Calendar Integration and Content Scheduling
"""

import os
import json
import logging
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
from pathlib import Path
import pickle
from dataclasses import dataclass, asdict
import google.auth
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import pytz
from icalendar import Calendar, Event
from icalendar.parser import param_to_text
import recurring_ical_events
import holidays

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class ContentSchedule:
    """Content schedule item"""
    video_id: str
    title: str
    description: str
    scheduled_time: datetime
    duration: int  # minutes
    tags: List[str]
    status: str  # "scheduled", "published", "draft", "cancelled"
    calendar_event_id: str = ""
    priority: str = "medium"  # "low", "medium", "high"
    content_type: str = "video"  # "video", "short", "livestream"
    series: str = ""
    estimated_views: int = 0
    target_audience: str = ""
    notes: str = ""
    created_at: datetime = None
    updated_at: datetime = None

    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now(pytz.UTC)
        if self.updated_at is None:
            self.updated_at = datetime.now(pytz.UTC)

@dataclass
class ContentStrategy:
    """Content strategy configuration"""
    strategy_id: str
    name: str
    description: str
    content_pillars: List[str]  # Main content categories
    posting_frequency: Dict[str, int]  # e.g., {"video": 3, "short": 5} per week
    optimal_posting_times: List[str]  # e.g., ["10:00", "18:00"]
    content_series: List[Dict]
    seasonal_themes: List[Dict]
    target_metrics: Dict[str, Any]

class CalendarIntegration:
    """Advanced content calendar integration system"""

    def __init__(self, config_path: str = None):
        self.config = self._load_config(config_path)
        self.schedules = {}
        self.strategies = {}
        self.holidays_cache = {}
        self.calendar_service = None

        # Initialize directories
        self.base_dir = Path(__file__).parent.parent
        self.data_dir = self.base_dir / "data"
        self.cache_dir = self.base_dir / "cache"
        self.credentials_dir = self.base_dir / "credentials"

        self._ensure_directories()
        self._load_schedules()
        self._load_strategies()
        self._initialize_calendar()

    def _load_config(self, config_path: str) -> Dict:
        """Load calendar integration configuration"""
        default_config = {
            "google_calendar": {
                "scopes": [
                    "https://www.googleapis.com/auth/calendar",
                    "https://www.googleapis.com/auth/calendar.events"
                ],
                "credentials_file": "credentials.json",
                "token_file": "token.pickle",
                "calendar_id": "primary",
                "timezone": "UTC"
            },
            "content_planning": {
                "default_duration": 15,  # minutes per video
                "buffer_time": 30,  # minutes between recordings
                "max_daily_videos": 3,
                "working_hours": {
                    "start": "09:00",
                    "end": "18:00"
                },
                "working_days": [0, 1, 2, 3, 4],  # Monday to Friday
                "blackout_dates": [],  # Holidays, vacations, etc.
                "optimal_posting_times": {
                    "weekdays": ["10:00", "14:00", "18:00"],
                    "weekends": ["09:00", "15:00", "20:00"]
                }
            },
            "strategy_templates": {
                "consistent_creator": {
                    "posting_frequency": {"video": 3, "short": 7},
                    "content_pillars": ["educational", "entertainment", "community"],
                    "optimal_posting_times": ["10:00", "18:00"]
                },
                "viral_content": {
                    "posting_frequency": {"video": 5, "short": 14},
                    "content_pillars": ["trending", "controversial", "viral_challenges"],
                    "optimal_posting_times": ["12:00", "16:00", "20:00"]
                },
                "educational_channel": {
                    "posting_frequency": {"video": 2, "short": 3},
                    "content_pillars": ["tutorials", "explanations", "case_studies"],
                    "optimal_posting_times": ["09:00", "14:00"]
                }
            },
            "analytics": {
                "track_performance": True,
                "optimize_timing": True,
                "a_b_testing": True,
                "metrics_tracking": ["views", "engagement", "retention", "growth"]
            }
        }

        if config_path and os.path.exists(config_path):
            with open(config_path, 'r') as f:
                user_config = json.load(f)
                default_config.update(user_config)

        return default_config

    def _ensure_directories(self):
        """Ensure all required directories exist"""
        for directory in [self.data_dir, self.cache_dir, self.credentials_dir]:
            directory.mkdir(parents=True, exist_ok=True)

    def _load_schedules(self):
        """Load existing content schedules"""
        schedules_file = self.data_dir / "schedules.json"
        if schedules_file.exists():
            try:
                with open(schedules_file, 'r') as f:
                    schedules_data = json.load(f)
                    for schedule_id, schedule_data in schedules_data.items():
                        # Convert string dates back to datetime objects
                        schedule_data['scheduled_time'] = datetime.fromisoformat(schedule_data['scheduled_time'])
                        schedule_data['created_at'] = datetime.fromisoformat(schedule_data['created_at'])
                        schedule_data['updated_at'] = datetime.fromisoformat(schedule_data['updated_at'])
                        schedule = ContentSchedule(**schedule_data)
                        self.schedules[schedule_id] = schedule
                    logger.info(f"Loaded {len(self.schedules)} content schedules")
            except Exception as e:
                logger.error(f"Error loading schedules: {e}")

    def _load_strategies(self):
        """Load content strategies"""
        strategies_file = self.data_dir / "strategies.json"
        if strategies_file.exists():
            try:
                with open(strategies_file, 'r') as f:
                    strategies_data = json.load(f)
                    for strategy_id, strategy_data in strategies_data.items():
                        strategy = ContentStrategy(**strategy_data)
                        self.strategies[strategy_id] = strategy
                    logger.info(f"Loaded {len(self.strategies)} content strategies")
            except Exception as e:
                logger.error(f"Error loading strategies: {e}")

    def _initialize_calendar(self):
        """Initialize Google Calendar service"""
        try:
            credentials_path = self.credentials_dir / self.config["google_calendar"]["credentials_file"]
            token_path = self.credentials_dir / self.config["google_calendar"]["token_file"]

            creds = None
            if token_path.exists():
                with open(token_path, 'rb') as token:
                    creds = pickle.load(token)

            # If there are no (valid) credentials available, let the user log in
            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    creds.refresh(Request())
                else:
                    if credentials_path.exists():
                        flow = InstalledAppFlow.from_client_secrets_file(
                            str(credentials_path),
                            self.config["google_calendar"]["scopes"]
                        )
                        creds = flow.run_local_server(port=0)
                    else:
                        logger.warning("Google Calendar credentials not found. Calendar integration will be disabled.")
                        return

                # Save the credentials for the next run
                with open(token_path, 'wb') as token:
                    pickle.dump(creds, token)

            # Build calendar service
            self.calendar_service = build('calendar', 'v3', credentials=creds)
            logger.info("Google Calendar service initialized successfully")

        except Exception as e:
            logger.error(f"Error initializing calendar service: {e}")

    def schedule_content(self, video_id: str, title: str, description: str,
                        scheduled_time: datetime, duration: int = None,
                        tags: List[str] = None, **kwargs) -> str:
        """Schedule content for specific date and time"""

        try:
            # Validate scheduled time
            if not self._is_valid_scheduling_time(scheduled_time):
                raise ValueError(f"Scheduled time {scheduled_time} is not valid for content creation")

            # Use default duration if not provided
            if duration is None:
                duration = self.config["content_planning"]["default_duration"]

            # Create schedule item
            schedule_id = f"schedule_{int(datetime.now().timestamp())}"
            schedule = ContentSchedule(
                video_id=video_id,
                title=title,
                description=description,
                scheduled_time=scheduled_time,
                duration=duration,
                tags=tags or [],
                **kwargs
            )

            # Add to schedules
            self.schedules[schedule_id] = schedule

            # Create calendar event if service is available
            if self.calendar_service:
                calendar_event_id = self._create_calendar_event(schedule)
                schedule.calendar_event_id = calendar_event_id

            # Save schedules
            self._save_schedules()

            logger.info(f"Scheduled content '{title}' for {scheduled_time}")
            return schedule_id

        except Exception as e:
            logger.error(f"Error scheduling content: {e}")
            raise

    def _is_valid_scheduling_time(self, scheduled_time: datetime) -> bool:
        """Check if scheduled time is valid for content creation"""
        config = self.config["content_planning"]
        timezone = pytz.timezone(config.get("timezone", "UTC"))

        # Convert to configured timezone
        if scheduled_time.tzinfo is None:
            scheduled_time = timezone.localize(scheduled_time)
        else:
            scheduled_time = scheduled_time.astimezone(timezone)

        # Check if it's a working day
        if scheduled_time.weekday() not in config["working_days"]:
            return False

        # Check working hours
        start_time = datetime.strptime(config["working_hours"]["start"], "%H:%M").time()
        end_time = datetime.strptime(config["working_hours"]["end"], "%H:%M").time()
        current_time = scheduled_time.time()

        if current_time < start_time or current_time > end_time:
            return False

        # Check if it's not a blackout date
        date_str = scheduled_time.strftime("%Y-%m-%d")
        if date_str in config["blackout_dates"]:
            return False

        # Check if too many videos are already scheduled for that day
        daily_count = sum(
            1 for schedule in self.schedules.values()
            if schedule.scheduled_time.date() == scheduled_time.date()
            and schedule.status != "cancelled"
        )
        if daily_count >= config["max_daily_videos"]:
            return False

        return True

    def _create_calendar_event(self, schedule: ContentSchedule) -> str:
        """Create calendar event for scheduled content"""

        try:
            # Calculate event end time
            end_time = schedule.scheduled_time + timedelta(minutes=schedule.duration)

            # Create event body
            event_body = {
                'summary': f'🎥 YouTube: {schedule.title}',
                'description': f'{schedule.description}\n\nVideo ID: {schedule.video_id}\nTags: {", ".join(schedule.tags)}',
                'start': {
                    'dateTime': schedule.scheduled_time.isoformat(),
                    'timeZone': self.config["google_calendar"]["timezone"],
                },
                'end': {
                    'dateTime': end_time.isoformat(),
                    'timeZone': self.config["google_calendar"]["timezone"],
                },
                'reminders': {
                    'useDefault': False,
                    'overrides': [
                        {'method': 'email', 'minutes': 60},
                        {'method': 'popup', 'minutes': 30},
                    ],
                },
                'colorId': '2'  # Green color for content creation
            }

            # Add extended properties for tracking
            event_body['extendedProperties'] = {
                'private': {
                    'video_id': schedule.video_id,
                    'schedule_id': schedule.id if hasattr(schedule, 'id') else '',
                    'content_type': schedule.content_type,
                    'priority': schedule.priority
                }
            }

            # Create event
            event = self.calendar_service.events().insert(
                calendarId=self.config["google_calendar"]["calendar_id"],
                body=event_body
            ).execute()

            logger.info(f"Created calendar event: {event.get('htmlLink')}")
            return event['id']

        except Exception as e:
            logger.error(f"Error creating calendar event: {e}")
            return ""

    def get_scheduled_content(self, start_date: datetime = None,
                            end_date: datetime = None,
                            status: str = None) -> List[ContentSchedule]:
        """Get scheduled content within date range"""

        if start_date is None:
            start_date = datetime.now(pytz.UTC)
        if end_date is None:
            end_date = start_date + timedelta(days=30)

        schedules = []
        for schedule in self.schedules.values():
            # Filter by date range
            if start_date <= schedule.scheduled_time <= end_date:
                # Filter by status if specified
                if status is None or schedule.status == status:
                    schedules.append(schedule)

        return sorted(schedules, key=lambda s: s.scheduled_time)

    def update_schedule_status(self, schedule_id: str, status: str) -> bool:
        """Update schedule status"""

        if schedule_id not in self.schedules:
            logger.error(f"Schedule {schedule_id} not found")
            return False

        schedule = self.schedules[schedule_id]
        old_status = schedule.status
        schedule.status = status
        schedule.updated_at = datetime.now(pytz.UTC)

        # Update calendar event if exists
        if schedule.calendar_event_id and self.calendar_service:
            try:
                event = self.calendar_service.events().get(
                    calendarId=self.config["google_calendar"]["calendar_id"],
                    eventId=schedule.calendar_event_id
                ).execute()

                # Update event summary based on status
                status_emoji = {
                    "scheduled": "📅",
                    "published": "✅",
                    "draft": "📝",
                    "cancelled": "❌"
                }

                event['summary'] = f'{status_emoji.get(status, "📅")} YouTube: {schedule.title}'
                event['extendedProperties']['private']['status'] = status

                self.calendar_service.events().update(
                    calendarId=self.config["google_calendar"]["calendar_id"],
                    eventId=schedule.calendar_event_id,
                    body=event
                ).execute()

                logger.info(f"Updated calendar event for schedule {schedule_id}")
            except Exception as e:
                logger.error(f"Error updating calendar event: {e}")

        # Save schedules
        self._save_schedules()

        logger.info(f"Updated schedule {schedule_id} status from {old_status} to {status}")
        return True

    def generate_content_calendar(self, strategy_id: str, start_date: datetime,
                                duration_days: int = 30) -> List[Dict]:
        """Generate content calendar based on strategy"""

        if strategy_id not in self.strategies:
            raise ValueError(f"Strategy {strategy_id} not found")

        strategy = self.strategies[strategy_id]
        calendar = []

        try:
            current_date = start_date.date()
            end_date = current_date + timedelta(days=duration_days)

            while current_date <= end_date:
                # Skip if it's not a working day
                if current_date.weekday() not in self.config["content_planning"]["working_days"]:
                    current_date += timedelta(days=1)
                    continue

                # Check if it's a blackout date
                date_str = current_date.strftime("%Y-%m-%d")
                if date_str in self.config["content_planning"]["blackout_dates"]:
                    current_date += timedelta(days=1)
                    continue

                # Determine optimal posting times
                is_weekend = current_date.weekday() >= 5
                posting_times = (strategy.optimal_posting_times if hasattr(strategy, 'optimal_posting_times')
                               else self.config["content_planning"]["optimal_posting_times"]["weekends" if is_weekend else "weekdays"])

                # Generate content items for each posting time
                for time_str in posting_times:
                    # Check if time slot is available
                    scheduled_time = datetime.strptime(f"{current_date} {time_str}", "%Y-%m-%d %H:%M")
                    scheduled_time = pytz.UTC.localize(scheduled_time)

                    if self._is_time_slot_available(scheduled_time):
                        # Select content pillar
                        content_pillar = self._select_content_pillar(strategy, current_date)

                        # Generate content idea
                        content_idea = self._generate_content_idea(content_pillar, current_date, strategy)

                        calendar.append({
                            "date": current_date.isoformat(),
                            "time": time_str,
                            "content_pillar": content_pillar,
                            "title_idea": content_idea["title"],
                            "description_idea": content_idea["description"],
                            "content_type": content_idea.get("content_type", "video"),
                            "estimated_duration": content_idea.get("duration", 15),
                            "tags": content_idea.get("tags", []),
                            "priority": content_idea.get("priority", "medium")
                        })

                current_date += timedelta(days=1)

            logger.info(f"Generated content calendar with {len(calendar)} items")
            return calendar

        except Exception as e:
            logger.error(f"Error generating content calendar: {e}")
            raise

    def _is_time_slot_available(self, scheduled_time: datetime) -> bool:
        """Check if time slot is available for scheduling"""
        # Check if there's already content scheduled at that time
        for schedule in self.schedules.values():
            time_diff = abs((schedule.scheduled_time - scheduled_time).total_seconds())
            if time_diff < 3600:  # Within 1 hour
                return False
        return True

    def _select_content_pillar(self, strategy: ContentStrategy, date: datetime) -> str:
        """Select content pillar based on strategy and date"""
        import random

        # For now, select randomly from content pillars
        # In a more sophisticated implementation, this would consider:
        # - Performance data of each pillar
        # - Seasonal trends
        # - Audience engagement patterns
        return random.choice(strategy.content_pillars)

    def _generate_content_idea(self, pillar: str, date: datetime, strategy: ContentStrategy) -> Dict:
        """Generate content idea based on pillar and date"""

        # Content idea templates for different pillars
        idea_templates = {
            "educational": {
                "title": f"{pillar.title()}: Understanding {self._get_trending_topic()}",
                "description": f"In-depth exploration of {pillar} concepts and applications.",
                "content_type": "video",
                "duration": 20,
                "tags": [pillar, "educational", "tutorial"],
                "priority": "high"
            },
            "entertainment": {
                "title": f"Top 5 {self._get_trending_topic()} Moments",
                "description": f"Entertaining compilation of the best {pillar} content.",
                "content_type": "video",
                "duration": 15,
                "tags": [pillar, "entertainment", "compilation"],
                "priority": "medium"
            },
            "community": {
                "title": f"Community Spotlight: {pillar} Discussion",
                "description": f"Engaging with our community about {pillar} topics.",
                "content_type": "video",
                "duration": 25,
                "tags": [pillar, "community", "discussion"],
                "priority": "high"
            },
            "trending": {
                "title": f"Reacting to Latest {self._get_trending_topic()} Trends",
                "description": f"Hot takes and reactions to current {pillar} trends.",
                "content_type": "short",
                "duration": 8,
                "tags": [pillar, "trending", "reaction"],
                "priority": "high"
            },
            "tutorial": {
                "title": f"How to {self._get_trending_topic()}: Complete Guide",
                "description": f"Step-by-step tutorial on {pillar} techniques.",
                "content_type": "video",
                "duration": 30,
                "tags": [pillar, "tutorial", "howto"],
                "priority": "medium"
            }
        }

        return idea_templates.get(pillar, idea_templates["educational"])

    def _get_trending_topic(self) -> str:
        """Get a trending topic (mock implementation)"""
        # In real implementation, this would integrate with YouTube Trends, Google Trends, etc.
        trending_topics = [
            "AI Technology", "Content Creation", "Digital Marketing", "Social Media",
            "Video Production", "Online Business", "Personal Development", "Technology"
        ]
        import random
        return random.choice(trending_topics)

    def sync_with_calendar(self) -> Dict[str, Any]:
        """Sync schedules with Google Calendar"""

        if not self.calendar_service:
            return {"status": "error", "message": "Calendar service not initialized"}

        try:
            sync_stats = {
                "created": 0,
                "updated": 0,
                "deleted": 0,
                "errors": 0
            }

            # Get all calendar events
            events_result = self.calendar_service.events().list(
                calendarId=self.config["google_calendar"]["calendar_id"],
                timeMin=datetime.now(pytz.UTC).isoformat(),
                singleEvents=True,
                orderBy='startTime'
            ).execute()

            events = events_result.get('items', [])

            # Sync events with schedules
            for event in events:
                video_id = event.get('extendedProperties', {}).get('private', {}).get('video_id', '')
                if video_id:
                    # Find corresponding schedule
                    schedule = next((s for s in self.schedules.values() if s.video_id == video_id), None)
                    if schedule:
                        if schedule.calendar_event_id != event['id']:
                            # Update schedule with event ID
                            schedule.calendar_event_id = event['id']
                            sync_stats["updated"] += 1

            # Create calendar events for schedules without them
            for schedule in self.schedules.values():
                if not schedule.calendar_event_id and schedule.status == "scheduled":
                    event_id = self._create_calendar_event(schedule)
                    if event_id:
                        schedule.calendar_event_id = event_id
                        sync_stats["created"] += 1

            # Save updated schedules
            self._save_schedules()

            logger.info(f"Calendar sync completed: {sync_stats}")
            return {"status": "success", "stats": sync_stats}

        except Exception as e:
            logger.error(f"Error syncing with calendar: {e}")
            return {"status": "error", "message": str(e)}

    def _save_schedules(self):
        """Save schedules to file"""
        schedules_file = self.data_dir / "schedules.json"
        try:
            schedules_data = {}
            for schedule_id, schedule in self.schedules.items():
                schedule_dict = asdict(schedule)
                # Convert datetime objects to ISO strings
                schedule_dict['scheduled_time'] = schedule.scheduled_time.isoformat()
                schedule_dict['created_at'] = schedule.created_at.isoformat()
                schedule_dict['updated_at'] = schedule.updated_at.isoformat()
                schedules_data[schedule_id] = schedule_dict

            with open(schedules_file, 'w') as f:
                json.dump(schedules_data, f, indent=2, default=str)

        except Exception as e:
            logger.error(f"Error saving schedules: {e}")

    def _save_strategies(self):
        """Save strategies to file"""
        strategies_file = self.data_dir / "strategies.json"
        try:
            strategies_data = {}
            for strategy_id, strategy in self.strategies.items():
                strategies_data[strategy_id] = asdict(strategy)

            with open(strategies_file, 'w') as f:
                json.dump(strategies_data, f, indent=2)

        except Exception as e:
            logger.error(f"Error saving strategies: {e}")

    def get_analytics_insights(self, start_date: datetime = None,
                             end_date: datetime = None) -> Dict[str, Any]:
        """Get analytics insights for scheduled content"""

        if start_date is None:
            start_date = datetime.now(pytz.UTC) - timedelta(days=30)
        if end_date is None:
            end_date = datetime.now(pytz.UTC)

        schedules = self.get_scheduled_content(start_date, end_date)

        insights = {
            "total_scheduled": len(schedules),
            "by_status": {},
            "by_content_type": {},
            "by_priority": {},
            "posting_patterns": {},
            "completion_rate": 0
        }

        for schedule in schedules:
            # Count by status
            status = schedule.status
            insights["by_status"][status] = insights["by_status"].get(status, 0) + 1

            # Count by content type
            content_type = schedule.content_type
            insights["by_content_type"][content_type] = insights["by_content_type"].get(content_type, 0) + 1

            # Count by priority
            priority = schedule.priority
            insights["by_priority"][priority] = insights["by_priority"].get(priority, 0) + 1

        # Calculate completion rate
        total = insights["total_scheduled"]
        published = insights["by_status"].get("published", 0)
        if total > 0:
            insights["completion_rate"] = (published / total) * 100

        return insights

    def get_system_stats(self) -> Dict[str, Any]:
        """Get calendar integration system statistics"""
        return {
            "total_schedules": len(self.schedules),
            "total_strategies": len(self.strategies),
            "calendar_connected": self.calendar_service is not None,
            "upcoming_content": len([s for s in self.schedules.values()
                                   if s.scheduled_time > datetime.now(pytz.UTC) and s.status == "scheduled"]),
            "published_content": len([s for s in self.schedules.values() if s.status == "published"]),
            "supported_timezones": list(pytz.all_timezones),
            "working_days": self.config["content_planning"]["working_days"],
            "max_daily_videos": self.config["content_planning"]["max_daily_videos"]
        }

async def main():
    """Main function for testing calendar integration"""

    # Initialize calendar integration
    calendar = CalendarIntegration()

    try:
        # Create a test strategy
        strategy_id = "test_strategy"
        strategy = ContentStrategy(
            strategy_id=strategy_id,
            name="Test Strategy",
            description="Testing content strategy",
            content_pillars=["educational", "entertainment"],
            posting_frequency={"video": 3, "short": 5},
            optimal_posting_times=["10:00", "18:00"],
            content_series=[],
            seasonal_themes=[],
            target_metrics={"views": 10000, "engagement": 0.05}
        )
        calendar.strategies[strategy_id] = strategy

        # Test content scheduling
        scheduled_time = datetime.now(pytz.UTC) + timedelta(days=1, hours=10)
        schedule_id = calendar.schedule_content(
            video_id="test_video_123",
            title="Test Video: Advanced Content Creation",
            description="This is a test video for the YouTube video generator system.",
            scheduled_time=scheduled_time,
            duration=20,
            tags=["test", "content", "creation"],
            content_type="video",
            priority="high"
        )
        print(f"Scheduled content: {schedule_id}")

        # Test content calendar generation
        start_date = datetime.now(pytz.UTC) + timedelta(days=7)
        content_calendar = calendar.generate_content_calendar(
            strategy_id=strategy_id,
            start_date=start_date,
            duration_days=14
        )
        print(f"Generated content calendar with {len(content_calendar)} items")

        # Display some calendar items
        for item in content_calendar[:3]:
            print(f"  {item['date']} {item['time']}: {item['title_idea']} ({item['content_pillar']})")

        # Test analytics insights
        insights = calendar.get_analytics_insights()
        print(f"Analytics insights: {json.dumps(insights, indent=2)}")

        # Display system stats
        stats = calendar.get_system_stats()
        print(f"System stats: {json.dumps(stats, indent=2)}")

    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())