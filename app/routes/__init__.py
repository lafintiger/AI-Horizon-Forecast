"""
Route blueprints registration.

This module registers all Flask blueprints with the application.
Blueprints organize routes into logical modules for better maintainability.
"""

from flask import Flask
from aih.utils.auth import get_user_context


def register_blueprints(app: Flask):
    """
    Register all route blueprints with the Flask application.
    
    Args:
        app: Flask application instance
    """
    # Authentication routes
    from app.routes.auth import auth_bp
    app.register_blueprint(auth_bp)
    
    # Main page routes
    from app.routes.pages import pages_bp
    app.register_blueprint(pages_bp)
    
    # API routes
    from app.routes.api.status import status_api_bp
    app.register_blueprint(status_api_bp)
    
    from app.routes.api.cost import cost_api_bp
    app.register_blueprint(cost_api_bp)
    
    from app.routes.api.chat import chat_api_bp
    app.register_blueprint(chat_api_bp)
    
    from app.routes.api.collection import collection_api_bp
    app.register_blueprint(collection_api_bp)
    
    from app.routes.api.manual import manual_api_bp
    app.register_blueprint(manual_api_bp)
    
    from app.routes.api.reports import reports_api_bp
    app.register_blueprint(reports_api_bp)
    
    from app.routes.api.reprocess import reprocess_api_bp
    app.register_blueprint(reprocess_api_bp)
    
    from app.routes.api.analysis import analysis_api_bp
    app.register_blueprint(analysis_api_bp)
    
    # Entry management routes  
    from app.routes.entries import entries_bp
    app.register_blueprint(entries_bp)
    
    # from app.routes.api.collection import collection_api_bp
    # app.register_blueprint(collection_api_bp)
    
    # from app.routes.api.manual import manual_api_bp
    # app.register_blueprint(manual_api_bp)
    
    # from app.routes.api.analysis import analysis_api_bp
    # app.register_blueprint(analysis_api_bp)
    
    # from app.routes.api.reprocess import reprocess_api_bp
    # app.register_blueprint(reprocess_api_bp)
    
    # from app.routes.api.chat import chat_api_bp
    # app.register_blueprint(chat_api_bp)
    
    # from app.routes.api.reports import reports_api_bp
    # app.register_blueprint(reports_api_bp)
    
    # from app.routes.api.cost import cost_api_bp
    # app.register_blueprint(cost_api_bp)
    
    # Add user context processor to all templates
    @app.context_processor
    def inject_user_context():
        """Inject user authentication context into all templates."""
        return get_user_context()

