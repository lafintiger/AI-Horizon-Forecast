"""
Page routes blueprint - Main application pages.

This module contains all the main page routes for the application,
including dashboard, analysis, reports, and other UI pages.
"""

from flask import Blueprint, render_template, request, redirect, url_for
from datetime import datetime
import json

from aih.utils.auth import login_required, permission_required, admin_required, get_user_context
from aih.utils.database import DatabaseManager
from scripts.analysis.implement_quality_ranking import DocumentQualityRanker

# Create blueprint
pages_bp = Blueprint('pages', __name__)

# Initialize shared instances (will be replaced with dependency injection)
_db_instance = None
_quality_ranker_instance = None


def get_db():
    """Get database instance."""
    global _db_instance
    if _db_instance is None:
        _db_instance = DatabaseManager()
    return _db_instance


def get_quality_ranker():
    """Get quality ranker instance."""
    global _quality_ranker_instance
    if _quality_ranker_instance is None:
        _quality_ranker_instance = DocumentQualityRanker()
    return _quality_ranker_instance


@pages_bp.route('/')
@login_required
def index():
    """Main status dashboard."""
    return render_template('status.html')


@pages_bp.route('/manual_entry')
@login_required
@permission_required('manual_entry')
def manual_entry():
    """Manual entry page for uploading content."""
    return render_template('manual_entry.html')


@pages_bp.route('/analysis')
@login_required
@permission_required('run_analysis')
def analysis():
    """Analysis tools interface."""
    return render_template('analysis.html')


@pages_bp.route('/search')
@login_required
@permission_required('run_analysis')
def search():
    """Search & Discovery interface."""
    return render_template('search.html')


@pages_bp.route('/workflow')
@login_required
@permission_required('view_all')
def workflow():
    """Workflow interface."""
    return render_template('workflow.html')


@pages_bp.route('/settings')
@login_required
@admin_required
def settings():
    """Settings interface."""
    return render_template('settings.html')


@pages_bp.route('/methodology')
@login_required
@permission_required('view_all')
def methodology():
    """Methodology interface with current date for documentation."""
    return render_template('methodology.html', 
                         current_date=datetime.now().strftime('%B %d, %Y'))


@pages_bp.route('/reports')
@login_required
@permission_required('view_reports')
def reports():
    """Reports interface."""
    return render_template('reports.html')


@pages_bp.route('/summaries')
@login_required
@permission_required('view_reports')
def summaries():
    """Summaries interface."""
    return render_template('summaries.html')


@pages_bp.route('/chat')
@login_required
@permission_required('view_all')
def chat():
    """Chat interface."""
    try:
        db = get_db()
        database_stats = db.get_database_stats()
        
        # Define available models for the dropdown
        available_models = [
            'claude-3-5-sonnet-20241022',
            'claude-3-haiku-20240307',
            'gpt-4o',
            'gpt-4o-mini',
            'gpt-3.5-turbo'
        ]
        
        return render_template('chat.html', 
                             database_stats=database_stats,
                             available_models=available_models)
    except Exception as e:
        # Fallback with empty stats if database fails
        available_models = ['claude-3-5-sonnet-20241022']
        return render_template('chat.html', 
                             database_stats={'total_articles': 0},
                             available_models=available_models)


@pages_bp.route('/browse_entries')
@login_required
@permission_required('view_all')
def browse_entries():
    """Browse all manual entries and artifacts, with optional category filtering."""
    try:
        # Get category filter from URL parameter
        category_filter = request.args.get('category')
        
        db = get_db()
        quality_ranker = get_quality_ranker()
        all_artifacts = db.get_artifacts()
        
        # Calculate quality scores for all artifacts
        artifacts_with_scores = []
        for artifact in all_artifacts:
            try:
                quality_score, detailed_scores = quality_ranker.calculate_document_score(artifact)
                artifact_with_score = artifact.copy()
                artifact_with_score['quality_score'] = round(quality_score, 3)
                artifact_with_score['quality_grade'] = (
                    'Excellent' if quality_score >= 0.8 else
                    'Good' if quality_score >= 0.6 else
                    'Fair' if quality_score >= 0.4 else 'Poor'
                )
                artifacts_with_scores.append(artifact_with_score)
            except Exception as e:
                # If scoring fails, add artifact without score
                artifact_with_score = artifact.copy()
                artifact_with_score['quality_score'] = 0.0
                artifact_with_score['quality_grade'] = 'Unknown'
                artifacts_with_scores.append(artifact_with_score)
        
        # Filter by category if specified
        if category_filter:
            filtered_artifacts = []
            for artifact in artifacts_with_scores:
                metadata = json.loads(artifact.get('raw_metadata', '{}'))
                
                # Check if artifact belongs to the filtered category
                ai_categories = metadata.get('ai_impact_categories', {})
                ai_category = metadata.get('ai_impact_category')
                
                if ai_categories and category_filter in ai_categories:
                    filtered_artifacts.append(artifact)
                elif ai_category == category_filter:
                    filtered_artifacts.append(artifact)
                elif category_filter == 'general' and not ai_categories and not ai_category:
                    filtered_artifacts.append(artifact)
            
            artifacts_with_scores = filtered_artifacts
        
        # Sort by quality score (highest first)
        artifacts_with_scores.sort(key=lambda x: x['quality_score'], reverse=True)
        
        # Separate manual entries from automated collections
        manual_entries = [a for a in artifacts_with_scores if a.get('source_type', '').startswith('manual_')]
        automated_entries = [a for a in artifacts_with_scores if not a.get('source_type', '').startswith('manual_')]
        
        # Sort automated entries to show demo entries first
        def sort_key(entry):
            if entry.get('source_type') == 'demo':
                return (0, entry.get('collected_at', ''))
            else:
                return (1, entry.get('collected_at', ''))
        
        automated_entries.sort(key=sort_key, reverse=True)
        
        # Count by category (always show full counts, not filtered)
        category_counts = {}
        all_artifacts_for_counting = db.get_artifacts()
        for artifact in all_artifacts_for_counting:
            metadata = json.loads(artifact.get('raw_metadata', '{}'))
            
            # Check for multi-category analysis first
            ai_categories = metadata.get('ai_impact_categories', {})
            if ai_categories:
                # For multi-category entries, count each category
                for category in ai_categories.keys():
                    category_counts[category] = category_counts.get(category, 0) + 1
            else:
                # Check for single category (legacy)
                ai_category = metadata.get('ai_impact_category')
                if ai_category:
                    category_counts[ai_category] = category_counts.get(ai_category, 0) + 1
                else:
                    # Unprocessed entries go to general
                    category_counts['general'] = category_counts.get('general', 0) + 1
        
        return render_template('browse_entries.html',
                             manual_entries=manual_entries,
                             automated_entries=automated_entries,
                             category_counts=category_counts,
                             total_manual=len(manual_entries),
                             total_automated=len(automated_entries),
                             category_filter=category_filter)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return f"Error loading browse entries: {str(e)}", 500


@pages_bp.route('/collection_config')
@login_required
@permission_required('manage_collection')
def collection_config():
    """Collection configuration page."""
    return render_template('collection_config.html')


@pages_bp.route('/reprocess')
@login_required
@permission_required('reprocess_data')
def reprocess():
    """Reprocessing interface for applying algorithms to existing entries."""
    return render_template('reprocess.html')


@pages_bp.route('/cost_analysis')
@login_required
@permission_required('view_reports')
def cost_analysis():
    """API cost analysis page."""
    return render_template('cost_analysis.html')


@pages_bp.route('/cost-analysis')
@login_required
@permission_required('view_reports')
def cost_analysis_alt():
    """API cost analysis page (alternate URL)."""
    return redirect(url_for('pages.cost_analysis'))


@pages_bp.route('/predictive_analytics')
@login_required
@permission_required('run_analysis')
def predictive_analytics():
    """Predictive analytics page."""
    return render_template('predictive_analytics.html')


@pages_bp.route('/academic')
@login_required
@permission_required('view_reports')
def academic():
    """Academic research interface with citation and export tools."""
    try:
        db = get_db()
        stats = db.get_database_stats()
        
        return render_template('academic.html',
                             total_articles=stats.get('total_articles', 0),
                             quality_stats=stats.get('quality_stats', {}))
    except Exception as e:
        return render_template('academic.html',
                             total_articles=0,
                             quality_stats={},
                             error=str(e))


@pages_bp.route('/peer_review')
@login_required
@permission_required('view_reports')
def peer_review():
    """Peer review dashboard for article validation."""
    try:
        db = get_db()
        # Get all artifacts for peer review
        artifacts = db.get_artifacts()
        
        # Get stats
        stats = db.get_database_stats()
        
        return render_template('peer_review.html',
                             artifacts=artifacts[:50],  # Limit to first 50 for performance
                             total_articles=stats.get('total_articles', 0))
    except Exception as e:
        return render_template('peer_review.html',
                             artifacts=[],
                             total_articles=0,
                             error=str(e))


@pages_bp.route('/process_entries')
@login_required
@permission_required('manual_entry')
def process_entries():
    """Processing entries page (redirect to manual_entry)."""
    return redirect(url_for('pages.manual_entry'))
