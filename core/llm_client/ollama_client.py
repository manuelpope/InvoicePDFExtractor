"""
LLM Client - Ollama implementation
Connects to Ollama API at localhost:11434
"""
import time
import logging
from typing import Optional, List, Dict, Any, Type, TYPE_CHECKING
import httpx

from core.models import LLMGenerationResult
from .base import LLMClientInterface, extract_json_from_text

if TYPE_CHECKING:
    from pydantic import BaseModel

logger = logging.getLogger(__name__)


class OllamaClient(LLMClientInterface):
    """
    HTTP client for Ollama API.
    Uses /api/chat endpoint (not OpenAI-compatible).
    Supports structured outputs via format parameter.
    """

    def __init__(self, config: dict = None):
        self.config = config or {}
        server_config = self.config.get('llm_server', {})

        self.base_url = server_config.get('url', 'http://localhost:11434')
        self.api_key = server_config.get('api_key', '')
        self.timeout = server_config.get('timeout', 180)

        self.model_name = server_config.get(
            'model_name',
            'qwen2.5-coder:7b'
        )

        self.temperature = server_config.get('temperature', 0.1)
        self.top_p = server_config.get('top_p', 0.95)
        self.top_k = server_config.get('top_k', 40)
        self.repeat_penalty = server_config.get('repeat_penalty', 1.1)

    def generate(
        self,
        prompt: str,
        system_prompt: str = None,
        max_tokens: int = 2048,
        temperature: float = None,
        stop: List[str] = None,
        image_base64: str = None
    ) -> LLMGenerationResult:
        temperature = temperature or self.temperature

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self.model_name,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature,
                "top_p": self.top_p,
                "top_k": self.top_k,
                "repeat_penalty": self.repeat_penalty,
                "num_predict": max_tokens,
            }
        }

        start_time = time.time()

        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(
                    f"{self.base_url}/api/chat",
                    json=payload
                )
                response.raise_for_status()
                data = response.json()

        except httpx.TimeoutException:
            raise RuntimeError(f"LLM request timed out after {self.timeout}s")
        except httpx.HTTPStatusError as e:
            raise RuntimeError(f"LLM HTTP error: {e.response.status_code} - {e.response.text}")
        except Exception as e:
            raise RuntimeError(f"LLM request failed: {e}")

        duration_ms = (time.time() - start_time) * 1000

        try:
            text = data.get('message', {}).get('content', '') or ''
            finish_reason = 'stop'
            if data.get('done_reason'):
                finish_reason = data['done_reason']
            tokens_generated = data.get('eval_count', 0)
        except (KeyError, IndexError) as e:
            raise RuntimeError(f"Invalid LLM response format: {e}")

        return LLMGenerationResult(
            text=text.strip(),
            duration_ms=duration_ms,
            tokens_generated=tokens_generated,
            finish_reason=finish_reason
        )

    def generate_with_schema(
        self,
        prompt: str,
        response_model: Type["BaseModel"],
        system_prompt: str = None,
        max_tokens: int = 4096,
        temperature: float = None
    ) -> LLMGenerationResult:
        """
        Generate structured output using Ollama's format parameter.
        The response is automatically validated against the Pydantic schema.
        """
        from pydantic import ValidationError

        temperature = temperature or self.temperature

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        schema = response_model.model_json_schema()

        payload = {
            "model": self.model_name,
            "messages": messages,
            "format": schema,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
            }
        }

        start_time = time.time()

        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(
                    f"{self.base_url}/api/chat",
                    json=payload
                )
                response.raise_for_status()
                data = response.json()

        except httpx.TimeoutException:
            raise RuntimeError(f"LLM request timed out after {self.timeout}s")
        except httpx.HTTPStatusError as e:
            raise RuntimeError(f"LLM HTTP error: {e.response.status_code} - {e.response.text}")
        except Exception as e:
            raise RuntimeError(f"LLM request failed: {e}")

        duration_ms = (time.time() - start_time) * 1000

        try:
            text = data.get('message', {}).get('content', '') or ''
            finish_reason = 'stop'
            if data.get('done_reason'):
                finish_reason = data['done_reason']
            tokens_generated = data.get('eval_count', 0)

            json_data = extract_json_from_text(text)
            if json_data is None:
                json_data = {}

            parsed_object = response_model.model_validate(json_data)

        except (KeyError, IndexError, ValidationError) as e:
            raise RuntimeError(f"Failed to parse structured output: {e}")

        return LLMGenerationResult(
            text=text.strip(),
            duration_ms=duration_ms,
            tokens_generated=tokens_generated,
            finish_reason=finish_reason,
            parsed_object=parsed_object
        )

    def extract_json(self, text: str) -> Optional[Dict[str, Any]]:
        return extract_json_from_text(text)

    def health_check(self) -> bool:
        try:
            with httpx.Client(timeout=5) as client:
                response = client.get(f"{self.base_url}/api/tags")
                return response.status_code == 200
        except Exception:
            return False

    def get_model_name(self) -> str:
        return self.model_name