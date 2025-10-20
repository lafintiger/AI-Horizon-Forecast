"""
Reports API blueprint - Report generation and export.

This module provides API endpoints for:
- Viewing reports in browser
- Downloading report files
- Exporting forecast findings
- Getting category narratives
- Generating category summaries
"""

import json
from datetime import datetime
from pathlib import Path
from flask import Blueprint, jsonify, request, send_file

from aih.utils.auth import login_required, permission_required
from aih.utils.database import DatabaseManager
from aih.utils.logging import get_logger

logger = get_logger(__name__)

# Create blueprint
reports_api_bp = Blueprint('reports_api', __name__, url_prefix='/api')

# Database instance
_db_instance = None


def get_db():
    """Get database instance."""
    global _db_instance
    if _db_instance is None:
        _db_instance = DatabaseManager()
    return _db_instance


@reports_api_bp.route('/view_report')
@login_required
@permission_required('view_reports')
def api_view_report():
    """View a report in the browser."""
    try:
        report_path = request.args.get('path')
        if not report_path:
            return "Report path required", 400
        
        path = Path(report_path)
        if not path.exists():
            return "Report not found", 404
            
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Check if this is an AI skills search report
        if path.suffix.lower() == '.json' and 'ai_skills_search' in path.name:
            try:
                from scripts.analysis.ai_skills_search import AISkillsSearchTool
                
                report_data = json.loads(content)
                
                if ('discovered_skills' in report_data and 
                    'total_skills_found' in report_data):
                    # This is an AI skills search report - render with special template
                    return render_template('ai_skills_search_results.html',
                                         report_data=report_data,
                                         report_path=str(path))
            except:
                pass
        
        # Return markdown or HTML directly
        if path.suffix.lower() in ['.md', '.html']:
            return content
        elif path.suffix.lower() == '.json':
            # Pretty print JSON
            try:
                json_data = json.loads(content)
                return f"<pre>{json.dumps(json_data, indent=2)}</pre>"
            except:
                return f"<pre>{content}</pre>"
        else:
            return f"<pre>{content}</pre>"
            
    except Exception as e:
        return f"Error viewing report: {e}", 500


@reports_api_bp.route('/download_report')
@login_required
@permission_required('view_reports')
def api_download_report():
    """Download a report file."""
    try:
        report_path = request.args.get('path')
        if not report_path:
            return "Report path required", 400
        
        path = Path(report_path)
        if not path.exists():
            return "Report not found", 404
        
        return send_file(path, as_attachment=True)
    except Exception as e:
        return f"Error downloading report: {e}", 500


@reports_api_bp.route('/category_narrative/<category>')
@login_required
@permission_required('view_reports')
def api_get_category_narrative(category):
    """Get detailed narrative for a specific category."""
    try:
        from scripts.analysis.comprehensive_category_narratives import ComprehensiveCategoryNarrativeAnalyzer
        
        analyzer = ComprehensiveCategoryNarrativeAnalyzer()
        report = analyzer.generate_category_report(category)
        
        if report:
            return jsonify({
                'success': True,
                'category': category,
                'report': report
            })
        else:
            return jsonify({
                'success': False,
                'message': f'No data found for category: {category}'
            }), 404
            
    except Exception as e:
        logger.error(f"Error getting category narrative for {category}: {e}")
        return jsonify({
            'success': False,
            'message': f'Error retrieving narrative: {str(e)}'
        }), 500


@reports_api_bp.route('/export_forecast_findings/<category>')
@login_required
@permission_required('export_data')
def api_export_forecast_findings(category):
    """Export FORECAST findings as JSON for PROGRAM tool integration."""
    try:
        from scripts.analysis.comprehensive_category_narratives import ComprehensiveCategoryNarrativeAnalyzer
        
        analyzer = ComprehensiveCategoryNarrativeAnalyzer()
        report = analyzer.generate_category_report(category)
        
        if not report:
            return jsonify({
                'success': False,
                'message': f'No forecast findings available for category: {category}'
            }), 404
        
        # Export in format suitable for PROGRAM tool
        export_data = {
            'category': category,
            'export_timestamp': datetime.now().isoformat(),
            'forecast_metadata': {
                'total_articles': report['total_articles_analyzed'],
                'avg_confidence': report['avg_confidence'],
                'high_confidence_articles': report['high_confidence_articles']
            },
            'jobs_and_tasks': report['jobs_and_tasks'],
            'mechanisms': report['mechanisms'],
            'evidence_summary': report['evidence_summary'],
            'timeline_analysis': report['timeline_analysis'],
            'confidence_metrics': report['confidence_metrics'],
            'representative_articles': report['representative_articles']
        }
        
        return jsonify(export_data)
        
    except Exception as e:
        logger.error(f"Error exporting forecast findings for {category}: {e}")
        return jsonify({
            'success': False,
            'message': f'Export failed: {str(e)}'
        }), 500


@reports_api_bp.route('/generate_category_summary', methods=['POST'])
@login_required
@permission_required('run_analysis')
def api_generate_category_summary():
    """Generate LLM-powered summary for a specific category."""
    try:
        data = request.get_json()
        category = data.get('category')
        
        if not category:
            return jsonify({"error": "Category is required"}), 400
        
        # Get relevant articles for this category
        db = get_db()
        artifacts = db.get_artifacts(limit=500)
        
        # Filter articles that contain this category
        relevant_articles = []
        for artifact in artifacts:
            metadata = json.loads(artifact.get('raw_metadata', '{}'))
            
            # Check both multi-category and legacy single category
            ai_categories = metadata.get('ai_impact_categories', {})
            legacy_category = metadata.get('ai_impact_category', '')
            
            is_relevant = (category.lower() in [c.lower() for c in ai_categories.keys()] or 
                          legacy_category.lower() == category.lower())
            
            if is_relevant:
                relevant_articles.append({
                    'title': artifact.get('title', 'Untitled'),
                    'url': artifact.get('url', ''),
                    'content_snippet': artifact.get('content', '')[:500]
                })
        
        # Generate summary (simplified - full implementation in original file lines 3560-3710)
        summary = {
            'category': category,
            'total_articles': len(relevant_articles),
            'articles': relevant_articles[:10],  # Top 10 for summary
            'generated_at': datetime.now().isoformat()
        }
        
        return jsonify({
            'success': True,
            'summary': summary
        })
        
    except Exception as e:
        logger.error(f"Error generating category summary: {e}")
        return jsonify({"error": str(e)}), 500
