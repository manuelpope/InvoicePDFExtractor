import pytest
from core.parsing import (
    JSONParser,
    fix_trailing_commas,
    fix_single_quotes,
    fix_control_chars,
    fix_markers,
    remove_thinking_blocks
)


class TestFixerFunctions:

    def test_fix_trailing_commas_basic(self):
        assert fix_trailing_commas('{"a": 1, "b": 2,}') == '{"a": 1, "b": 2}'
        assert fix_trailing_commas('{"a": 1, "b": 2, }') == '{"a": 1, "b": 2 }'
        assert fix_trailing_commas('{"a": [1, 2,]}') == '{"a": [1, 2]}'

    def test_fix_trailing_commas_nested(self):
        assert fix_trailing_commas('{"nested": {"x": 1}}') == '{"nested": {"x": 1}}'

    def test_fix_trailing_commas_no_change(self):
        assert fix_trailing_commas('{"a": 1, "b": 2}') == '{"a": 1, "b": 2}'
        assert fix_trailing_commas('[1, 2, 3]') == '[1, 2, 3]'

    def test_fix_trailing_commas_empty(self):
        assert fix_trailing_commas('') == ''
        assert fix_trailing_commas('{}') == '{}'

    def test_fix_single_quotes_basic(self):
        assert fix_single_quotes("{'a': 1}") == '{"a": 1}'
        assert fix_single_quotes("{'name': 'test'}") == '{"name": "test"}'
        assert fix_single_quotes("{'nested': {'inner': 'value'}}") == '{"nested": {"inner": "value"}}'

    def test_fix_single_quotes_no_double_quotes(self):
        assert fix_single_quotes('{"a": 1}') == '{"a": 1}'
        assert fix_single_quotes('no quotes') == 'no quotes'

    def test_fix_single_quotes_empty(self):
        assert fix_single_quotes('') == ''

    def test_fix_control_chars_removes_control(self):
        assert fix_control_chars('hello\x00world') == 'helloworld'
        assert fix_control_chars('\x00\x01\x02') == ''
        assert fix_control_chars('text\x7Fmore') == 'textmore'

    def test_fix_control_chars_strips_tab_newline(self):
        assert fix_control_chars('line1\nline2') == 'line1line2'
        assert fix_control_chars('a\tb') == 'ab'

    def test_fix_control_chars_empty(self):
        assert fix_control_chars('') == ''

    def test_fix_markers_basic(self):
        assert fix_markers('```json\n{"a": 1}\n```') == '{"a": 1}'
        assert fix_markers('```\n{"a": 1}\n```') == '{"a": 1}'
        assert fix_markers('JSON\n{"a": 1}') == '{"a": 1}'

    def test_fix_markers_case_insensitive(self):
        assert fix_markers('```JSON\n{"a": 1}') == '{"a": 1}'
        assert fix_markers('json\n{"a": 1}') == '{"a": 1}'

    def test_fix_markers_no_change(self):
        assert fix_markers('{"a": 1}') == '{"a": 1}'
        assert fix_markers('plain text') == 'plain text'

    def test_fix_markers_empty(self):
        assert fix_markers('') == ''

    def test_remove_thinking_blocks_basic(self):
        assert remove_thinking_blocks('hello<think>inner thoughtsenda</think> world') == 'hello world'
        assert remove_thinking_blocks('start<think>thinkingenda</think> end') == 'start end'

    def test_remove_thinking_blocks_multiline(self):
        input_text = 'start<think>\nmulti\nline\nthink\nenda world</think> end'
        assert remove_thinking_blocks(input_text) == 'start end'

    def test_remove_thinking_blocks_no_change(self):
        assert remove_thinking_blocks('plain text') == 'plain text'
        assert remove_thinking_blocks('no thinking here') == 'no thinking here'

    def test_remove_thinking_blocks_empty(self):
        assert remove_thinking_blocks('') == ''

    def test_remove_thinking_blocks_multiple_blocks(self):
        assert remove_thinking_blocks('a<think>xaenda</think>b<think>ybenda</think>c') == 'abc'


class TestJSONParser:

    def setup_method(self):
        self.parser = JSONParser()

    def test_parse_valid_json(self):
        result = self.parser.parse('{"a": 1, "b": 2}')
        assert result == {"a": 1, "b": 2}

    def test_parse_json_with_code_block(self):
        result = self.parser.parse('```json\n{"a": 1}\n```')
        assert result == {"a": 1}

    def test_parse_json_with_thinking_block(self):
        result = self.parser.parse('hello<think>thinkingenda</think>{"a": 1}')
        assert result == {"a": 1}

    def test_parse_json_with_single_quotes(self):
        result = self.parser.parse("{'a': 1}")
        assert result == {"a": 1}

    def test_parse_json_with_trailing_comma(self):
        result = self.parser.parse('{"a": 1,}')
        assert result == {"a": 1}

    def test_parse_json_with_control_chars(self):
        result = self.parser.parse('{"a": 1\x00}')
        assert result == {"a": 1}

    def test_parse_complex_json(self):
        text = '''
        ```json
        {
            "invoice_id": "INV-001",
            "total": 150.00,
            "items": [{"name": "Item 1", "qty": 2}]
        }
        ```
        '''
        result = self.parser.parse(text)
        assert result == {
            "invoice_id": "INV-001",
            "total": 150.00,
            "items": [{"name": "Item 1", "qty": 2}]
        }

    def test_parse_empty_text(self):
        result = self.parser.parse('')
        assert result is None

    def test_parse_none_text(self):
        result = self.parser.parse(None)
        assert result is None

    def test_parse_invalid_json(self):
        result = self.parser.parse('not json at all')
        assert result is None

    def test_parse_nested_json(self):
        result = self.parser.parse('{"outer": {"inner": {"deep": "value"}}}')
        assert result == {"outer": {"inner": {"deep": "value"}}}

    def test_parse_json_with_unicode(self):
        result = self.parser.parse('{"unicode": "\u00e9\u00e8\u00ea"}')
        assert result == {"unicode": "\u00e9\u00e8\u00ea"}

    def test_parse_preserves_boolean_values(self):
        result = self.parser.parse('{"flag": true, "other": false}')
        assert result == {"flag": True, "other": False}

    def test_parse_preserves_null_values(self):
        result = self.parser.parse('{"nil": null}')
        assert result == {"nil": None}

    def test_parse_preserves_number_types(self):
        result = self.parser.parse('{"int": 42, "float": 3.14}')
        assert result == {"int": 42, "float": 3.14}

    def test_parse_preserves_arrays(self):
        result = self.parser.parse('{"arr": [1, 2, 3]}')
        assert result == {"arr": [1, 2, 3]}
