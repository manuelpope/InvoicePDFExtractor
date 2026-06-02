"""
PDF Processor - Extract text from PDF invoices using pdfplumber/pymupdf
"""
import io
import logging
from pathlib import Path
from typing import Optional

from core.models import ExtractedPDF, PDFPage

logger = logging.getLogger(__name__)


class PDFProcessor:
    """
    PDF processor using pdfplumber with pymupdf fallback.
    Extracts text and tables from PDF invoices.
    """

    def __init__(self, config: dict = None):
        self.config = config or {}
        self.max_pages = self.config.get('pdf_max_pages', 50)
        self._pdfplumber = None
        self._pymupdf = None

    def _get_pdfplumber(self):
        if self._pdfplumber is None:
            try:
                import pdfplumber
                self._pdfplumber = pdfplumber
            except ImportError:
                logger.warning("pdfplumber not installed, using fallback")
                return None
        return self._pdfplumber

    def _get_pymupdf(self):
        if self._pymupdf is None:
            try:
                import pymupdf
                self._pymupdf = pymupdf
            except ImportError:
                logger.warning("PyMuPDF not installed")
                return None
        return self._pymupdf

    def extract(self, pdf_path: str) -> ExtractedPDF:
        path = Path(pdf_path)
        if not path.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")

        result = self._extract_with_backend('pdfplumber', pdf_path, is_bytes=False)
        if result and result.text_length > 100:
            return result

        result = self._extract_with_backend('pymupdf', pdf_path, is_bytes=False)
        if result and result.text_length > 100:
            return result

        raise ValueError(f"Could not extract text from PDF: {pdf_path}")

    def extract_bytes(self, pdf_bytes: bytes) -> ExtractedPDF:
        result = self._extract_with_backend('pdfplumber', pdf_bytes, is_bytes=True)
        if result and result.text_length > 100:
            return result

        result = self._extract_with_backend('pymupdf', pdf_bytes, is_bytes=True)
        if result and result.text_length > 100:
            return result

        raise ValueError("Could not extract text from PDF bytes")

    def _extract_with_backend(self, backend: str, source, is_bytes: bool) -> Optional[ExtractedPDF]:
        if backend == 'pdfplumber':
            parser = self._get_pdfplumber()
            if parser is None:
                return None
            extract_fn = self._extract_pages_pdfplumber if not is_bytes else self._extract_pages_pdfplumber_bytes
        else:
            parser = self._get_pymupdf()
            if parser is None:
                return None
            extract_fn = self._extract_pages_pymupdf if not is_bytes else self._extract_pages_pymupdf_bytes

        try:
            return extract_fn(source, backend)
        except Exception as e:
            logger.error(f"{backend} extraction failed: {e}")
            return None

    def _extract_pages_pdfplumber(self, pdf_path: str, backend: str) -> ExtractedPDF:
        pages = []
        full_text_parts = []
        with self._pdfplumber.open(pdf_path) as pdf:
            for i, page in enumerate(pdf.pages[:self.max_pages]):
                page_text = page.extract_text() or ""
                tables = page.extract_tables()
                pages.append(PDFPage(page_number=i + 1, text=page_text, tables=tables))
                full_text_parts.append(page_text)
        return self._build_extracted_pdf(pages, full_text_parts, backend)

    def _extract_pages_pdfplumber_bytes(self, pdf_bytes: bytes, backend: str) -> ExtractedPDF:
        pages = []
        full_text_parts = []
        with self._pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            for i, page in enumerate(pdf.pages[:self.max_pages]):
                page_text = page.extract_text() or ""
                tables = page.extract_tables()
                pages.append(PDFPage(page_number=i + 1, text=page_text, tables=tables))
                full_text_parts.append(page_text)
        return self._build_extracted_pdf(pages, full_text_parts, backend)

    def _extract_pages_pymupdf(self, pdf_path: str, backend: str) -> ExtractedPDF:
        import pymupdf
        pages = []
        full_text_parts = []
        with pymupdf.open(pdf_path) as doc:
            for i, page in enumerate(doc):
                if i >= self.max_pages:
                    break
                page_text = page.get_text()
                pages.append(PDFPage(page_number=i + 1, text=page_text, tables=[]))
                full_text_parts.append(page_text)
        return self._build_extracted_pdf(pages, full_text_parts, backend)

    def _extract_pages_pymupdf_bytes(self, pdf_bytes: bytes, backend: str) -> ExtractedPDF:
        import pymupdf
        pages = []
        full_text_parts = []
        with pymupdf.open(stream=pdf_bytes, filetype="pdf") as doc:
            for i, page in enumerate(doc):
                if i >= self.max_pages:
                    break
                page_text = page.get_text()
                pages.append(PDFPage(page_number=i + 1, text=page_text, tables=[]))
                full_text_parts.append(page_text)
        return self._build_extracted_pdf(pages, full_text_parts, backend)

    def _build_extracted_pdf(self, pages: list, full_text_parts: list, backend: str) -> ExtractedPDF:
        full_text = "\n\n".join(full_text_parts)
        return ExtractedPDF(
            total_pages=len(pages),
            pages=pages,
            full_text=full_text,
            text_length=len(full_text),
            metadata={"parser": backend}
        )