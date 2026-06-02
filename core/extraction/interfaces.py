"""
Extraction Interfaces - Abstract base classes for dependency inversion
"""
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.models import ExtractedPDF, LLMGenerationResult
    from pydantic import BaseModel


class PDFProcessorInterface(ABC):
    """Abstract interface for PDF processing implementations"""

    @abstractmethod
    def extract(self, pdf_path: str) -> "ExtractedPDF":
        """
        Extract text and structure from a PDF file.

        Args:
            pdf_path: Path to PDF file

        Returns:
            ExtractedPDF with pages, text, and metadata

        Raises:
            FileNotFoundError: If PDF file does not exist
            ValueError: If PDF cannot be extracted
        """
        pass

    @abstractmethod
    def extract_bytes(self, pdf_bytes: bytes) -> "ExtractedPDF":
        """
        Extract text and structure from PDF bytes.

        Args:
            pdf_bytes: PDF content as bytes

        Returns:
            ExtractedPDF with pages, text, and metadata

        Raises:
            ValueError: If PDF cannot be extracted
        """
        pass


class LLMClientInterface(ABC):
    """Abstract interface for LLM client implementations"""

    @abstractmethod
    def generate(
        self,
        prompt: str,
        system_prompt: str = None,
        max_tokens: int = 2048,
        temperature: float = 0.1,
        stop: list = None
    ) -> "LLMGenerationResult":
        """
        Generate text completion.

        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            stop: Stop strings

        Returns:
            LLMGenerationResult with generated text and metadata
        """
        pass

    @abstractmethod
    def health_check(self) -> bool:
        """
        Check if LLM service is available.

        Returns:
            True if service is healthy, False otherwise
        """
        pass

    @abstractmethod
    def get_model_name(self) -> str:
        """
        Get the model name being used.

        Returns:
            Model name string
        """
        pass

    @abstractmethod
    def generate_with_schema(
        self,
        prompt: str,
        response_model: "type[BaseModel]",
        system_prompt: str = None,
        max_tokens: int = 4096,
        temperature: float = 0.1
    ) -> "LLMGenerationResult":
        """
        Generate structured output into a Pydantic model.

        Args:
            prompt: User prompt
            response_model: Pydantic model class for structured output
            system_prompt: Optional system prompt
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature

        Returns:
            LLMGenerationResult with parsed_object set to validated model instance
        """
        pass