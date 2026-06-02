"""
LLM Client - Optimized LiteLLM implementation for local llama.cpp server
Features: retry logic, better timeout handling, robust error recovery
"""
import time
import logging
from typing import Optional, List, Dict, Any, Type, TYPE_CHECKING
import os
from functools import wraps

import litellm
from litellm import completion

from core.models import LLMGenerationResult
from .base import LLMClientInterface, extract_json_from_text

if TYPE_CHECKING:
    from pydantic import BaseModel

logger = logging.getLogger(__name__)

os.environ["OPENAI_API_KEY"] = os.environ.get("OPENAI_API_KEY", "dummy-key-for-local")


def with_retry(max_retries: int = 2, base_delay: float = 1.0):
    """Decorator for retry logic with exponential backoff"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    if attempt < max_retries - 1:
                        delay = base_delay * (2 ** attempt)
                        logger.warning(f"Attempt {attempt + 1} failed: {e}, retrying in {delay}s...")
                        time.sleep(delay)
            raise last_exception
        return wrapper
    return decorator


class LiteLLMClient(LLMClientInterface):
    """
    Optimized LLM client using LiteLLM as proxy to local llama.cpp server.
    Features:
    - Automatic retries with exponential backoff
    - Better timeout handling
    - Robust error recovery
    - JSON extraction from malformed responses
    """

    def __init__(self, config: dict = None):
        self.config = config or {}
        server_config = self.config.get('llm_server', {})

        self.base_url = server_config.get('url', 'http://localhost:5000')
        self.model_name = server_config.get('model_name', 'Qwen3.6-35B-A3B-UD-Q3_K_S')

        self.temperature = server_config.get('temperature', 0.1)
        self.max_tokens = server_config.get('max_tokens', 4096)
        self.timeout = server_config.get('timeout', 120)
        self.max_retries = server_config.get('max_retries', 2)

        litellm.drop_params = True
        litellm.api_key = "dummy-key-for-local"

    @with_retry(max_retries=2, base_delay=2.0)
    def _make_completion(self, messages: List[Dict], **kwargs) -> Any:
        return completion(
            model=f"openai/{self.model_name}",
            messages=messages,
            api_base=self.base_url,
            timeout=self.timeout,
            **kwargs
        )

    def generate(
        self,
        prompt: str,
        system_prompt: str = None,
        max_tokens: int = 4096,
        temperature: float = None,
        stop: List[str] = None,
        image_base64: str = None
    ) -> LLMGenerationResult:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        if image_base64:
            content = [
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{image_base64}"}},
                {"type": "text", "text": prompt}
            ]
            messages.append({"role": "user", "content": content})
        else:
            messages.append({"role": "user", "content": prompt})

        start_time = time.time()

        try:
            response = self._make_completion(
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature if temperature is not None else self.temperature,
                stop=stop if stop else None
            )
        except Exception as e:
            logger.error(f"LLM request failed after retries: {e}")
            raise RuntimeError(f"LLM request failed: {e}")

        duration_ms = (time.time() - start_time) * 1000

        try:
            text = response.choices[0].message.content or ''
            finish_reason = response.choices[0].finish_reason or 'stop'
            tokens_generated = response.usage.completion_tokens if response.usage else 0
        except (KeyError, IndexError, AttributeError) as e:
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
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        start_time = time.time()

        try:
            response = self._make_completion(
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature if temperature is not None else 0
            )
        except Exception as e:
            logger.warning(f"Structured output request failed: {e}")
            return LLMGenerationResult(
                text="",
                duration_ms=(time.time() - start_time) * 1000,
                tokens_generated=0,
                finish_reason="error",
                parsed_object=None
            )

        duration_ms = (time.time() - start_time) * 1000

        try:
            text = response.choices[0].message.content or ''
            finish_reason = response.choices[0].finish_reason or 'stop'
            tokens_generated = response.usage.completion_tokens if response.usage else 0

            json_data = extract_json_from_text(text)
            if json_data is None:
                json_data = {}

            from pydantic import ValidationError
            parsed_object = response_model.model_validate(json_data)

        except (KeyError, IndexError, AttributeError, ValidationError) as e:
            logger.warning(f"Failed to parse structured output: {e}")
            parsed_object = None
            text = ""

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
            response = self._make_completion(
                messages=[{"role": "user", "content": "hi"}],
                max_tokens=5
            )
            return response.choices[0].message.content is not None
        except Exception:
            return False

    def get_model_name(self) -> str:
        return self.model_name