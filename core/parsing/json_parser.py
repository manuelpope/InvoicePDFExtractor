"""
JSON Parser - Robust extraction of JSON from LLM responses
Uses config_loader for configuration and fixers for fixing malformed JSON
"""
import json
import logging
import re
from typing import Any, Dict, Optional

from core.parsing.config_loader import ConfigLoader, JSONParserConfig
from core.parsing.fixers import (
    fix_trailing_commas,
    fix_single_quotes,
    fix_control_chars,
    fix_markers,
    remove_thinking_blocks
)

logger = logging.getLogger(__name__)


class JSONParser:
    """
    Robust JSON parser with configurable behavior.
    Loads model-specific configuration from config/parsing.yml
    """

    _FIX_MAP = {
        "fix_trailing_commas": fix_trailing_commas,
        "fix_single_quotes": fix_single_quotes,
        "fix_control_chars": fix_control_chars,
        "fix_markers": fix_markers,
        "remove_thinking_blocks": remove_thinking_blocks,
    }

    def __init__(self, model_name: str = None):
        self.model_name = model_name
        self.config: JSONParserConfig = ConfigLoader.get_config(model_name)

    def parse(self, text: str) -> Optional[Dict[str, Any]]:
        """
        Parse JSON from LLM response text.

        Steps:
        1. Clean code blocks
        2. Extract JSON boundaries
        3. Apply configured fixes
        4. Parse JSON

        Args:
            text: Raw LLM response text

        Returns:
            Parsed JSON dict or None if parsing fails
        """
        if not text:
            logger.debug("Empty text passed to parse")
            return None

        original_text = text
        text = text.strip()

        logger.debug(f"JSONParser input ({len(text)} chars): {text[:100]}...")

        text = self._clean_code_blocks(text)
        text = self._extract_json(text)
        text = self._apply_fixes(text)

        result = self._try_parse(text)
        if result:
            logger.debug(f"Successfully parsed JSON ({len(result)} keys)")
        else:
            logger.debug(f"Failed to parse JSON from: {original_text[:200]}...")

        return result

    def _clean_code_blocks(self, text: str) -> str:
        """Remove code block markers"""
        for pattern in self.config.code_block_patterns:
            try:
                text = re.sub(pattern, '', text, flags=re.MULTILINE)
            except re.error as e:
                logger.warning(f"Invalid regex pattern '{pattern}': {e}")
        return text

    def _extract_json(self, text: str) -> str:
        """Extract JSON boundaries from text"""
        start_match = re.search(self.config.json_start_pattern, text)
        end_match = re.search(self.config.json_end_pattern, text)

        if start_match and end_match:
            start_idx = start_match.start()
            end_idx = end_match.end()

            if self.config.use_last_brace:
                candidates = list(re.finditer(self.config.json_end_pattern, text))
                if candidates:
                    end_idx = candidates[-1].end()

            json_text = text[start_idx:end_idx]
            logger.debug(f"Extracted JSON boundaries: [{start_idx}:{end_idx}]")
            return json_text

        logger.debug("No JSON boundaries found")
        return text

    def _apply_fixes(self, text: str) -> str:
        """Apply configured fix functions in order"""
        for fix_name in self.config.fix_functions:
            text = self._apply_fix(text, fix_name)
        return text

    def _apply_fix(self, text: str, fix_name: str) -> str:
        """Apply a single fix function"""
        fix_func = self._FIX_MAP.get(fix_name)
        if fix_func:
            text = fix_func(text)
            logger.debug(f"Applied fix '{fix_name}', result: {text[:50]}...")
        else:
            logger.warning(f"Unknown fix function: {fix_name}")
        return text

    def _try_parse(self, text: str) -> Optional[Dict[str, Any]]:
        """Attempt to parse text as JSON"""
        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            logger.debug(f"JSON parse failed: {e}")
            return None