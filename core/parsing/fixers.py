import re


def fix_trailing_commas(text: str) -> str:
    return re.sub(r',(\s*[}\]])', r'\1', text)


def fix_single_quotes(text: str) -> str:
    return text.replace("'", '"')


def fix_control_chars(text: str) -> str:
    return re.sub(r'[\x00-\x1F\x7F]', '', text)


def fix_markers(text: str) -> str:
    text = re.sub(r'```json\s*', '', text, flags=re.IGNORECASE)
    text = re.sub(r'```\s*', '', text)
    text = re.sub(r'^\s*JSON\s*', '', text, flags=re.IGNORECASE)
    return text.strip()


def remove_thinking_blocks(text: str) -> str:
    return re.sub(r'<think>.*?</think>', '', text, flags=re.DOTALL)
