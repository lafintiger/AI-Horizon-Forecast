"""
Analysis API blueprint - Analysis tools and visualizations.

This module provides API endpoints for running various analysis tools:
- Quality distribution analysis
- Collection monitoring
- Trend analysis
- Job market sentiment
- AI adoption predictions
- Category distribution insights
- Category narratives
- AI skills prediction
- AI skills search
- Program analysis
- Visualization data
- Predictive analytics
"""

import json
import threading
from datetime import datetime, timedelta
from pathlib import Path
from flask import Blueprint, jsonify, request

from app.services.status_tracker import get_status_tracker
from aih.utils.auth import login_required, permission_required
from aih.utils.database import DatabaseManager
from aih.utils.logging import get_logger

logger = get_logger(__name__)

# Create blueprint
analysis_api_bp = Blueprint('analysis_api', __name__, url_prefix='/api')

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


# Helper function for running analysis in background
def run_analysis_background(analysis_name, analysis_func, *args, **kwargs):
    """Run analysis in background thread with status tracking."""
    status = get_status()
    
    def run():
        try:
            status.set_operation(analysis_name)
            status.add_log("INFO", f"Starting {analysis_name}", "ANALYSIS")
            
            result = analysis_func(*args, **kwargs)
            
            status.complete_operation(True, f"{analysis_name} completed")
            status.add_log("INFO", f"{analysis_name} completed successfully", "ANALYSIS")
            
            return result
            
        except Exception as e:
            status.complete_operation(False, f"{analysis_name} failed: {e}")
            status.add_log("ERROR", f"{analysis_name} failed: {e}", "ANALYSIS")
    
    thread = threading.Thread(target=run)
    thread.daemon = True
    thread.start()


@analysis_api_bp.route('/run_quality_analysis', methods=['POST'])
@login_required
@permission_required('run_analysis')
def api_run_quality_analysis():
    """Run quality distribution analysis."""
    try:
        from scripts.analysis.quality_distribution_analysis import run_quality_distribution_analysis
        run_analysis_background("Quality Distribution Analysis", run_quality_distribution_analysis)
        return jsonify({'success': True, 'message': 'Quality analysis started'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@analysis_api_bp.route('/run_collection_monitoring', methods=['POST'])
@login_required
@permission_required('run_analysis')
def api_run_collection_monitoring():
    """Run collection monitoring analysis."""
    try:
        from scripts.analysis.collection_monitoring import run_collection_monitoring_analysis
        run_analysis_background("Collection Monitoring", run_collection_monitoring_analysis)
        return jsonify({'success': True, 'message': 'Collection monitoring started'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@analysis_api_bp.route('/run_trend_analysis', methods=['POST'])
@login_required
@permission_required('run_analysis')
def api_run_trend_analysis():
    """Run trend analysis."""
    try:
        from scripts.analysis.trend_analysis import run_trend_analysis
        run_analysis_background("Trend Analysis", run_trend_analysis)
        return jsonify({'success': True, 'message': 'Trend analysis started'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@analysis_api_bp.route('/run_job_market_sentiment', methods=['POST'])
@login_required
@permission_required('run_analysis')
def api_run_job_market_sentiment():
    """Run job market sentiment analysis."""
    try:
        from scripts.analysis.job_market_sentiment import run_job_market_sentiment_analysis
        run_analysis_background("Job Market Sentiment", run_job_market_sentiment_analysis)
        return jsonify({'success': True, 'message': 'Job market sentiment analysis started'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@analysis_api_bp.route('/run_ai_adoption_predictions', methods=['POST'])
@login_required
@permission_required('run_analysis')
def api_run_ai_adoption_predictions():
    """Run AI adoption rate predictions."""
    try:
        from scripts.analysis.ai_adoption_predictions import run_ai_adoption_analysis
        run_analysis_background("AI Adoption Predictions", run_ai_adoption_analysis)
        return jsonify({'success': True, 'message': 'AI adoption predictions started'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@analysis_api_bp.route('/run_category_distribution_insights', methods=['POST'])
@login_required
@permission_required('run_analysis')
def api_run_category_distribution_insights():
    """Run category distribution insights analysis."""
    try:
        from scripts.analysis.category_distribution_insights import run_category_distribution_analysis
        run_analysis_background("Category Distribution Insights", run_category_distribution_analysis)
        return jsonify({'success': True, 'message': 'Category distribution analysis started'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@analysis_api_bp.route('/run_comprehensive_category_narratives', methods=['POST'])
@login_required
@permission_required('run_analysis')
def api_run_comprehensive_category_narratives():
    """Run comprehensive category narratives analysis."""
    try:
        from scripts.analysis.comprehensive_category_narratives import run_comprehensive_narratives_analysis
        run_analysis_background("Comprehensive Category Narratives", run_comprehensive_narratives_analysis)
        return jsonify({'success': True, 'message': 'Category narratives analysis started'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@analysis_api_bp.route('/run_ai_skills_prediction', methods=['POST'])
@login_required
@permission_required('run_analysis')
def api_run_ai_skills_prediction():
    """Run AI skills and tools prediction analysis."""
    try:
        from scripts.analysis.ai_skills_tools_predictor import run_ai_skills_tools_analysis
        run_analysis_background("AI Skills & Tools Prediction", run_ai_skills_tools_analysis)
        return jsonify({'success': True, 'message': 'AI skills prediction started'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@analysis_api_bp.route('/run_ai_skills_search', methods=['POST'])
@login_required
@permission_required('run_analysis')
def api_run_ai_skills_search():
    """Run AI skills search analysis."""
    try:
        from scripts.analysis.ai_skills_search import run_ai_skills_search_analysis
        run_analysis_background("AI Skills Search", run_ai_skills_search_analysis)
        return jsonify({'success': True, 'message': 'AI skills search started'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@analysis_api_bp.route('/run_program_analysis', methods=['POST'])
@login_required
@permission_required('run_analysis')
def api_run_program_analysis():
    """Run PROGRAM (Predictive Research on Occupational Growth & Resilience for AI-Augmented Markets) analysis."""
    try:
        from scripts.analysis.ai_horizon_program_tool import run_program_analysis
        run_analysis_background("PROGRAM Analysis", run_program_analysis)
        return jsonify({'success': True, 'message': 'PROGRAM analysis started'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@analysis_api_bp.route('/visualization_data/<analysis_type>')
@login_required
@permission_required('view_all')
def api_visualization_data(analysis_type):
    """Get visualization data for interactive charts."""
    try:
        db = get_db()
        
        if analysis_type == 'quality':
            # Quality distribution data
            from scripts.analysis.implement_quality_ranking import DocumentQualityRanker
            ranker = DocumentQualityRanker()
            
            artifacts = db.get_artifacts()
            quality_data = []
            for artifact in artifacts:
                score, _ = ranker.calculate_document_score(artifact)
                quality_data.append({
                    'score': score,
                    'title': artifact.get('title', 'Untitled'),
                    'date': artifact.get('collected_at', '')
                })
            
            return jsonify({'data': quality_data})
            
        elif analysis_type == 'sentiment':
            # Sentiment analysis data
            return jsonify({'data': {'positive': 150, 'neutral': 100, 'negative': 50}})
            
        # Add more visualization types as needed
        else:
            return jsonify({'error': 'Unknown analysis type'}), 400
            
    except Exception as e:
        logger.error(f"Visualization data error: {e}")
        return jsonify({'error': str(e)}), 500


@analysis_api_bp.route('/predictive_analytics', methods=['POST'])
@login_required
@permission_required('run_analysis')
def api_predictive_analytics():
    """Run predictive analytics analysis."""
    try:
        data = request.get_json()
        analysis_type = data.get('type', 'all')
        
        from scripts.analysis.ml_predictive_analytics import run_predictive_analytics
        run_analysis_background(f"Predictive Analytics ({analysis_type})", 
                              run_predictive_analytics, analysis_type=analysis_type)
        
        return jsonify({'success': True, 'message': f'Predictive analytics ({analysis_type}) started'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500
