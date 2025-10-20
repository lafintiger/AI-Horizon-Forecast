"""
Collection API blueprint - Data collection operations.

This module provides API endpoints for:
- Starting various collection types
- Configured collection with custom parameters
- Resetting collection progress
"""

import asyncio
import threading
from flask import Blueprint, jsonify, request

from app.services.status_tracker import get_status_tracker
from aih.utils.auth import login_required, permission_required

# Create blueprint
collection_api_bp = Blueprint('collection_api', __name__, url_prefix='/api')

# Status tracker instance
_status_instance = None


def get_status():
    """Get status tracker instance."""
    global _status_instance
    if _status_instance is None:
        _status_instance = get_status_tracker()
    return _status_instance


@collection_api_bp.route('/start_collection')
@login_required
@permission_required('manage_collection')
def start_collection():
    """Start comprehensive collection in background."""
    status = get_status()
    
    if status.is_running:
        return jsonify({"error": "Operation already running"}), 400
    
    def run_collection():
        from scripts.collection import collect_comprehensive
        
        try:
            status.set_operation("Comprehensive Article Collection")
            status.add_log("INFO", "Starting comprehensive collection for all categories", "COLLECTION")
            
            # Set the status tracker in the collection module
            collect_comprehensive.set_status_tracker(status)
            
            # Run the collection
            result, category_stats = asyncio.run(collect_comprehensive.collect_comprehensive())
            
            # Update final stats
            status.add_log("INFO", f"Collection completed: {result} total articles", "COLLECTION")
            for category, count in category_stats.items():
                status.add_log("INFO", f"{category.upper()}: {count} articles", "COLLECTION")
            
            status.complete_operation(True, f"Collected {result} articles")
            
        except Exception as e:
            status.add_log("ERROR", f"Collection failed: {e}", "COLLECTION")
            status.complete_operation(False, str(e))
    
    # Start collection in background thread
    thread = threading.Thread(target=run_collection)
    thread.daemon = True
    thread.start()
    
    return jsonify({"message": "Collection started"})


@collection_api_bp.route('/start_targeted_collection')
@login_required
@permission_required('manage_collection')
def start_targeted_collection():
    """Start targeted high-value source collection in background."""
    status = get_status()
    
    if status.is_running:
        return jsonify({"error": "Operation already running"}), 400
    
    def run_targeted_collection():
        from scripts.collection import collect_targeted_sources
        
        try:
            status.set_operation("Targeted High-Value Source Collection")
            status.add_log("INFO", "Starting targeted collection from independent sources", "TARGETED")
            
            # Set the status tracker in the collection module
            collect_targeted_sources.set_status_tracker(status)
            
            # Run the targeted collection
            result, category_stats = asyncio.run(collect_targeted_sources.collect_targeted_sources())
            
            # Update final stats
            status.add_log("INFO", f"Targeted collection completed: {result} total articles", "TARGETED")
            for category, count in category_stats.items():
                status.add_log("INFO", f"TARGETED {category.upper()}: {count} articles", "TARGETED")
            
            status.complete_operation(True, f"Targeted collection: {result} articles from high-value sources")
            
        except Exception as e:
            status.add_log("ERROR", f"Targeted collection failed: {e}", "TARGETED")
            status.complete_operation(False, str(e))
    
    # Start targeted collection in background thread
    thread = threading.Thread(target=run_targeted_collection)
    thread.daemon = True
    thread.start()
    
    return jsonify({"message": "Targeted collection started"})


@collection_api_bp.route('/start_student_intelligence')
@login_required
@permission_required('manage_collection')
def start_student_intelligence():
    """Start student career intelligence collection in background."""
    status = get_status()
    
    if status.is_running:
        return jsonify({"error": "Operation already running"}), 400
    
    def run_student_intelligence():
        from scripts.collection import collect_student_intelligence
        
        try:
            status.set_operation("Student Career Intelligence Collection")
            status.add_log("INFO", "Starting career intelligence for 2025 graduates", "STUDENT")
            
            # Set the status tracker in the collection module
            collect_student_intelligence.set_status_tracker(status)
            
            # Run the student intelligence collection
            result, category_stats = asyncio.run(collect_student_intelligence.collect_student_intelligence())
            
            # Update final stats
            status.add_log("INFO", f"Student intelligence completed: {result} actionable insights", "STUDENT")
            for category, count in category_stats.items():
                action_map = {
                    'replace': 'Jobs/Tasks to AVOID',
                    'augment': 'Skills to AUGMENT with AI', 
                    'new_tasks': 'NEW Opportunities to Pursue',
                    'human_only': 'Human Skills to EMPHASIZE'
                }
                status.add_log("INFO", f"{action_map.get(category, category)}: {count} insights", "STUDENT")
            
            status.complete_operation(True, f"Student career intelligence: {result} actionable insights for graduates")
            
        except Exception as e:
            status.add_log("ERROR", f"Student intelligence collection failed: {e}", "STUDENT")
            status.complete_operation(False, str(e))
    
    # Start student intelligence collection in background thread
    thread = threading.Thread(target=run_student_intelligence)
    thread.daemon = True
    thread.start()
    
    return jsonify({"message": "Student career intelligence collection started"})


@collection_api_bp.route('/start_comprehensive_collection')
@login_required
@permission_required('manage_collection')
def start_comprehensive_collection():
    """Alias for start_collection - comprehensive collection of all categories."""
    return start_collection()


@collection_api_bp.route('/start_configured_collection', methods=['POST'])
@login_required
@permission_required('manage_collection')
def start_configured_collection():
    """Start collection with custom configuration."""
    try:
        status = get_status()
        config = request.get_json()
        if not config:
            return jsonify({'success': False, 'error': 'No configuration provided'})
        
        total_articles = config.get('total_articles', 80)
        custom_prompts = config.get('prompts', {})
        timeframe_config = config.get('timeframe', {})
        
        # Validate configuration
        if total_articles < 4 or total_articles > 400:
            return jsonify({'success': False, 'error': 'Total articles must be between 4 and 400'})
        
        if total_articles % 4 != 0:
            return jsonify({'success': False, 'error': 'Total articles must be divisible by 4'})
        
        # Calculate articles per category
        articles_per_category = total_articles // 4
        
        # Check if collection is already running
        if status.is_running:
            return jsonify({'success': False, 'error': 'Collection already in progress'})
        
        # Start collection with custom configuration
        def run_configured_collection():
            try:
                status.set_operation("Comprehensive Collection")
                
                # Build log message with configuration details
                log_parts = [f"Starting configured collection: {total_articles} total articles ({articles_per_category} per category)"]
                if custom_prompts:
                    log_parts.append("with custom prompts")
                if timeframe_config:
                    timeframe_type = timeframe_config.get('type', 'all_time')
                    if timeframe_type == 'since_last':
                        log_parts.append("since last collection")
                    elif timeframe_type == 'custom_range':
                        start_date = timeframe_config.get('start_date')
                        end_date = timeframe_config.get('end_date')
                        log_parts.append(f"from {start_date} to {end_date}")
                    else:
                        log_parts.append(f"timeframe: {timeframe_type}")
                
                status.add_log("INFO", ", ".join(log_parts), "COLLECTION")
                
                # Import and run the collection directly
                from scripts.collection.collect_comprehensive import collect_comprehensive, set_status_tracker
                
                # Set the status tracker in the collection module
                set_status_tracker(status)
                
                # Run the collection with custom parameters
                if custom_prompts or timeframe_config:
                    result, category_stats = asyncio.run(collect_comprehensive(articles_per_category, custom_prompts, timeframe_config))
                else:
                    result, category_stats = asyncio.run(collect_comprehensive(articles_per_category))
                
                # Update final stats
                status.add_log("INFO", f"Collection completed: {result} total articles", "COLLECTION")
                for category, count in category_stats.items():
                    status.add_log("INFO", f"{category.upper()}: {count} articles", "COLLECTION")
                
                status.complete_operation(True, f"Successfully collected {result} articles")
                
            except Exception as e:
                error_msg = f"Collection failed: {str(e)}"
                status.complete_operation(False, f"Operation failed: {error_msg}")
                status.add_log("ERROR", error_msg, "COLLECTION")
        
        # Start collection in background thread
        collection_thread = threading.Thread(target=run_configured_collection)
        collection_thread.daemon = True
        collection_thread.start()
        
        return jsonify({'success': True, 'message': f'Collection started with {total_articles} articles'})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@collection_api_bp.route('/reset_collection_progress', methods=['POST'])
@login_required
@permission_required('manage_collection')
def reset_collection_progress():
    """Manually reset collection progress to sync with database."""
    try:
        status = get_status()
        status.sync_with_database(log_result=True)
        return jsonify({"message": "Collection progress reset and synced with database"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500
