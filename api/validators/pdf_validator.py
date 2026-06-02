"""
PDF Validator - Validates uploaded PDF files
"""
from dataclasses import dataclass
from typing import Optional


@dataclass
class ValidationResult:
    """Result of PDF validation"""
    is_valid: bool
    error_message: Optional[str] = None


class PDFValidator:
    """Validates PDF file uploads"""

    def validate(self, file) -> ValidationResult:
        """
        Validate an uploaded PDF file.

        Args:
            file: File from Flask request.files

        Returns:
            ValidationResult with is_valid and optional error_message
        """
        if file is None:
            return ValidationResult(is_valid=False, error_message="No file provided")

        if not hasattr(file, 'filename') or file.filename == '':
            return ValidationResult(is_valid=False, error_message="Empty filename")

        if not self._is_pdf_extension(file.filename):
            return ValidationResult(
                is_valid=False,
                error_message="File must be a PDF"
            )

        if self._is_empty_file(file):
            return ValidationResult(
                is_valid=False,
                error_message="Empty file"
            )

        return ValidationResult(is_valid=True)

    def _is_pdf_extension(self, filename: str) -> bool:
        """Check if filename has .pdf extension"""
        return filename.lower().endswith('.pdf')

    def _is_empty_file(self, file) -> bool:
        """Check if file is empty"""
        file.seek(0, 2)
        size = file.tell()
        file.seek(0)
        return size == 0