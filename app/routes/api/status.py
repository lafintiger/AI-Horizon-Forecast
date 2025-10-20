"""
Status API blueprint - System status and database statistics.

This module provides API endpoints for:
- Current system status
- Database statistics
- Server-Sent Events (SSE) for real-time updates
- Collection date tracking
- Unprocessed entry counts
"""

import json
import queue
from datetime import datetime, timedelta
from flask import Blueprint, jsonify, Response, request

from app.services.status_tracker import get_status_tracker
from aih.utils.database import DatabaseManager

# Create blueprint
status_api_bp = Blueprint('status_api', __name__, url_prefix='/api')

# Database instance (will be replaced with dependency injection)
_db_instance = None
_status_instance = None


def get_db():
    """Get database instance."""
    global _db_instance
    if _db_instance is None:
        _db_instance = DatabaseManager()
    return _db_instance


def get_status():
    """Get status tracker instance."""
    global _status_instance
    if _status_instance is None:
        _status_instance = get_status_tracker(get_db())
    return _status_instance


@status_api_bp.route('/status')
def api_status():
    """Get current status as JSON."""
    status = get_status()
    return jsonify(status.get_status())


@status_api_bp.route('/database_stats')
def database_stats():
    """Get database statistics."""
    try:
        db = get_db()
        stats = db.get_database_stats()
        
        status = get_status()
        status.update_stats(stats)
        return jsonify(stats)
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@status_api_bp.route('/stream')
def stream():
    """Server-Sent Events endpoint for real-time updates."""
    status = get_status()
    
    def event_stream():
        client_queue = queue.Queue()
        status.clients.add(client_queue)
        
        try:
            # Send initial status
            initial_data = json.dumps(status.get_status())
            yield f"data: {initial_data}\n\n"
            
            while True:
                try:
                    # Wait for updates
                    data = client_queue.get(timeout=30)  # 30 second timeout
                    yield data
                except queue.Empty:
                    # Send heartbeat
                    yield f"data: {json.dumps({'heartbeat': True})}\n\n"
                    
        except GeneratorExit:
            status.clients.discard(client_queue)
    
    response = Response(event_stream(), mimetype='text/event-stream')
    response.headers['Cache-Control'] = 'no-cache'
    response.headers['Connection'] = 'keep-alive'
    response.headers['Access-Control-Allow-Origin'] = '*'
    return response


@status_api_bp.route('/last_collection_date')
def api_last_collection_date():
    """Get the date of the last successful collection."""
    try:
        db = get_db()
        artifacts = db.get_artifacts()
        
        if artifacts:
            # Get most recent collection date
            latest_date = None
            for artifact in artifacts:
                collected_at = artifact.get('collected_at')
                if collected_at:
                    try:
                        artifact_date = datetime.fromisoformat(collected_at.replace('Z', '+00:00'))
                        if latest_date is None or artifact_date > latest_date:
                            latest_date = artifact_date
                    except:
                        continue
            
            if latest_date:
                return jsonify({
                    "success": True,
                    "last_collection_date": latest_date.isoformat(),
                    "days_ago": (datetime.now() - latest_date.replace(tzinfo=None)).days
                })
        
        return jsonify({
            "success": False,
            "message": "No collection date found"
        })
        
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@status_api_bp.route('/unprocessed_count', methods=['POST'])
def api_unprocessed_count():
    """Get count of unprocessed entries (for manual entry interface)."""
    try:
        db = get_db()
        artifacts = db.get_artifacts()
        
        # Count artifacts without AI categorization
        unprocessed_count = 0
        for artifact in artifacts:
            metadata = json.loads(artifact.get('raw_metadata', '{}'))
            if not metadata.get('ai_impact_category'):
                unprocessed_count += 1
        
        return jsonify({
            "success": True,
            "unprocessed_count": unprocessed_count,
            "total_count": len(artifacts)
        })
        
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500
