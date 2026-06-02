"""
LLM Client Base - Abstract interface and shared utilities
"""
import json
import re
from abc import ABC, abstractmethod
from typing import Optional, List, Dict, Any, TYPE_CHECKING

if TYPE_CHECKING:
    from core.models import LLMGenerationResult
    from pydantic import BaseModel


def extract_json_from_text(text: str) -> Optional[Dict[str, Any]]:
    """Parse JSON from generated text, handling common issues."""
    text = text.strip()
    if text.startswith('```'):
        lines = text.split('\n')
        text = '\n'.join(lines[1:])
        if text.endswith('```'):
            text = text[:-3]
        text = text.strip()

    json_start = text.find('{')
    json_end = text.rfind('}')

    if json_start != -1 and json_end != -1:
        text = text[json_start:json_end + 1]

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        text = fix_common_json_issues(text)
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return None


def fix_common_json_issues(text: str) -> str:
    """Fix trailing commas, single quotes, control chars."""
    text = re.sub(r',(\s*[}\]])', r'\1', text)
    text = text.replace("'", '"')
    text = re.sub(r'[\x00-\x1f]', '', text)
    return text


class LLMClientInterface(ABC):
    """
    Abstract base class for LLM clients.
    Implementations: LiteLLMClient, OllamaClient, OllamaNativeClient, etc.
    """

    @abstractmethod
    def generate(
        self,
        prompt: str,
        system_prompt: str = None,
        max_tokens: int = 2048,
        temperature: float = 0.1,
        stop: List[str] = None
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
    def extract_json(self, text: str) -> Optional[Dict[str, Any]]:
        """
        Parse JSON from generated text.

        Args:
            text: Text that should contain JSON

        Returns:
            Parsed JSON dict or None if parsing fails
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
        Generate structured output and parse directly into Pydantic model.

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