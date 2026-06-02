"""
Invoice PDF Extractor - Configuration Module
Environment-based configuration for the extraction service
"""
import os
import logging
from pathlib import Path
from dataclasses import dataclass
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class Config:
    """Application configuration with environment variable support"""

    # Model settings
    model_path: str = os.getenv(
        "MODEL_PATH",
        "models/gemma-4-E4B-it-uncensored-heretic-Q4_K_M.gguf"
    )
    n_gpu_layers: int = int(os.getenv("N_GPU_LAYERS", "0"))  # 0 = CPU only
    context_size: int = int(os.getenv("CONTEXT_SIZE", "4096"))
    max_tokens: int = int(os.getenv("MAX_TOKENS", "2048"))
    n_threads: int = int(os.getenv("THREADS", "4"))

    # Extraction settings
    pdf_max_pages: int = int(os.getenv("PDF_MAX_PAGES", "50"))
    truncation_chars: int = int(os.getenv("TRUNCATION_CHARS", "8000"))

    # Server settings
    host: str = os.getenv("HOST", "0.0.0.0")
    port: int = int(os.getenv("PORT", "5000"))
    debug: bool = os.getenv("DEBUG", "false").lower() == "true"

    # Paths
    models_dir: Path = Path("models")
    upload_folder: Path = Path("uploads")
    temp_folder: Path = Path("temp")

    def __post_init__(self):
        """Ensure directories exist"""
        self.models_dir.mkdir(parents=True, exist_ok=True)
        self.upload_folder.mkdir(parents=True, exist_ok=True)
        self.temp_folder.mkdir(parents=True, exist_ok=True)

    def get_model_path(self) -> Optional[str]:
        """Get absolute path to model file"""
        if not self.model_path:
            return None
        path = Path(self.model_path)
        if path.is_absolute():
            return str(path) if path.exists() else None
        # Relative to project root
        project_root = Path(__file__).parent
        full_path = project_root / path
        return str(full_path) if full_path.exists() else None


# Global config instance
config = Config()


def load_config(config_path: str = None) -> dict:
    """
    Load configuration from YAML file.

    Args:
        config_path: Path to config file. Defaults to shared/config.yml

    Returns:
        Configuration dict
    """
    if config_path is None:
        config_path = str(Path(__file__).parent.parent / "shared" / "config.yml")

    try:
        import yaml
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        logger.info(f"Loaded config from: {config_path}")
        return config
    except Exception as e:
        logger.warning(f"Could not load config from {config_path}: {e}")
        logger.info("Using default configuration")
        return {
            "app": {
                "name": "Invoice PDF Extractor",
                "version": "1.1.0",
                "debug": False,
                "host": "0.0.0.0",
                "port": 5000,
            },
            "llm_server": {
                "provider": "ollama",
                "url": "http://localhost:11434",
                "model_name": "MFDoom/deepseek-coder-v2-tool-calling:16b",
                "timeout": 180,
            },
            "extraction": {
                "pdf_max_pages": 50,
                "truncation_chars": 8000,
                "pdf_processor": "markitdown",
            }
        }
