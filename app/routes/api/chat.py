"""
Chat API blueprint - RAG chat system for querying documents.

This module provides API endpoints for:
- Chat queries with RAG (Retrieval-Augmented Generation)
- Getting suggested questions
- DCWF framework search
- Exporting chat conversations
"""

import json
from datetime import datetime
from pathlib import Path
from flask import Blueprint, jsonify, request

from aih.utils.logging import get_logger

logger = get_logger(__name__)

# Create blueprint
chat_api_bp = Blueprint('chat_api', __name__, url_prefix='/api/chat')


@chat_api_bp.route('', methods=['POST'])
def api_chat():
    """Enhanced RAG chat API with DCWF integration and advanced filtering."""
    try:
        from aih.chat.rag_chat import RAGChatSystem
        
        data = request.get_json()
        query = data.get('query', '').strip()
        model = data.get('model', 'claude-3-5-sonnet-20241022')
        filters = data.get('filters', {})
        
        if not query:
            return jsonify({"error": "Query is required"}), 400
        
        # Initialize RAG system with selected model
        rag_system = RAGChatSystem(model=model)
        
        # Apply filters if provided
        context_filters = {}
        if filters.get('categories'):
            context_filters['categories'] = filters['categories']
        if filters.get('date_range'):
            context_filters['date_range'] = filters['date_range']
        if filters.get('confidence_threshold'):
            context_filters['confidence_threshold'] = filters['confidence_threshold']
        if filters.get('source_types'):
            context_filters['source_types'] = filters['source_types']
        
        # Get enhanced context with DCWF integration
        context = rag_system.get_enhanced_context(query, filters=context_filters)
        
        # Generate response
        response = rag_system.generate_response(query, context)
        
        # Get source information for citations
        sources = rag_system.get_source_citations(query, context)
        
        return jsonify({
            "response": response,
            "sources": sources,
            "context_stats": {
                "articles_used": len(sources),
                "model_used": model,
                "filters_applied": context_filters
            }
        })
        
    except Exception as e:
        logger.error(f"Chat API error: {e}")
        return jsonify({"error": str(e)}), 500


@chat_api_bp.route('/suggestions')
def api_chat_suggestions():
    """Get suggested questions based on current database content."""
    try:
        from aih.chat.rag_chat import RAGChatSystem
        
        rag_system = RAGChatSystem()
        suggestions = rag_system.get_suggested_questions()
        
        return jsonify({"suggestions": suggestions})
        
    except Exception as e:
        logger.error(f"Chat suggestions error: {e}")
        return jsonify({"error": str(e)}), 500


@chat_api_bp.route('/dcwf_search')
def api_chat_dcwf_search():
    """Search DCWF framework for specific roles or tasks."""
    try:
        query = request.args.get('query', '').strip()
        if not query:
            return jsonify({"error": "Query parameter required"}), 400
        
        # Import DCWF framework indexer
        try:
            from scripts.analysis.dcwf_framework_indexer import DCWFFrameworkIndexer
            dcwf_indexer = DCWFFrameworkIndexer()
            
            # Search for matching roles and tasks
            results = dcwf_indexer.search_framework(query)
            
            return jsonify({
                "query": query,
                "results": results,
                "total_matches": len(results)
            })
            
        except ImportError:
            return jsonify({"error": "DCWF framework not available"}), 503
        
    except Exception as e:
        logger.error(f"DCWF search error: {e}")
        return jsonify({"error": str(e)}), 500


@chat_api_bp.route('/export', methods=['POST'])
def api_chat_export():
    """Export chat conversation to various formats."""
    try:
        data = request.get_json()
        conversation = data.get('conversation', [])
        format_type = data.get('format', 'markdown')  # markdown, json, pdf
        
        if not conversation:
            return jsonify({"error": "No conversation to export"}), 400
        
        # Generate export content
        if format_type == 'markdown':
            content = _generate_markdown_export(conversation)
            filename = f"chat_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
        elif format_type == 'json':
            content = json.dumps(conversation, indent=2)
            filename = f"chat_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        else:
            return jsonify({"error": "Unsupported format"}), 400
        
        # Save to exports directory
        export_dir = Path('data/exports')
        export_dir.mkdir(exist_ok=True)
        export_path = export_dir / filename
        
        with open(export_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        return jsonify({
            "success": True,
            "filename": filename,
            "path": str(export_path),
            "size": len(content)
        })
        
    except Exception as e:
        logger.error(f"Chat export error: {e}")
        return jsonify({"error": str(e)}), 500


def _generate_markdown_export(conversation):
    """Generate markdown format for chat export."""
    content = f"# AI-Horizon Chat Export\n\n"
    content += f"**Export Date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
    content += f"**Total Messages:** {len(conversation)}\n\n"
    content += "---\n\n"
    
    for i, message in enumerate(conversation, 1):
        role = message.get('role', 'unknown')
        text = message.get('content', '')
        timestamp = message.get('timestamp', '')
        
        if role == 'user':
            content += f"## Question {i}\n\n"
            content += f"**Asked:** {timestamp}\n\n"
            content += f"{text}\n\n"
        elif role == 'assistant':
            content += f"## Response {i}\n\n"
            content += f"{text}\n\n"
            
            # Add sources if available
            sources = message.get('sources', [])
            if sources:
                content += "### Sources\n\n"
                for source in sources:
                    content += f"- [{source.get('title', 'Untitled')}]({source.get('url', '#')})\n"
                content += "\n"
        
        content += "---\n\n"
    
    return content
