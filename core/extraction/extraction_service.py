"""
Extraction Service - Orchestrates PDF extraction and LLM inference
"""
import logging
import time
from typing import Optional, Tuple

from core.extraction.interfaces import PDFProcessorInterface, LLMClientInterface
from core.models import ExtractedInvoice
from core.confidence import calculate_confidence, get_confidence_level
from core.parsing import JSONParser

logger = logging.getLogger(__name__)

INVOICE_SCHEMA = """{
  "invoice_number": "string|null",
  "invoice_date": "YYYY-MM-DD|null",
  "due_date": "YYYY-MM-DD|null",
  "vendor": {"name": "string|null", "address": "string|null", "tax_id": "string|null"},
  "customer": {"name": "string|null", "address": "string|null"},
  "line_items": [{"description": "string|null", "quantity": "float|null", "unit_price": "float|null", "total": "float|null"}],
  "subtotal": "float|null",
  "tax_amount": "float|null",
  "discount": "float|null",
  "total": "float|null",
  "currency": "string"
}"""


class ExtractionService:
    """
    Orchestrates PDF extraction and LLM inference.
    PDF -> LLM -> JSON -> Validation
    """

    def __init__(
        self,
        llm_client: LLMClientInterface,
        pdf_processor: PDFProcessorInterface,
        config: Optional[dict] = None
    ):
        self.config = config or {}
        llm_config = self.config.get('llm_server', {})

        self.llm_client = llm_client
        self.pdf_processor = pdf_processor
        self.truncation_chars = self.config.get('extraction', {}).get('truncation_chars', 8000)
        self.json_parser = JSONParser(model_name=llm_config.get('model_name', ''))

    def extract_from_file(self, pdf_path: str) -> Tuple[Optional[ExtractedInvoice], float, str]:
        """Extract invoice data from a PDF file."""
        return self._run_extraction(lambda: self.pdf_processor.extract(pdf_path))

    def extract_from_bytes(self, pdf_bytes: bytes) -> Tuple[Optional[ExtractedInvoice], float, str]:
        """Extract invoice data from PDF bytes."""
        return self._run_extraction(lambda: self.pdf_processor.extract_bytes(pdf_bytes))

    def _run_extraction(self, pdf_extractor) -> Tuple[Optional[ExtractedInvoice], float, str]:
        start_time = time.time()

        try:
            extracted_pdf = pdf_extractor()
        except FileNotFoundError as e:
            logger.error(f"PDF file not found: {e}")
            return None, 0.0, f"PDF file not found: {str(e)}"
        except ValueError as e:
            logger.error(f"PDF extraction failed: {e}")
            return None, 0.0, f"PDF extraction failed: {str(e)}"
        except Exception as e:
            logger.error(f"Unexpected error during PDF extraction: {e}")
            return None, 0.0, f"PDF extraction failed: {str(e)}"

        raw_text = extracted_pdf.full_text

        if len(raw_text) < 50:
            return None, 0.0, "PDF text too short or empty"

        logger.info(f"Extracted {len(raw_text)} chars from PDF ({extracted_pdf.total_pages} pages)")

        if len(raw_text) > self.truncation_chars:
            logger.warning(f"PDF text truncated from {len(raw_text)} to {self.truncation_chars}")
            raw_text = raw_text[:self.truncation_chars]

        invoice, confidence, error = self._extract_with_retry(raw_text)

        if invoice:
            invoice.raw_text_preview = raw_text[:200]

        duration_ms = (time.time() - start_time) * 1000

        if error:
            logger.error(f"Extraction failed after retries: {error}")
        else:
            logger.info(
                f"Extraction completed: confidence={confidence} "
                f"({get_confidence_level(confidence)}), "
                f"duration={duration_ms:.0f}ms"
            )

        return invoice, confidence, error

    def _extract_with_retry(self, raw_text: str, max_retries: int = 2) -> Tuple[Optional[ExtractedInvoice], float, str]:
        """Extract with simple prompt and retry logic."""
        for attempt in range(max_retries):
            invoice, confidence = self._try_simple_extraction(raw_text)
            if invoice and confidence >= 0.3:
                return invoice, confidence, ""

            if invoice:
                logger.warning(f"Low confidence ({confidence:.2f}), attempt {attempt + 1}/{max_retries}")

        for attempt in range(max_retries):
            invoice, confidence = self._try_manual_extraction(raw_text)
            if invoice:
                return invoice, confidence, ""

        return None, 0.0, "Failed to extract valid JSON after retries"

    def _try_simple_extraction(self, raw_text: str) -> Tuple[Optional[ExtractedInvoice], float]:
        """Try simple prompt extraction."""
        result = self._call_llm_simple(raw_text)
        if not result or not result.text:
            return None, 0.0

        json_data = self.json_parser.parse(result.text)
        if not json_data:
            return None, 0.0

        json_data['raw_text_preview'] = raw_text[:200]
        try:
            invoice = ExtractedInvoice(**json_data)
            confidence = calculate_confidence(invoice)
            return invoice, confidence
        except Exception as e:
            logger.warning(f"Simple extraction validation failed: {e}")
            return None, 0.0

    def _try_manual_extraction(self, raw_text: str) -> Tuple[Optional[ExtractedInvoice], float]:
        """Try manual prompt extraction."""
        result = self._call_llm(raw_text)
        if not result or not result.text:
            return None, 0.0

        json_data = self.json_parser.parse(result.text)
        if not json_data:
            return None, 0.0

        json_data['raw_text_preview'] = raw_text[:200]
        try:
            invoice = ExtractedInvoice(**json_data)
            confidence = calculate_confidence(invoice)
            return invoice, confidence
        except Exception as e:
            logger.warning(f"Manual extraction validation failed: {e}")
            return None, 0.0

    def _call_llm_simple(self, raw_text: str):
        """Simple prompt - ~2x faster."""
        system_prompt = "Sos un extractor de datos de facturas. Devolvé SOLO JSON válido sin texto adicional."
        user_prompt = f"{raw_text}\n\nPasalo a JSON con este formato:\n{INVOICE_SCHEMA}"

        return self.llm_client.generate(
            prompt=user_prompt,
            system_prompt=system_prompt,
            max_tokens=4096,
            temperature=0
        )

    def _call_llm(self, raw_text: str):
        """Manual prompt with explicit schema."""
        system_prompt = f"Sos un extractor de datos de facturas. Devolvé SOLO JSON válido sin texto adicional. Schema:\n{INVOICE_SCHEMA}"
        user_prompt = f"Extraé los datos de esta factura:\n\n{raw_text}\n\nDevolvé solo JSON:"

        return self.llm_client.generate(
            prompt=user_prompt,
            system_prompt=system_prompt,
            max_tokens=4096,
            temperature=0.1
        )

    def health_check(self) -> bool:
        """Check if LLM service is available."""
        return self.llm_client.health_check()