"""
Extraction Route - PDF extraction endpoint
"""
import logging
from flask import Blueprint, request, jsonify
from api.builders import ResponseBuilder
from api.services.extraction_service import ExtractionService

logger = logging.getLogger(__name__)


def create_extraction_blueprint(extraction_service: ExtractionService):
    """
    Create extraction blueprint with injected service.

    Args:
        extraction_service: ExtractionService instance

    Returns:
        Blueprint for extraction endpoints
    """
    bp = Blueprint('extraction', __name__)

    @bp.route('/extract', methods=['POST'])
    def extract_invoice():
        """
        Extract invoice data from uploaded PDF
        ---
        tags:
          - Extraction
        consumes:
          - multipart/form-data
        parameters:
          - in: formData
            name: file
            type: file
            required: true
            description: PDF invoice file
        responses:
          201:
            description: Extraction successful
          400:
            description: No file or invalid file
          422:
            description: Extraction failed
          500:
            description: Server error
        """
        if 'file' not in request.files:
            return ResponseBuilder.bad_request('No file provided')

        file = request.files['file']
        process = extraction_service.create_extraction(filename=file.filename)

        try:
            result = extraction_service.extract_from_file(file, process.id)

            if result.invoice:
                return ResponseBuilder.created(
                    data=result.invoice.model_dump(),
                    meta={
                        'id': process.id,
                        'confidence_score': result.confidence,
                        'processing_time_ms': result.processing_time_ms
                    }
                )
            return ResponseBuilder.error(
                message=result.error or 'Extraction failed',
                status=422,
                meta={
                    'id': process.id,
                    'confidence_score': result.confidence,
                    'processing_time_ms': result.processing_time_ms
                }
            )
        except Exception as e:
            # Log the full exception for the operator but DO NOT echo str(e)
            # to the client — it can leak file paths, library versions, or
            # internal config. A generic 500 keeps the API contract stable.
            logger.error(f"Extraction error: {e}", exc_info=True)
            return ResponseBuilder.server_error()

    return bp