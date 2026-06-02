"""
API Routes - HTTP endpoint handlers
"""
from .health import create_health_blueprint
from .extraction import create_extraction_blueprint
from .extractions import create_extractions_blueprint

__all__ = [
    'create_health_blueprint',
    'create_extraction_blueprint',
    'create_extractions_blueprint'
]