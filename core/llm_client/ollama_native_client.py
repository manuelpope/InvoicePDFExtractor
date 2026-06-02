"""
LLM Client - Native Ollama SDK implementation
Uses official 'ollama' library with structured output support
"""
import time
import logging
from typing import Optional, List, Dict, Any, Type, TYPE_CHECKING

from ollama import chat as ollama_chat

from core.models import LLMGenerationResult
from .base import LLMClientInterface, extract_json_from_text

if TYPE_CHECKING:
    from pydantic import BaseModel

logger = logging.getLogger(__name__)


class OllamaNativeClient(LLMClientInterface):
    """
    HTTP client using official Ollama Python SDK.
    Supports structured outputs via format parameter.
    """

    def __init__(self, config: dict = None):
        self.config = config or {}
        server_config = self.config.get('llm_server', {})

        self.model = server_config.get('model_name', 'gpt-oss:20b-128k')
        self.temperature = server_config.get('temperature', 0.1)
        self.top_p = server_config.get('top_p', 0.95)
        self.top_k = server_config.get('top_k', 40)
        self.repeat_penalty = server_config.get('repeat_penalty', 1.1)
        self.timeout = server_config.get('timeout', 300)

    def generate(
        self,
        prompt: str,
        system_prompt: str = None,
        max_tokens: int = 2048,
        temperature: float = None,
        stop: List[str] = None,
        image_base64: str = None
    ) -> LLMGenerationResult:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        content = prompt
        if image_base64:
            content = [
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{image_base64}"}},
                {"type": "text", "text": prompt}
            ]
        messages.append({"role": "user", "content": content})

        start_time = time.time()

        try:
            response = ollama_chat(
                model=self.model,
                messages=messages,
                format='',
                options={
                    "temperature": temperature or self.temperature,
                    "top_p": self.top_p,
                    "top_k": self.top_k,
                    "repeat_penalty": self.repeat_penalty,
                    "num_predict": max_tokens,
                    "stop": stop if stop else None
                }
            )
        except Exception as e:
            raise RuntimeError(f"LLM request failed: {e}")

        duration_ms = (time.time() - start_time) * 1000

        text = response.message.content or ''
        finish_reason = response.done_reason if hasattr(response, 'done_reason') and response.done_reason else 'stop'
        tokens_generated = response.eval_count if hasattr(response, 'eval_count') and response.eval_count else 0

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
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        start_time = time.time()

        try:
            response = ollama_chat(
                model=self.model,
                messages=messages,
                format=response_model.model_json_schema(),
                options={
                    "temperature": temperature if temperature is not None else 0,
                    "num_predict": max_tokens,
                    "stop": None
                }
            )
        except Exception as e:
            raise RuntimeError(f"Structured output request failed: {e}")

        duration_ms = (time.time() - start_time) * 1000

        text = response.message.content or ''
        finish_reason = response.done_reason if hasattr(response, 'done_reason') and response.done_reason else 'stop'
        tokens_generated = response.eval_count if hasattr(response, 'eval_count') and response.eval_count else 0

        try:
            parsed_object = response_model.model_validate_json(text)
        except Exception as e:
            logger.warning(f"Failed to parse structured output: {e}")
            parsed_object = None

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
            ollama_chat(
                model=self.model,
                messages=[{"role": "user", "content": "hi"}],
                options={"num_predict": 5}
            )
            return True
        except Exception:
            return False

    def get_model_name(self) -> str:
        return self.model