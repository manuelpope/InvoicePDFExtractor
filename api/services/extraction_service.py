"""
Extraction Service - Wrapper around core extraction with API-level concerns
"""
import tempfile
import os
import time
from dataclasses import dataclass
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from core.extraction import ExtractionService as CoreExtractionService

from api.validators import PDFValidator


@dataclass
class ExtractionResult:
    """Result of an extraction operation"""
    invoice: Optional[object]
    confidence: float
    processing_time_ms: float
    error: Optional[str] = None


class ExtractionService:
    """
    API-level extraction service.
    Wraps core extraction with file handling and validation.
    """

    def __init__(
        self,
        core_extraction: "CoreExtractionService",
        store,
        pdf_validator: Optional[PDFValidator] = None,
        temp_folder: str = "temp"
    ):
        self._core_extraction = core_extraction
        self._store = store
        self._pdf_validator = pdf_validator or PDFValidator()
        self._temp_folder = temp_folder

    def create_extraction(self, filename: str):
        """Create a new extraction record"""
        return self._store.create(filename=filename, status="pending")

    def extract_from_file(self, file, process_id: str) -> ExtractionResult:
        """
        Extract invoice data from an uploaded PDF file.

        Args:
            file: File from Flask request.files
            process_id: ID of the extraction record

        Returns:
            ExtractionResult with invoice, confidence, processing_time_ms, and error
        """
        validation = self._pdf_validator.validate(file)
        if not validation.is_valid:
            self._store.update(process_id, status="failed", error_message=validation.error_message)
            return ExtractionResult(
                invoice=None,
                confidence=0.0,
                processing_time_ms=0.0,
                error=validation.error_message
            )

        start_time = time.time()
        tmp_path = None
        try:
            tmp_path = self._save_to_temp(file)
            invoice, confidence, error = self._core_extraction.extract_from_file(tmp_path)
            processing_time_ms = (time.time() - start_time) * 1000

            if invoice:
                self._store.update(
                    process_id,
                    status="success",
                    invoice_number=invoice.invoice_number,
                    confidence_score=confidence,
                    processing_time_ms=processing_time_ms,
                    extraction_data=invoice.model_dump()
                )
            else:
                self._store.update(
                    process_id,
                    status="failed",
                    confidence_score=confidence,
                    processing_time_ms=processing_time_ms,
                    error_message=error
                )

            return ExtractionResult(
                invoice=invoice,
                confidence=confidence,
                processing_time_ms=processing_time_ms,
                error=error
            )
        finally:
            if tmp_path:
                self._cleanup_temp(tmp_path)

    def _save_to_temp(self, file) -> str:
        """Save uploaded file to temp location"""
        with tempfile.NamedTemporaryFile(
            suffix='.pdf',
            delete=False,
            dir=self._temp_folder
        ) as tmp:
            file.save(tmp.name)
            return tmp.name

    def _cleanup_temp(self, path: str) -> None:
        """Remove temp file"""
        try:
            os.unlink(path)
        except OSError:
            pass