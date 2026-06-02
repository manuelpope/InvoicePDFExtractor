"""
JSON Parser Config Loader - Loads parsing configuration from YAML files
"""
import logging
from pathlib import Path
from typing import Dict, List, Optional

import yaml

logger = logging.getLogger(__name__)


class JSONParserConfig:
    """Configuration for JSON parsing behavior"""

    def __init__(
        self,
        code_block_patterns: Optional[List[str]] = None,
        json_start_pattern: str = "\\{",
        json_end_pattern: str = "\\}",
        use_last_brace: bool = True,
        fix_functions: Optional[List[str]] = None
    ):
        self.code_block_patterns = code_block_patterns or [
            r"^```json\s*",
            r"^```\s*",
            r"\s*```$"
        ]
        self.json_start_pattern = json_start_pattern
        self.json_end_pattern = json_end_pattern
        self.use_last_brace = use_last_brace
        self.fix_functions = fix_functions or [
            "fix_trailing_commas",
            "fix_single_quotes",
            "fix_control_chars"
        ]


class ConfigLoader:
    """Loads and caches parsing configurations from YAML"""

    _configs: Dict[str, JSONParserConfig] = {}
    _default_config: Optional[JSONParserConfig] = None
    _loaded: bool = False

    @classmethod
    def load(cls) -> Dict[str, JSONParserConfig]:
        """Load parsing configurations from parsing.yml"""
        if cls._loaded:
            return cls._configs

        config_path = Path(__file__).parent.parent.parent / "config" / "parsing.yml"
        if not config_path.exists():
            logger.debug(f"Parsing config not found at {config_path}, using defaults")
            cls._default_config = JSONParserConfig()
            cls._loaded = True
            return cls._configs

        try:
            with open(config_path, 'r') as f:
                data = yaml.safe_load(f)

            cls._default_config = cls._parse_config_entry(data.get('default', {}))

            for model_key, value in data.items():
                if model_key.startswith('_') or model_key == 'default':
                    continue

                extends = value.get('_extends')
                if extends and extends in cls._configs:
                    config_dict = cls._merge_config(cls._configs[extends].__dict__, value)
                else:
                    config_dict = value

                cls._configs[model_key] = cls._parse_config_entry(config_dict)

            if 'default' not in cls._configs:
                cls._default_config = JSONParserConfig()

        except Exception as e:
            logger.error(f"Failed to load parsing config: {e}")
            cls._default_config = JSONParserConfig()

        cls._loaded = True
        return cls._configs

    @classmethod
    def _parse_config_entry(cls, data: dict) -> JSONParserConfig:
        """Parse a config entry into JSONParserConfig"""
        code_blocks = []
        for cb in data.get('code_blocks', []):
            pattern = cb.get('pattern', '')
            if pattern:
                code_blocks.append(pattern)

        json_boundary = data.get('json_boundary', {})
        fixes = data.get('fixes', [])

        return JSONParserConfig(
            code_block_patterns=code_blocks or None,
            json_start_pattern=json_boundary.get('json_start_pattern', "\\{"),
            json_end_pattern=json_boundary.get('json_end_pattern', "\\}"),
            use_last_brace=json_boundary.get('use_last_brace', True),
            fix_functions=fixes or None
        )

    @classmethod
    def _merge_config(cls, base: dict, override: dict) -> dict:
        """Merge override config into base config"""
        result = base.copy()
        for key, value in override.items():
            if key == '_extends':
                continue
            if isinstance(value, dict) and key in result and isinstance(result[key], dict):
                result[key] = cls._merge_config(result[key], value)
            else:
                result[key] = value
        return result

    @classmethod
    def get_config(cls, model_name: Optional[str] = None) -> JSONParserConfig:
        """Get config for model, falling back to default"""
        cls.load()

        if not model_name:
            return cls._default_config or JSONParserConfig()

        for key in cls._configs:
            if key in model_name.lower():
                return cls._configs[key]

        return cls._default_config or JSONParserConfig()

    @classmethod
    def reset(cls) -> None:
        """Reset cached configs (useful for testing)"""
        cls._configs = {}
        cls._default_config = None
        cls._loaded = False