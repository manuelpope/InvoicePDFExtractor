"""
Extractions CRUD Route - List, Get, Delete extractions
"""
from flask import Blueprint, request
from api.builders import ResponseBuilder


def create_extractions_blueprint(store):
    """
    Create extractions blueprint with injected store.

    Args:
        store: MemoryStore instance

    Returns:
        Blueprint for extraction CRUD endpoints
    """
    bp = Blueprint('extractions', __name__)

    @bp.route('/extractions', methods=['GET'])
    def list_extractions():
        """
        List all extraction processes
        ---
        tags:
          - CRUD
        parameters:
          - in: query
            name: status
            type: string
            required: false
            description: Filter by status (success, failed, pending)
        responses:
          200:
            description: List of extraction processes
        """
        status_filter = request.args.get('status')

        if status_filter:
            processes = store.list_by_status(status_filter)
        else:
            processes = store.list_all()

        return ResponseBuilder.success({
            'count': len(processes),
            'extractions': [
                {
                    'id': p.id,
                    'created_at': p.created_at.isoformat(),
                    'status': p.status,
                    'filename': p.filename,
                    'invoice_number': p.invoice_number,
                    'confidence_score': p.confidence_score,
                    'processing_time_ms': p.processing_time_ms,
                    'error_message': p.error_message
                }
                for p in processes
            ]
        })

    @bp.route('/extractions/<extraction_id>', methods=['GET'])
    def get_extraction(extraction_id: str):
        """
        Get extraction process details
        ---
        tags:
          - CRUD
        parameters:
          - in: path
            name: extraction_id
            type: string
            required: true
        responses:
          200:
            description: Extraction details
          404:
            description: Not found
        """
        process = store.get(extraction_id)

        if not process:
            return ResponseBuilder.not_found('Extraction')

        return ResponseBuilder.success({
            'id': process.id,
            'created_at': process.created_at.isoformat(),
            'status': process.status,
            'filename': process.filename,
            'confidence_score': process.confidence_score,
            'processing_time_ms': process.processing_time_ms,
            'data': process.extraction_data,
            'error_message': process.error_message
        })

    @bp.route('/extractions/<extraction_id>', methods=['DELETE'])
    def delete_extraction(extraction_id: str):
        """
        Delete an extraction process
        ---
        tags:
          - CRUD
        parameters:
          - in: path
            name: extraction_id
            type: string
            required: true
        responses:
          200:
            description: Deleted successfully
          404:
            description: Not found
        """
        deleted = store.delete(extraction_id)

        if not deleted:
            return ResponseBuilder.not_found('Extraction')

        return ResponseBuilder.success({
            'message': f'Extraction {extraction_id} deleted'
        })

    return bp