"""
Health Route - Health check endpoint
"""
from flask import Blueprint, jsonify
from api.builders import ResponseBuilder
from api.services.health_service import HealthService


def create_health_blueprint(health_service: HealthService):
    """
    Create health blueprint with injected service.

    Args:
        health_service: HealthService instance

    Returns:
        Blueprint for health endpoints
    """
    bp = Blueprint('health', __name__)

    @bp.route('/health', methods=['GET'])
    def get_health():
        """
        Health check endpoint
        ---
        tags:
          - Health
        responses:
          200:
            description: Service health status
            schema:
              type: object
              properties:
                status:
                  type: string
                llm_available:
                  type: boolean
                model_name:
                  type: string
                extractions_count:
                  type: integer
                version:
                  type: string
                pdf_processor:
                  type: string
        """
        info = health_service.get_health()
        return jsonify({
            'status': info.status,
            'llm_available': info.llm_available,
            'model_name': info.model_name,
            'extractions_count': info.extractions_count,
            'version': info.version,
            'pdf_processor': info.pdf_processor
        })

    return bp