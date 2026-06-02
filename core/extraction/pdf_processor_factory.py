"""
PDF Processor Factory - Creates PDF processor instances based on configuration
"""
import logging
from typing import Optional

from core.extraction.interfaces import PDFProcessorInterface
from core.pdf_processing import PDFProcessor, MarkItDownPDFProcessor

logger = logging.getLogger(__name__)


class PDFProcessorFactory:
    """Factory for creating PDF processor instances with dependency injection"""

    _PROCESSORS = {
        'pdfplumber': PDFProcessor,
        'markitdown': MarkItDownPDFProcessor
    }

    @classmethod
    def create(
        cls,
        processor_type: Optional[str] = None,
        config: Optional[dict] = None
    ) -> PDFProcessorInterface:
        """
        Create a PDF processor instance based on configuration.

        Args:
            processor_type: Type of processor ('markitdown', 'pdfplumber')
                           If None, uses config or defaults to 'markitdown'
            config: Configuration dict

        Returns:
            PDFProcessorInterface implementation instance

        Raises:
            ValueError: If processor_type is not supported
        """
        config = config or {}
        extraction_config = config.get('extraction', {})

        if processor_type is None:
            processor_type = extraction_config.get('pdf_processor', 'markitdown')

        processor_class = cls._PROCESSORS.get(processor_type)

        if processor_class is None:
            logger.warning(f"Unknown processor type '{processor_type}', falling back to 'markitdown'")
            processor_class = cls._PROCESSORS.get('markitdown')

        if processor_class is None:
            raise ValueError(f"No PDF processor available for type: {processor_type}")

        logger.info(f"Creating {processor_class.__name__} for processor type: {processor_type}")
        return processor_class(extraction_config)

    @classmethod
    def register_processor(cls, name: str, processor_class: type):
        """
        Register a new PDF processor type.

        Args:
            name: Processor type name
            processor_class: Processor class implementing PDFProcessorInterface
        """
        if not issubclass(processor_class, PDFProcessorInterface):
            raise TypeError(f"{processor_class.__name__} must implement PDFProcessorInterface")
        cls._PROCESSORS[name] = processor_class