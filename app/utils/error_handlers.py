"""
Error handlers for the Flask application.
"""

from flask import jsonify, render_template
from aih.utils.logging import get_logger

logger = get_logger(__name__)


def register_error_handlers(app):
    """
    Register error handlers with the Flask app.
    
    Args:
        app: Flask application instance
    """
    
    @app.errorhandler(404)
    def not_found_error(error):
        """Handle 404 errors."""
        logger.warning(f"404 error: {error}")
        return jsonify({'error': 'Resource not found'}), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        """Handle 500 errors."""
        logger.error(f"500 error: {error}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': 'Internal server error', 'details': str(error)}), 500
    
    @app.errorhandler(403)
    def forbidden_error(error):
        """Handle 403 errors."""
        logger.warning(f"403 error: {error}")
        return jsonify({'error': 'Forbidden'}), 403

