#!/usr/bin/env python3
"""
API Endpoints for YouTube Video Generator Web Dashboard
Provides REST API for dashboard functionality
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import asdict
import sqlite3
import sys

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent.parent))

from flask import Flask, request, jsonify, render_template, send_from_directory
from flask_cors import CORS
from flask_socketio import SocketIO, emit

# Import our components
from batch_processing.parallel_processor import ParallelProcessor
from batch_processing.worker_manager import WorkerManager
from batch_processing.queue_manager import QueueManager
from integrations.google_sheets.topic_queue import TopicQueueManager
from integrations.youtube_analytics.analytics_collector import YouTubeAnalyticsCollector
from dashboard.cost_tracker.cost_monitor import CostMonitor
from dashboard.templates.template_manager import TemplateManager

app = Flask(__name__)
app.config['SECRET_KEY'] = 'youtube-generator-dashboard-secret'
CORS(app)
socketio = SocketIO(app, cors_allowed_origins="*")

# Global components
parallel_processor = None
queue_manager = None
analytics_collector = None
cost_monitor = None
template_manager = None

# Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DashboardAPI:
    """Main API class for dashboard functionality"""

    def __init__(self):
        self.components = {}
        self.setup_components()

    def setup_components(self):
        """Initialize all dashboard components"""
        try:
            # Initialize core components
            global parallel_processor, queue_manager, analytics_collector
            global cost_monitor, template_manager

            parallel_processor = ParallelProcessor()
            queue_manager = TopicQueueManager()
            analytics_collector = YouTubeAnalyticsCollector()
            cost_monitor = CostMonitor()
            template_manager = TemplateManager()

            self.components = {
                'parallel_processor': parallel_processor,
                'queue_manager': queue_manager,
                'analytics_collector': analytics_collector,
                'cost_monitor': cost_monitor,
                'template_manager': template_manager
            }

            logger.info("Dashboard components initialized successfully")

        except Exception as e:
            logger.error(f"Failed to initialize dashboard components: {e}")

    async def start_components(self):
        """Start all components"""
        try:
            # Start parallel processor
            await parallel_processor.start()

            # Start queue manager
            await queue_manager.start()

            # Start analytics collector
            await analytics_collector.start_collection()

            # Start cost monitor
            await cost_monitor.start_monitoring()

            logger.info("All dashboard components started")

        except Exception as e:
            logger.error(f"Failed to start components: {e}")

    def stop_components(self):
        """Stop all components"""
        try:
            # Note: These should be awaited in an async context
            asyncio.create_task(parallel_processor.stop())
            asyncio.create_task(queue_manager.stop_collection())
            asyncio.create_task(analytics_collector.stop_collection())
            asyncio.create_task(cost_monitor.stop_monitoring())

            logger.info("All dashboard components stopped")

        except Exception as e:
            logger.error(f"Failed to stop components: {e}")

# Initialize API
dashboard_api = DashboardAPI()

# Static file serving
@app.route('/')
def index():
    """Serve main dashboard page"""
    return render_template('index.html')

@app.route('/dashboard.css')
def dashboard_css():
    """Serve dashboard CSS"""
    return send_from_directory('templates', 'dashboard.css')

@app.route('/dashboard.js')
def dashboard_js():
    """Serve dashboard JavaScript"""
    return send_from_directory('templates', 'dashboard.js')

# API Routes

@app.route('/api/status', methods=['GET'])
def get_system_status():
    """Get overall system status"""
    try:
        status = {
            'timestamp': datetime.now().isoformat(),
            'system': 'running',
            'components': {}
        }

        # Parallel processor status
        if parallel_processor:
            status['components']['parallel_processor'] = parallel_processor.get_processing_stats()

        # Queue manager status
        if queue_manager:
            status['components']['queue_manager'] = queue_manager.get_queue_stats()

        # Analytics collector status
        if analytics_collector:
            status['components']['analytics'] = {
                'collection_enabled': analytics_collector.collection_enabled,
                'last_collection': analytics_collector.last_collection_time.isoformat() if analytics_collector.last_collection_time else None
            }

        # Cost monitor status
        if cost_monitor:
            status['components']['cost_monitor'] = cost_monitor.get_current_costs()

        return jsonify(status)

    except Exception as e:
        logger.error(f"Error getting system status: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/topics', methods=['GET'])
def get_topics():
    """Get all topics with optional filtering"""
    try:
        status_filter = request.args.get('status')
        priority_filter = request.args.get('priority', type=int)
        limit = request.args.get('limit', default=50, type=int)

        if queue_manager:
            topics = queue_manager.get_topics(
                status=status_filter,
                priority=priority_filter,
                limit=limit
            )
            return jsonify({
                'topics': topics,
                'total': len(topics)
            })

        return jsonify({'error': 'Queue manager not available'}), 503

    except Exception as e:
        logger.error(f"Error getting topics: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/topics', methods=['POST'])
def add_topic():
    """Add a new topic to the queue"""
    try:
        data = request.get_json()

        if not data or not data.get('title'):
            return jsonify({'error': 'Topic title is required'}), 400

        if queue_manager:
            topic_id = await queue_manager.add_topic(data)
            return jsonify({
                'success': True,
                'topic_id': topic_id,
                'message': 'Topic added successfully'
            })

        return jsonify({'error': 'Queue manager not available'}), 503

    except Exception as e:
        logger.error(f"Error adding topic: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/topics/<topic_id>', methods=['PUT'])
def update_topic(topic_id):
    """Update an existing topic"""
    try:
        data = request.get_json()

        if queue_manager:
            success = await queue_manager.update_topic(topic_id, data)
            if success:
                return jsonify({
                    'success': True,
                    'message': 'Topic updated successfully'
                })
            else:
                return jsonify({'error': 'Topic not found'}), 404

        return jsonify({'error': 'Queue manager not available'}), 503

    except Exception as e:
        logger.error(f"Error updating topic: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/topics/<topic_id>', methods=['DELETE'])
def delete_topic(topic_id):
    """Delete a topic from the queue"""
    try:
        if queue_manager:
            success = await queue_manager.delete_topic(topic_id)
            if success:
                return jsonify({
                    'success': True,
                    'message': 'Topic deleted successfully'
                })
            else:
                return jsonify({'error': 'Topic not found'}), 404

        return jsonify({'error': 'Queue manager not available'}), 503

    except Exception as e:
        logger.error(f"Error deleting topic: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/topics/next', methods=['GET'])
def get_next_topic():
    """Get the next topic to process"""
    try:
        if queue_manager:
            topic = queue_manager.get_next_topic()
            if topic:
                return jsonify({'topic': topic})
            else:
                return jsonify({'message': 'No topics available'})

        return jsonify({'error': 'Queue manager not available'}), 503

    except Exception as e:
        logger.error(f"Error getting next topic: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/batch/start', methods=['POST'])
def start_batch_processing():
    """Start batch processing"""
    try:
        if parallel_processor:
            if parallel_processor.status.value == 'running':
                return jsonify({'message': 'Batch processing already running'})

            # Start parallel processor (should be awaited)
            asyncio.create_task(parallel_processor.start())
            return jsonify({
                'success': True,
                'message': 'Batch processing started'
            })

        return jsonify({'error': 'Parallel processor not available'}), 503

    except Exception as e:
        logger.error(f"Error starting batch processing: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/batch/stop', methods=['POST'])
def stop_batch_processing():
    """Stop batch processing"""
    try:
        if parallel_processor:
            # Stop parallel processor (should be awaited)
            asyncio.create_task(parallel_processor.stop())
            return jsonify({
                'success': True,
                'message': 'Batch processing stopped'
            })

        return jsonify({'error': 'Parallel processor not available'}), 503

    except Exception as e:
        logger.error(f"Error stopping batch processing: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/batch/status', methods=['GET'])
def get_batch_status():
    """Get batch processing status"""
    try:
        if parallel_processor:
            status = parallel_processor.get_processing_stats()
            return jsonify(status)

        return jsonify({'error': 'Parallel processor not available'}), 503

    except Exception as e:
        logger.error(f"Error getting batch status: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/workers/status', methods=['GET'])
def get_workers_status():
    """Get workers status"""
    try:
        if parallel_processor and parallel_processor.worker_manager:
            status = parallel_processor.worker_manager.get_status()
            return jsonify(status)

        return jsonify({'error': 'Worker manager not available'}), 503

    except Exception as e:
        logger.error(f"Error getting workers status: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/analytics/videos/<video_id>', methods=['GET'])
def get_video_analytics(video_id):
    """Get analytics for a specific video"""
    try:
        if analytics_collector:
            performance = await analytics_collector.get_video_performance(video_id)
            if performance:
                return jsonify(asdict(performance))
            else:
                return jsonify({'error': 'Video not found or no data available'}), 404

        return jsonify({'error': 'Analytics collector not available'}), 503

    except Exception as e:
        logger.error(f"Error getting video analytics: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/analytics/channel', methods=['GET'])
def get_channel_analytics():
    """Get channel-level analytics"""
    try:
        days = request.args.get('days', default=30, type=int)

        if analytics_collector:
            metrics = analytics_collector.get_channel_metrics(days)
            return jsonify(metrics)

        return jsonify({'error': 'Analytics collector not available'}), 503

    except Exception as e:
        logger.error(f"Error getting channel analytics: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/analytics/top-videos', methods=['GET'])
def get_top_videos():
    """Get top performing videos"""
    try:
        days = request.args.get('days', default=30, type=int)
        limit = request.args.get('limit', default=10, type=int)
        metric = request.args.get('metric', default='views')

        if analytics_collector:
            # Map metric string to enum
            metric_map = {
                'views': 'VIEWS',
                'watch_time': 'WATCH_TIME_MINUTES',
                'likes': 'LIKES',
                'comments': 'COMMENTS'
            }

            metric_enum = analytics_collector.MetricType[metric_map.get(metric, 'VIEWS')]
            top_videos = analytics_collector.get_top_performing_videos(metric_enum, days, limit)
            return jsonify({'videos': top_videos})

        return jsonify({'error': 'Analytics collector not available'}), 503

    except Exception as e:
        logger.error(f"Error getting top videos: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/cost/current', methods=['GET'])
def get_current_costs():
    """Get current cost information"""
    try:
        if cost_monitor:
            costs = cost_monitor.get_current_costs()
            return jsonify(costs)

        return jsonify({'error': 'Cost monitor not available'}), 503

    except Exception as e:
        logger.error(f"Error getting current costs: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/cost/forecast', methods=['GET'])
def get_cost_forecast():
    """Get cost forecast"""
    try:
        days = request.args.get('days', default=30, type=int)

        if cost_monitor:
            forecast = cost_monitor.get_cost_forecast(days)
            return jsonify(forecast)

        return jsonify({'error': 'Cost monitor not available'}), 503

    except Exception as e:
        logger.error(f"Error getting cost forecast: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/cost/budget', methods=['POST'])
def set_budget():
    """Set budget limits"""
    try:
        data = request.get_json()

        if not cost_monitor:
            return jsonify({'error': 'Cost monitor not available'}), 503

        daily_limit = data.get('daily_limit')
        monthly_limit = data.get('monthly_limit')

        success = cost_monitor.set_budget_limits(
            daily_limit=daily_limit,
            monthly_limit=monthly_limit
        )

        if success:
            return jsonify({
                'success': True,
                'message': 'Budget limits set successfully'
            })
        else:
            return jsonify({'error': 'Failed to set budget limits'}), 400

    except Exception as e:
        logger.error(f"Error setting budget: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/templates', methods=['GET'])
def get_templates():
    """Get available templates"""
    try:
        if template_manager:
            templates = template_manager.get_all_templates()
            return jsonify({'templates': templates})

        return jsonify({'error': 'Template manager not available'}), 503

    except Exception as e:
        logger.error(f"Error getting templates: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/templates', methods=['POST'])
def create_template():
    """Create a new template"""
    try:
        data = request.get_json()

        if not template_manager:
            return jsonify({'error': 'Template manager not available'}), 503

        template_id = template_manager.create_template(data)
        return jsonify({
            'success': True,
            'template_id': template_id,
            'message': 'Template created successfully'
        })

    except Exception as e:
        logger.error(f"Error creating template: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/templates/<template_id>', methods=['PUT'])
def update_template(template_id):
    """Update an existing template"""
    try:
        data = request.get_json()

        if not template_manager:
            return jsonify({'error': 'Template manager not available'}), 503

        success = template_manager.update_template(template_id, data)
        if success:
            return jsonify({
                'success': True,
                'message': 'Template updated successfully'
            })
        else:
            return jsonify({'error': 'Template not found'}), 404

    except Exception as e:
        logger.error(f"Error updating template: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/templates/<template_id>', methods=['DELETE'])
def delete_template(template_id):
    """Delete a template"""
    try:
        if not template_manager:
            return jsonify({'error': 'Template manager not available'}), 503

        success = template_manager.delete_template(template_id)
        if success:
            return jsonify({
                'success': True,
                'message': 'Template deleted successfully'
            })
        else:
            return jsonify({'error': 'Template not found'}), 404

    except Exception as e:
        logger.error(f"Error deleting template: {e}")
        return jsonify({'error': str(e)}), 500

# WebSocket events for real-time updates
@socketio.on('connect')
def handle_connect():
    """Handle client connection"""
    emit('status', {'message': 'Connected to dashboard'})
    logger.info("Client connected to dashboard")

@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection"""
    logger.info("Client disconnected from dashboard")

@socketio.on('subscribe_updates')
def handle_subscribe_updates():
    """Handle subscription to real-time updates"""
    emit('status', {'message': 'Subscribed to updates'})

# Background task to emit real-time updates
async def emit_status_updates():
    """Emit status updates to connected clients"""
    while True:
        try:
            # Get system status
            if parallel_processor and queue_manager:
                status = {
                    'timestamp': datetime.now().isoformat(),
                    'parallel_processor': parallel_processor.get_processing_stats(),
                    'queue_manager': queue_manager.get_queue_stats()
                }
                socketio.emit('status_update', status)

            await asyncio.sleep(30)  # Update every 30 seconds

        except Exception as e:
            logger.error(f"Error emitting status updates: {e}")
            await asyncio.sleep(60)

# Error handlers
@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors"""
    logger.error(f"Internal server error: {error}")
    return jsonify({'error': 'Internal server error'}), 500

# Health check endpoint
@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'version': '1.0.0'
    })

if __name__ == '__main__':
    # Start background tasks
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    # Start components
    loop.run_until_complete(dashboard_api.start_components())

    # Start status update emitter
    socketio.start_background_task(emit_status_updates)

    # Run Flask app
    socketio.run(app, host='0.0.0.0', port=5679, debug=False)