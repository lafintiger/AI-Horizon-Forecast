"""
Configuration management for Flask application.
"""

import os


class Config:
    """Base configuration class."""
    
    # Flask
    SECRET_KEY = os.environ.get('FLASK_SECRET_KEY', 'ai-horizon-default-secret-change-in-production')
    
    # Session
    PERMANENT_SESSION_LIFETIME = 28800  # 8 hours in seconds
    SESSION_TYPE = 'filesystem'
    
    # File Uploads
    UPLOAD_FOLDER = 'data/uploads'
    MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50MB
    ALLOWED_EXTENSIONS = {'txt', 'pdf', 'doc', 'docx', 'md', 'html'}
    
    # CSRF Protection
    WTF_CSRF_TIME_LIMIT = None  # No time limit for CSRF tokens
    WTF_CSRF_SSL_STRICT = False  # Allow non-HTTPS in development
    WTF_CSRF_CHECK_DEFAULT = False  # Manual control for API endpoints
    
    # Security Headers
    SECURITY_HEADERS = {
        'X-Content-Type-Options': 'nosniff',
        'X-Frame-Options': 'DENY',
        'X-XSS-Protection': '1; mode=block',
        'Strict-Transport-Security': 'max-age=31536000; includeSubDomains',
    }
    
    # CORS
    CORS_ORIGINS = '*'  # Configure appropriately for production
    
    # Database
    DATABASE_PATH = 'data/aih_database.db'
    
    # API Rate Limiting
    RATELIMIT_ENABLED = True
    RATELIMIT_DEFAULT = "100 per hour"
    RATELIMIT_STORAGE_URL = "memory://"


class DevelopmentConfig(Config):
    """Development configuration."""
    DEBUG = True
    TESTING = False


class ProductionConfig(Config):
    """Production configuration."""
    DEBUG = False
    TESTING = False
    WTF_CSRF_SSL_STRICT = True  # Require HTTPS in production


class TestingConfig(Config):
    """Testing configuration."""
    DEBUG = True
    TESTING = True
    WTF_CSRF_ENABLED = False  # Disable CSRF for testing


# Configuration dictionary
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}


