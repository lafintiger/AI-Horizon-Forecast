"""
Reprocessing API blueprint - Data reprocessing operations.

This module provides API endpoints for:
- Reprocessing entries with selected algorithms
- Starting reprocessing jobs
- Checking reprocessing status  
- Streaming reprocessing progress
"""

import json
import time
import threading
from flask import Blueprint, jsonify, request, Response

from app.services.status_tracker import get_status_tracker
from aih.utils.auth import login_required, permission_required
from aih.utils.logging import get_logger

logger = get_logger(__name__)

# Create blueprint
reprocess_api_bp = Blueprint('reprocess_api', __name__, url_prefix='/api')

# Status tracker instance
_status_instance = None


def get_status():
    """Get status tracker instance."""
    global _status_instance
    if _status_instance is None:
        _status_instance = get_status_tracker()
    return _status_instance


@reprocess_api_bp.route('/reprocess_entries', methods=['POST'])
@login_required
@permission_required('reprocess_data')
def api_reprocess_entries():
    """API endpoint for comprehensive entry reprocessing."""
    try:
        status = get_status()
        data = request.get_json()
        
        # Get processing options
        quality_scoring = data.get('quality_scoring', False)
        categorization = data.get('categorization', False)
        multicategory = data.get('multicategory', False)
        wisdom = data.get('wisdom', False)
        content_enhancement = data.get('content_enhancement', False)
        metadata_standardization = data.get('metadata_standardization', False)
        force = data.get('force', False)
        limit = data.get('limit')
        
        # Validate at least one option is selected
        if not any([quality_scoring, categorization, multicategory, wisdom, 
                   content_enhancement, metadata_standardization]):
            return jsonify({
                'success': False,
                'error': 'Please select at least one processing option'
            }), 400
        
        status.set_operation("Comprehensive Entry Reprocessing")
        
        def run_reprocessing():
            try:
                from scripts.reprocess_all_entries import ComprehensiveReprocessor
                
                reprocessor = ComprehensiveReprocessor()
                report = reprocessor.reprocess_all_entries(
                    quality_scoring=quality_scoring,
                    categorization=categorization,
                    multicategory=multicategory,
                    wisdom=wisdom,
                    content_enhancement=content_enhancement,
                    metadata_standardization=metadata_standardization,
                    force=force,
                    limit=limit
                )
                
                status.complete_operation(True, f"Reprocessed {report['statistics']['total_processed']} entries")
                status.add_log("INFO", f"Reprocessing completed: {report['statistics']}", "REPROCESS")
                
            except Exception as e:
                status.complete_operation(False, f"Reprocessing failed: {e}")
                status.add_log("ERROR", f"Reprocessing error: {e}", "REPROCESS")
        
        thread = threading.Thread(target=run_reprocessing)
        thread.daemon = True
        thread.start()
        
        return jsonify({'success': True, 'message': 'Reprocessing started'})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@reprocess_api_bp.route('/start_reprocessing', methods=['POST'])
@login_required
@permission_required('reprocess_data')
def api_start_reprocessing():
    """API endpoint to start reprocessing with frontend format."""
    try:
        status = get_status()
        data = request.get_json()
        
        # Map frontend algorithm names to backend options
        algorithms = data.get('algorithms', [])
        max_entries = data.get('max_entries', 10)
        force_reprocess = data.get('force_reprocess', False)
        dry_run = data.get('dry_run', False)
        
        # Convert algorithm names to boolean flags
        options = {
            'quality_scoring': 'quality_scoring' in algorithms,
            'categorization': 'ai_categorization' in algorithms,
            'multicategory': 'multi_category' in algorithms,
            'wisdom': 'wisdom_extraction' in algorithms,
            'content_enhancement': 'content_enhancement' in algorithms,
            'metadata_standardization': 'metadata_standardization' in algorithms,
            'force': force_reprocess,
            'limit': max_entries if not dry_run else 1
        }
        
        # Validate at least one option is selected
        if not any([options['quality_scoring'], options['categorization'], 
                   options['multicategory'], options['wisdom'], 
                   options['content_enhancement'], options['metadata_standardization']]):
            return jsonify({
                'success': False,
                'error': 'Please select at least one processing option'
            }), 400
        
        status.set_operation("Comprehensive Entry Reprocessing")
        
        # Get unprocessed count for logging
        try:
            from scripts.reprocess_all_entries import ComprehensiveReprocessor
            temp_reprocessor = ComprehensiveReprocessor()
            unprocessed_count = temp_reprocessor.get_unprocessed_count(options)
            total_articles = len(temp_reprocessor.db.get_artifacts())
            
            if force_reprocess:
                status.add_log("INFO", f"🔥 Force mode: Starting reprocessing with options: {algorithms}", "REPROCESS")
                status.add_log("INFO", f"📊 Processing all {total_articles} articles (force mode)", "REPROCESS")
            else:
                status.add_log("INFO", f"🎯 Smart mode: Starting reprocessing with options: {algorithms}", "REPROCESS")
                status.add_log("INFO", f"📊 Found {unprocessed_count} unprocessed articles out of {total_articles} total", "REPROCESS")
        except Exception as e:
            status.add_log("INFO", f"Starting reprocessing with options: {algorithms}", "REPROCESS")
            logger.error(f"Error getting unprocessed count: {e}")
        
        def run_reprocessing():
            try:
                from scripts.reprocess_all_entries import ComprehensiveReprocessor
                
                reprocessor = ComprehensiveReprocessor()
                report = reprocessor.reprocess_all_entries(**options)
                
                status.complete_operation(True, f"Reprocessed {report['statistics']['total_processed']} entries")
                
            except Exception as e:
                status.complete_operation(False, f"Reprocessing failed: {e}")
                status.add_log("ERROR", f"Reprocessing error: {e}", "REPROCESS")
        
        thread = threading.Thread(target=run_reprocessing)
        thread.daemon = True
        thread.start()
        
        return jsonify({'success': True, 'message': 'Reprocessing started'})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@reprocess_api_bp.route('/reprocess_status')
@login_required
@permission_required('view_all')
def api_reprocess_status():
    """Get current reprocessing status."""
    try:
        status = get_status()
        current_status = status.get_status()
        
        return jsonify({
            'is_processing': current_status.get('current_operation') != 'Idle',
            'progress': {
                'completed': current_status.get('progress', {}).get('current', 0),
                'total': current_status.get('progress', {}).get('total', 0),
                'current_operation': current_status.get('current_operation', 'Idle'),
                'successful': current_status.get('progress', {}).get('current', 0),
                'eta': None
            },
            'logs': current_status.get('recent_logs', [])[-10:]
        })
        
    except Exception as e:
        logger.error(f"Reprocess status API error: {e}")
        return jsonify({'error': str(e)}), 500


@reprocess_api_bp.route('/reprocess_stream')
@login_required
@permission_required('view_all')
def api_reprocess_stream():
    """Server-sent events stream for reprocessing progress."""
    status = get_status()
    
    def event_stream():
        while True:
            try:
                current_status = status.get_status()
                
                # Format data for frontend
                data = {
                    'progress': {
                        'completed': current_status.get('progress', {}).get('current', 0),
                        'total': current_status.get('progress', {}).get('total', 0),
                        'current_operation': current_status.get('current_operation', 'Idle'),
                        'successful': current_status.get('progress', {}).get('current', 0),
                        'eta': None
                    },
                    'logs': current_status.get('recent_logs', [])[-5:],
                    'completed': current_status.get('current_operation') == 'Idle'
                }
                
                yield f"data: {json.dumps(data)}\n\n"
                time.sleep(2)
                
                # Stop streaming if operation is complete
                if current_status.get('current_operation') == 'Idle':
                    break
                    
            except Exception as e:
                logger.error(f"Stream error: {e}")
                break
    
    return Response(event_stream(), mimetype='text/plain')
