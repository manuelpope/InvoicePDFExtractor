"""
Response Builder - Helper for constructing standardized API responses
"""
from typing import Any, Optional


class ResponseBuilder:
    """Builds standardized HTTP responses"""

    @staticmethod
    def success(data: dict, status: int = 200) -> tuple[dict, int]:
        """
        Build a success response.

        Args:
            data: Response data
            status: HTTP status code (default 200)

        Returns:
            Tuple of (response_dict, status_code)
        """
        return {'success': True, **data}, status

    @staticmethod
    def created(data: dict, meta: Optional[dict] = None) -> tuple[dict, int]:
        """
        Build a creation success response.

        Args:
            data: Created resource data
            meta: Optional metadata (id, processing_time_ms, confidence_score)

        Returns:
            Tuple of (response_dict, status_code)
        """
        response = {'success': True}
        if meta:
            response.update(meta)
        response['data'] = data
        return response, 201

    @staticmethod
    def error(message: str, status: int = 422, meta: Optional[dict] = None) -> tuple[dict, int]:
        """
        Build an error response.

        Args:
            message: Error message
            status: HTTP status code (default 422)
            meta: Optional metadata (confidence_score, processing_time_ms)

        Returns:
            Tuple of (response_dict, status_code)
        """
        response = {'success': False, 'error': message}
        if meta:
            response.update(meta)
        return response, status

    @staticmethod
    def not_found(resource: str = "Resource") -> tuple[dict, int]:
        """Build a 404 not found response"""
        return {'success': False, 'error': f'{resource} not found'}, 404

    @staticmethod
    def bad_request(message: str) -> tuple[dict, int]:
        """Build a 400 bad request response"""
        return {'success': False, 'error': message}, 400

    @staticmethod
    def server_error(message: str = "Internal server error") -> tuple[dict, int]:
        """Build a 500 server error response"""
        return {'success': False, 'error': message}, 500