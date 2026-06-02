"""
LLM Client Factory - Creates client based on provider type
"""
from enum import Enum
from typing import Optional

from .base import LLMClientInterface
from .httpx_client import OpenAICompatibleClient
from .ollama_client import OllamaClient
from .ollama_native_client import OllamaNativeClient
from .litellm_client import LiteLLMClient


class LLMProvider(str, Enum):
    """Supported LLM providers"""
    OLLAMA = "ollama"
    OLLAMA_NATIVE = "ollama_native"
    LLAMA_CPP = "llama_cpp"
    OPENAI = "openai"
    LITELLM = "litellm"


def create_llm_client(config: dict) -> LLMClientInterface:
    """
    Factory function to create LLM client based on provider type.

    Args:
        config: Configuration dict with 'llm_server' settings

    Returns:
        LLMClientInterface implementation

    Raises:
        ValueError: If provider type is unknown
    """
    provider = config.get('llm_server', {}).get('provider', 'ollama').lower()

    if provider == LLMProvider.OLLAMA.value:
        return OllamaClient(config)
    elif provider == LLMProvider.OLLAMA_NATIVE.value:
        return OllamaNativeClient(config)
    elif provider == LLMProvider.LLAMA_CPP.value:
        return OpenAICompatibleClient(config)
    elif provider == LLMProvider.OPENAI.value:
        return OpenAICompatibleClient(config)
    elif provider == LLMProvider.LITELLM.value:
        return LiteLLMClient(config)
    else:
        raise ValueError(f"Unknown LLM provider: {provider}. Available: {[p.value for p in LLMProvider]}")