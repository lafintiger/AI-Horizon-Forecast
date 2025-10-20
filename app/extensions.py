"""
Flask extensions initialization.

This module centralizes all Flask extensions to avoid circular imports.
Extensions are created here but initialized in create_app().
"""

from flask_cors import CORS
from flask_wtf.csrf import CSRFProtect

# Create extension instances
cors = CORS()
csrf = CSRFProtect()


def init_extensions(app):
    """
    Initialize Flask extensions with the app instance.
    
    Args:
        app: Flask application instance
    """
    # Initialize CORS
    cors.init_app(app)
    
    # Initialize CSRF protection
    csrf.init_app(app)


