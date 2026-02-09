# Import all route blueprints
from .public import public_bp
from .admin import admin_bp
from .chc import chc_bp
from .api import api_bp

__all__ = ['public_bp', 'admin_bp', 'chc_bp', 'api_bp']