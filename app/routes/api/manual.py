"""
Manual entry API blueprint - Manual data entry and processing operations.

This module provides API endpoints for:
- Processing all unprocessed entries
- Processing selected entries
- Processing single entry
- Checking entry status
- Extracting wisdom from articles
- Debug report import
"""

import json
import threading
from datetime import datetime
from pathlib import Path
from flask import Blueprint, jsonify, request

from app.services.status_tracker import get_status_tracker
from aih.utils.auth import login_required, permission_required
from aih.utils.database import DatabaseManager
from aih.utils.cost_tracker import cost_tracker
from aih.utils.logging import get_logger

logger = get_logger(__name__)

# Create blueprint
manual_api_bp = Blueprint('manual_api', __name__, url_prefix='/api')

# Service instances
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


@manual_api_bp.route('/process_all_entries', methods=['POST'])
@login_required
@permission_required('manual_entry')
def api_process_all_entries():
    """Process all unprocessed manual entries through AI categorization."""
    status = get_status()
    
    if status.is_running:
        return jsonify({"error": "Another operation is already running"}), 400
    
    def run_processing():
        from scripts.manual_entry.manual_entry_processor import process_all_unprocessed_entries_sync
        
        try:
            status.set_operation("Processing Manual Entries")
            status.add_log("INFO", "Starting AI processing of all unprocessed manual entries", "PROCESSING")
            
            # Run the processing (synchronous)
            result = process_all_unprocessed_entries_sync(status)
            
            # Update final stats
            if result.get('successful', 0) > 0:
                status.add_log("INFO", f"Processing completed: {result['successful']} successful, {result['failed']} failed", "PROCESSING")
                status.complete_operation(True, f"Processed {result['successful']} entries successfully")
            else:
                status.add_log("INFO", result.get('message', 'No entries to process'), "PROCESSING")
                status.complete_operation(True, result.get('message', 'No entries to process'))
            
        except Exception as e:
            status.add_log("ERROR", f"Manual entry processing failed: {e}", "PROCESSING")
            status.complete_operation(False, str(e))
    
    # Start processing in background thread
    thread = threading.Thread(target=run_processing)
    thread.daemon = True
    thread.start()
    
    return jsonify({"message": "Manual entry processing started"})


@manual_api_bp.route('/process_selected_entries', methods=['POST'])
@login_required
@permission_required('manual_entry')
def api_process_selected_entries():
    """Process selected manual entries through AI categorization."""
    status = get_status()
    
    if status.is_running:
        return jsonify({"error": "Another operation is already running"}), 400
    
    data = request.get_json()
    entry_ids = data.get('entry_ids', [])
    
    if not entry_ids:
        return jsonify({"error": "No entry IDs provided"}), 400
    
    def run_processing():
        from scripts.manual_entry.manual_entry_processor import process_multiple_entries_sync
        
        try:
            status.set_operation("Processing Selected Entries")
            status.add_log("INFO", f"Starting AI processing of {len(entry_ids)} selected entries", "PROCESSING")
            
            # Run the processing (synchronous)
            result = process_multiple_entries_sync(entry_ids, status)
            
            # Update final stats
            status.add_log("INFO", f"Selected processing completed: {result['successful']} successful, {result['failed']} failed", "PROCESSING")
            status.complete_operation(True, f"Processed {result['successful']} of {len(entry_ids)} selected entries")
            
        except Exception as e:
            status.add_log("ERROR", f"Selected entry processing failed: {e}", "PROCESSING")
            status.complete_operation(False, str(e))
    
    # Start processing in background thread
    thread = threading.Thread(target=run_processing)
    thread.daemon = True
    thread.start()
    
    return jsonify({"message": f"Processing {len(entry_ids)} selected entries"})


@manual_api_bp.route('/process_single_entry', methods=['POST'])
@login_required
@permission_required('manual_entry')
def api_process_single_entry():
    """Process a single manual entry through AI categorization."""
    status = get_status()
    data = request.get_json()
    entry_id = data.get('entry_id')
    
    if not entry_id:
        return jsonify({"error": "No entry ID provided"}), 400
    
    def run_processing():
        from scripts.manual_entry.manual_entry_processor import process_single_entry_sync
        
        try:
            status.add_log("INFO", f"Starting AI processing of entry: {entry_id}", "PROCESSING")
            
            # Run the processing (synchronous)
            result = process_single_entry_sync(entry_id, status)
            
            if result['status'] == 'processed':
                status.add_log("INFO", f"Single entry processed: {entry_id} -> {result['category']} (confidence: {result['confidence']:.2f})", "PROCESSING")
            elif result['status'] == 'already_processed':
                status.add_log("INFO", f"Entry already processed: {entry_id} -> {result['category']}", "PROCESSING")
            
        except Exception as e:
            status.add_log("ERROR", f"Single entry processing failed for {entry_id}: {e}", "PROCESSING")
    
    # Start processing in background thread
    thread = threading.Thread(target=run_processing)
    thread.daemon = True
    thread.start()
    
    return jsonify({"message": f"Processing entry: {entry_id}"})


@manual_api_bp.route('/check_entry_status/<entry_id>')
@login_required
@permission_required('view_all')
def api_check_entry_status(entry_id):
    """Check the processing status of a manual entry."""
    try:
        db = get_db()
        artifact = db.get_artifact_by_id(entry_id)
        
        if not artifact:
            return jsonify({"error": "Entry not found"}), 404
        
        metadata = json.loads(artifact.get('raw_metadata', '{}'))
        content = artifact.get('content', '')
        
        # Determine processing status
        if metadata.get('ai_impact_category'):
            status_type = 'processed'
            category = metadata.get('ai_impact_category')
            confidence = metadata.get('confidence', 0)
        elif content.startswith('YouTube video:') and len(content) < 100:
            status_type = 'pending'
            category = None
            confidence = 0
        elif 'youtube' in artifact.get('source_type', '').lower() and len(content) > 1000:
            status_type = 'transcript_extracted'
            category = None
            confidence = 0
        else:
            status_type = 'unknown'
            category = None
            confidence = 0
        
        return jsonify({
            "entry_id": entry_id,
            "status": status_type,
            "category": category,
            "confidence": confidence,
            "content_length": len(content),
            "processed_at": metadata.get('processed_at'),
            "source_type": artifact.get('source_type', '')
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@manual_api_bp.route('/extract_wisdom', methods=['POST'])
@login_required
@permission_required('run_analysis')
def api_extract_wisdom():
    """
    Extract wisdom and insights from an article using AI.
    
    NOTE: This is a complex function with extensive fallback logic.
    Full implementation extracted from status_server.py lines 1920-2284.
    """
    try:
        status = get_status()
        data = request.get_json()
        artifact_id = data.get('artifact_id')
        
        if not artifact_id:
            return jsonify({"error": "No artifact ID provided"}), 400
        
        # Get artifact from database
        db = get_db()
        artifact = db.get_artifact_by_id(artifact_id)
        
        if not artifact:
            return jsonify({"error": "Artifact not found"}), 404
        
        # Check if wisdom already extracted
        metadata = json.loads(artifact.get('raw_metadata', '{}'))
        if metadata.get('extracted_wisdom'):
            return jsonify({
                "wisdom": metadata['extracted_wisdom'],
                "cached": True,
                "extracted_at": metadata.get('wisdom_extracted_at')
            })
        
        # Prepare content for analysis
        title = artifact.get('title', 'Untitled')
        content = artifact.get('content', '')
        source_type = artifact.get('source_type', '')
        
        # Import wisdom extraction utility (TODO: move complex logic to service)
        from aih.utils.llm_helpers import extract_wisdom_from_content
        
        try:
            wisdom_data = extract_wisdom_from_content(title, content, source_type)
            
            # Save wisdom to metadata
            metadata['extracted_wisdom'] = wisdom_data
            metadata['wisdom_extracted_at'] = wisdom_data.get('extracted_at', datetime.now().isoformat())
            
            # Update artifact
            updated_artifact = {
                'id': artifact_id,
                'url': artifact.get('url', ''),
                'title': title,
                'content': content,
                'source_type': source_type,
                'collected_at': artifact.get('collected_at'),
                'metadata': metadata
            }
            db.save_artifact(updated_artifact)
            
            # Track cost
            estimated_cost = 0.015
            cost_tracker.track_api_call("openai", "gpt-4o-mini", tokens=1200, custom_cost=estimated_cost)
            
            status.add_log("INFO", f"Wisdom extracted for: {title[:50]}...", "WISDOM")
            
            return jsonify({
                "wisdom": wisdom_data,
                "cached": False,
                "cost": estimated_cost
            })
            
        except Exception as e:
            logger.error(f"Wisdom extraction failed: {e}")
            return jsonify({"error": f"Wisdom extraction failed: {str(e)}"}), 500
            
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@manual_api_bp.route('/debug_report_import', methods=['GET'])
@login_required
@permission_required('run_analysis')
def debug_report_import():
    """Debug endpoint to test report generation imports."""
    try:
        import sys
        import importlib.util
        
        debug_info = {
            "current_working_directory": str(Path.cwd()),
            "script_file_parent": str(Path(__file__).parent),
            "python_path": sys.path[:5],
            "script_exists": Path(__file__).parent.joinpath("scripts", "generate_student_report.py").exists(),
            "script_path": str(Path(__file__).parent / "scripts" / "generate_student_report.py")
        }
        
        # Try importing the student report generator
        try:
            from scripts.generate_student_report import generate_student_career_intelligence_report
            debug_info["import_status"] = "success"
            debug_info["function_available"] = callable(generate_student_career_intelligence_report)
        except ImportError as ie:
            debug_info["import_status"] = "failed"
            debug_info["import_error"] = str(ie)
        
        return jsonify(debug_info)
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500
