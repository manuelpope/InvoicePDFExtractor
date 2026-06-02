"""
Backward compatibility - redirects to new structure
"""
from core.pdf_processing.markitdown_processor import MarkItDownPDFProcessor
from core.pdf_processing.text_cleaner import clean_markitdown_text

__all__ = ['MarkItDownPDFProcessor', 'clean_markitdown_text']