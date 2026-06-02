"""
LLM Client - OpenAI SDK implementation for Ollama and OpenAI-compatible servers
Uses OpenAI SDK with beta.chat.completions.parse() for structured outputs
"""
import time
import logging
from typing import Optional, List, Dict, Any, Type
from pathlib import Path

from openai import OpenAI
from pydantic import BaseModel

from core.models import LLMGenerationResult
from .base import LLMClientInterface

logger = logging.getLogger(__name__)


class OpenAICompatibleClient(LLMClientInterface):
    """
    HTTP client using OpenAI SDK for Ollama and OpenAI-compatible servers.
    Supports structured outputs via beta.chat.completions.parse().
    """

    def __init__(self, config: dict = None):
        self.config = config or {}
        server_config = self.config.get('llm_server', {})

        base_url = server_config.get('url', 'http://localhost:11434/v1')
        if not base_url.endswith('/v1'):
            base_url = base_url.rstrip('/') + '/v1'

        self.client = OpenAI(
            base_url=base_url,
            api_key=server_config.get('api_key', 'ollama'),
            timeout=server_config.get('timeout', 120)
        )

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
        """
        Generate text completion using OpenAI SDK.
        """
        temperature = temperature or self.temperature
        stop = stop or []

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        content = []
        if image_base64:
            content.append({
                "type": "image_url",
                "image_url": {"url": f"data:image/png;base64,{image_base64}"}
            })
        content.append({"type": "text", "text": prompt})
        messages.append({"role": "user", "content": content})

        start_time = time.time()

        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature,
                top_p=self.top_p,
                stop=stop if stop else None
            )

            message = response.choices[0].message
            text = message.content or ''
            finish_reason = response.choices[0].finish_reason or 'stop'
            tokens_generated = response.usage.completion_tokens if response.usage else 0

        except Exception as e:
            raise RuntimeError(f"LLM request failed: {e}")

        duration_ms = (time.time() - start_time) * 1000

        return LLMGenerationResult(
            text=text.strip(),
            duration_ms=duration_ms,
            tokens_generated=tokens_generated,
            finish_reason=finish_reason
        )

    def generate_with_schema(
        self,
        prompt: str,
        response_model: Type[BaseModel],
        system_prompt: str = None,
        max_tokens: int = 4096,
        temperature: float = None
    ) -> LLMGenerationResult:
        """
        Generate structured output using OpenAI beta.chat.completions.parse.
        Returns response automatically parsed into the Pydantic model.

        Args:
            prompt: User prompt
            response_model: Pydantic model class for structured output
            system_prompt: Optional system prompt
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature

        Returns:
            LLMGenerationResult with parsed_object set to the validated model
        """
        temperature = temperature or self.temperature

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        start_time = time.time()

        try:
            response = self.client.beta.chat.completions.parse(
                model=self.model_name,
                messages=messages,
                response_format=response_model,
                max_tokens=max_tokens,
                temperature=temperature
            )

            message = response.choices[0].message
            finish_reason = response.choices[0].finish_reason or 'stop'
            tokens_generated = response.usage.completion_tokens if response.usage else 0

            parsed_object = message.parsed

        except Exception as e:
            raise RuntimeError(f"Structured output request failed: {e}")

        duration_ms = (time.time() - start_time) * 1000

        return LLMGenerationResult(
            text=message.content or '',
            duration_ms=duration_ms,
            tokens_generated=tokens_generated,
            finish_reason=finish_reason,
            parsed_object=parsed_object
        )

    def extract_json(self, text: str) -> Optional[Dict[str, Any]]:
        from .base import extract_json_from_text
        return extract_json_from_text(text)

    def health_check(self) -> bool:
        try:
            self.client.models.list()
            return True
        except Exception:
            return False

    def get_model_name(self) -> str:
        return self.model_name