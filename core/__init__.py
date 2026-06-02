"""
Core package - PDF extraction and LLM inference for invoice processing
"""
from core.models import (
    PDFPage,
    ExtractedPDF,
    LLMGenerationResult,
    ExtractedInvoice,
    Vendor,
    Customer,
    LineItem,
    BankInfo,
    ExtractionResponse,
    BatchExtractionResponse,
    ExtractionProcessResponse,
    ExtractionDetailResponse,
    HealthResponse,
)
from core.extraction import ExtractionService, PDFProcessorFactory, PDFProcessorInterface
from core.llm_client import (
    LLMClientInterface,
    create_llm_client,
    LiteLLMClient,
    OllamaClient,
    OllamaNativeClient,
    OpenAICompatibleClient,
)
from core.pdf_processing import PDFProcessor, MarkItDownPDFProcessor, clean_pdf_text, clean_markitdown_text
from core.parsing import JSONParser
from core.confidence import calculate_confidence, get_confidence_level

__all__ = [
    'PDFPage',
    'ExtractedPDF',
    'LLMGenerationResult',
    'ExtractedInvoice',
    'Vendor',
    'Customer',
    'LineItem',
    'BankInfo',
    'ExtractionResponse',
    'BatchExtractionResponse',
    'ExtractionProcessResponse',
    'ExtractionDetailResponse',
    'HealthResponse',
    'ExtractionService',
    'PDFProcessorFactory',
    'PDFProcessorInterface',
    'LLMClientInterface',
    'create_llm_client',
    'LiteLLMClient',
    'OllamaClient',
    'OllamaNativeClient',
    'OpenAICompatibleClient',
    'PDFProcessor',
    'MarkItDownPDFProcessor',
    'clean_pdf_text',
    'clean_markitdown_text',
    'JSONParser',
    'calculate_confidence',
    'get_confidence_level',
]