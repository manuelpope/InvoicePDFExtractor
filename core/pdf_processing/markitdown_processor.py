"""
PDF Processor using MarkItDown - Robust extraction prioritizing completeness
MarkItDown converts PDFs to Markdown preserving structure (tables, headers, lists)
"""
import logging
import re
import tempfile
from pathlib import Path
from typing import List

from markitdown import MarkItDown

from core.models import ExtractedPDF, PDFPage

logger = logging.getLogger(__name__)


class MarkItDownPDFProcessor:
    """
    PDF processor using MarkItDown for robust structure-preserving extraction.
    Prioritizes completeness over speed - may be slower but extracts more content.
    """

    def __init__(self, config: dict = None):
        self.config = config or {}
        self.max_pages = self.config.get('pdf_max_pages', 50)
        self._md = None

    def _get_markitdown(self) -> MarkItDown:
        if self._md is None:
            self._md = MarkItDown(enable_plugins=False)
        return self._md

    def extract(self, pdf_path: str) -> ExtractedPDF:
        path = Path(pdf_path)
        if not path.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")

        logger.info(f"MarkItDown extracting: {pdf_path}")

        md = self._get_markitdown()
        result = md.convert(str(path))

        text = result.text_content or ""
        full_text = text.strip()

        pages = self._split_into_pages(full_text)

        logger.info(f"MarkItDown extracted {len(full_text)} chars from {len(pages)} pages")

        return ExtractedPDF(
            total_pages=len(pages),
            pages=pages,
            full_text=full_text,
            text_length=len(full_text),
            metadata={"parser": "markitdown", "markup": "markdown"}
        )

    def extract_bytes(self, pdf_bytes: bytes) -> ExtractedPDF:
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as tmp:
            tmp.write(pdf_bytes)
            tmp_path = tmp.name

        try:
            return self.extract(tmp_path)
        finally:
            Path(tmp_path).unlink(missing_ok=True)

    def _split_into_pages(self, text: str) -> List[PDFPage]:
        """Split markdown text into pages based on page markers or section headers."""
        pages = []
        lines = text.split('\n')
        current_page_lines = []
        page_num = 1

        for line in lines:
            if self._is_page_break(line):
                if current_page_lines:
                    pages.append(PDFPage(
                        page_number=page_num,
                        text='\n'.join(current_page_lines),
                        tables=self._extract_tables_from_text('\n'.join(current_page_lines))
                    ))
                    current_page_lines = []
                    page_num += 1
                    if page_num > self.max_pages:
                        break
            else:
                current_page_lines.append(line)

        if current_page_lines and page_num <= self.max_pages:
            pages.append(PDFPage(
                page_number=page_num,
                text='\n'.join(current_page_lines),
                tables=self._extract_tables_from_text('\n'.join(current_page_lines))
            ))

        if not pages:
            pages.append(PDFPage(page_number=1, text=text, tables=[]))

        return pages

    def _is_page_break(self, line: str) -> bool:
        """Detect page breaks in markdown (---, page markers, etc.)"""
        stripped = line.strip()
        if stripped in ['---', '***', '___', '--page--', '-- PÁGINA --', '--PAGE--']:
            return True
        if re.match(r'^={3,}$', stripped) or re.match(r'^-{3,}$', stripped):
            return True
        return False

    def _extract_tables_from_text(self, text: str) -> List[List[List[str]]]:
        """Extract tables from markdown text."""
        tables = []
        in_table = False
        current_table = []
        header = []

        for line in text.split('\n'):
            line = line.strip()
            if not line:
                if in_table and current_table:
                    if header:
                        tables.append(current_table)
                    current_table = []
                    header = []
                    in_table = False
                continue

            if line.startswith('|') and line.endswith('|'):
                cells = [c.strip() for c in line.split('|')[1:-1]]
                if all(c.replace('-', '').replace(':', '') == '' for c in cells):
                    continue

                if not in_table:
                    in_table = True
                    header = cells
                    current_table = []
                else:
                    current_table.append(cells)
            else:
                if in_table and current_table:
                    if header:
                        tables.append(current_table)
                    current_table = []
                    header = []
                    in_table = False

        if in_table and current_table and header:
            tables.append(current_table)

        return tables