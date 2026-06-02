"""
Error Handlers - Generic Flask error handlers
"""
from flask import Flask, jsonify


def register_error_handlers(app: Flask) -> None:
    """Register generic error handlers for the Flask app"""

    @app.errorhandler(413)
    def request_entity_too_large(error):
        """Handle file too large error"""
        return jsonify({
            'success': False,
            'error': 'File too large'
        }), 413

    @app.errorhandler(404)
    def not_found(error):
        """Handle 404 errors"""
        return jsonify({
            'success': False,
            'error': 'Resource not found'
        }), 404

    @app.errorhandler(405)
    def method_not_allowed(error):
        """Handle method not allowed errors"""
        return jsonify({
            'success': False,
            'error': 'Method not allowed'
        }), 405

    @app.errorhandler(500)
    def internal_error(error):
        """Handle internal server errors"""
        return jsonify({
            'success': False,
            'error': 'Internal server error'
        }), 500