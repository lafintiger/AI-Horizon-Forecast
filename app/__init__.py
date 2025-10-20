"""
AI-Horizon Flask Application Factory

This module provides the application factory pattern for creating
the Flask application with all necessary configurations, extensions,
and blueprints registered.
"""

import os
from datetime import timedelta
from pathlib import Path
from flask import Flask
from flask_cors import CORS
from flask_wtf.csrf import CSRFProtect

from aih.utils.logging import get_logger

logger = get_logger(__name__)


def create_app(config=None):
    """
    Create and configure the Flask application.
    
    Args:
        config: Optional configuration dictionary
        
    Returns:
        Configured Flask application instance
    """
    # Create Flask app
    app = Flask(__name__,
                template_folder='../templates',
                static_folder='../static')
    
    # Load configuration
    app.config.from_object('app.config.Config')
    
    if config:
        app.config.update(config)
    
    # Security: Use environment-based secret key with secure fallback
    app.secret_key = os.environ.get('FLASK_SECRET_KEY', 'ai-horizon-status-server-secret-key-2025')
    if app.secret_key == 'ai-horizon-status-server-secret-key-2025':
        logger.warning("Using default secret key - set FLASK_SECRET_KEY environment variable for production")
    
    # Session configuration
    app.permanent_session_lifetime = timedelta(hours=8)
    
    # File upload configuration
    app.config['UPLOAD_FOLDER'] = 'data/uploads'
    app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB
    
    # Ensure upload directory exists
    Path(app.config['UPLOAD_FOLDER']).mkdir(parents=True, exist_ok=True)
    
    # Initialize extensions
    from app.extensions import init_extensions
    init_extensions(app)
    
    # Register Jinja2 filters
    from app.utils.filters import register_filters
    register_filters(app)
    
    # Register blueprints
    from app.routes import register_blueprints
    register_blueprints(app)
    
    # Register error handlers
    from app.utils.error_handlers import register_error_handlers
    register_error_handlers(app)
    
    # Add security headers
    @app.after_request
    def add_security_headers(response):
        """Add security headers to all responses."""
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['X-XSS-Protection'] = '1; mode=block'
        response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
        response.headers['Content-Security-Policy'] = "default-src 'self'; script-src 'self' 'unsafe-inline' cdnjs.cloudflare.com; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'"
        return response
    
    # Force HTTPS in production
    @app.before_request
    def force_https():
        """Redirect HTTP to HTTPS in production environment."""
        from flask import request, redirect
        if not request.is_secure and request.headers.get('X-Forwarded-Proto') != 'https':
            # Only redirect if not in development mode and not running on localhost
            is_dev = (os.environ.get('FLASK_ENV') == 'development' or 
                     'localhost' in request.host or 
                     '127.0.0.1' in request.host)
            if not is_dev:
                return redirect(request.url.replace('http://', 'https://', 1), code=301)
    
    logger.info("Flask application created successfully")
    
    return app


