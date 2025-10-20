"""
Custom Jinja2 filters for templates.
"""

import json


def from_json_filter(value):
    """
    Convert JSON string to Python object.
    
    Args:
        value: JSON string to parse
        
    Returns:
        Parsed Python object or empty dict on error
    """
    if not value:
        return {}
    try:
        return json.loads(value)
    except (ValueError, TypeError):
        return {}


def register_filters(app):
    """
    Register custom Jinja2 filters with the Flask app.
    
    Args:
        app: Flask application instance
    """
    app.jinja_env.filters['from_json'] = from_json_filter


