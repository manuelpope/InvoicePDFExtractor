"""
Backward compatibility - redirects to new structure
"""
from core.pdf_processing.pdf_processor import PDFProcessor
from core.pdf_processing.text_cleaner import clean_pdf_text

__all__ = ['PDFProcessor', 'clean_pdf_text']