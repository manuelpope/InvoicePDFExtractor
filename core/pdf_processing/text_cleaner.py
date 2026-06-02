"""
Text Cleaning Utilities - Clean extracted PDF text for LLM processing
"""
import re


def clean_pdf_text(text: str) -> str:
    """
    Clean and normalize extracted PDF text.

    Args:
        text: Raw extracted text

    Returns:
        Cleaned text
    """
    text = re.sub(r'\s+', ' ', text)
    text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', text)
    text = text.replace('\r\n', '\n').replace('\r', '\n')
    text = text.strip()
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text


def clean_markitdown_text(text: str) -> str:
    """
    Clean and normalize text extracted from MarkItDown.
    MarkItDown outputs Markdown, which LLM understands well.
    """
    text = re.sub(r'\r\n', '\n', text)
    text = re.sub(r'\r', '\n', text)
    text = re.sub(r'\n{4,}', '\n\n\n', text)
    text = text.strip()
    return text