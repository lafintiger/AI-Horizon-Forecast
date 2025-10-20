"""
LLM Helper Utilities for AI-Horizon

Provides robust utilities for working with LLM responses, including:
- JSON extraction from various response formats
- Error handling for malformed responses
- Markdown code block parsing
"""

import re
import json
from typing import Dict, Any, Optional
from aih.utils.logging import get_logger

logger = get_logger(__name__)


def extract_json_from_llm_response(content: str, context: str = "") -> Dict[str, Any]:
    """
    Robust JSON extraction from LLM responses.
    
    Handles multiple response formats:
    - Pure JSON
    - JSON in markdown code blocks (```json ... ```)
    - JSON embedded in explanatory text
    - Malformed responses with extra text
    
    Args:
        content: The raw LLM response content
        context: Optional context for better error messages (e.g., function name)
    
    Returns:
        Parsed JSON as dictionary
    
    Raises:
        ValueError: If no valid JSON can be extracted
    
    Examples:
        >>> extract_json_from_llm_response('{"key": "value"}')
        {'key': 'value'}
        
        >>> extract_json_from_llm_response('```json\\n{"key": "value"}\\n```')
        {'key': 'value'}
        
        >>> extract_json_from_llm_response('Here is the result: {"key": "value"}')
        {'key': 'value'}
    """
    if not content or not content.strip():
        error_msg = f"Empty response from LLM{f' in {context}' if context else ''}"
        logger.error(error_msg)
        raise ValueError(error_msg)
    
    content = content.strip()
    
    # Strategy 1: Try direct parsing first (fastest path for well-formed responses)
    try:
        result = json.loads(content)
        logger.debug(f"✅ Direct JSON parse successful{f' in {context}' if context else ''}")
        return result
    except json.JSONDecodeError as e:
        logger.debug(f"Direct parse failed: {e}, trying extraction strategies...")
    
    # Strategy 2: Extract from markdown code block (```json ... ``` or ``` ... ```)
    json_block_patterns = [
        r'```json\s*([\s\S]*?)\s*```',  # ```json ... ```
        r'```\s*([\s\S]*?)\s*```',       # ``` ... ```
    ]
    
    for pattern in json_block_patterns:
        match = re.search(pattern, content, re.DOTALL)
        if match:
            try:
                extracted = match.group(1).strip()
                result = json.loads(extracted)
                logger.debug(f"✅ Extracted JSON from markdown block{f' in {context}' if context else ''}")
                return result
            except json.JSONDecodeError:
                continue
    
    # Strategy 3: Find JSON object/array patterns in text
    # Look for balanced braces or brackets
    json_patterns = [
        # Object pattern: { ... }
        r'\{(?:[^{}]|(?:\{[^{}]*\}))*\}',
        # Array pattern: [ ... ]
        r'\[(?:[^\[\]]|(?:\[[^\[\]]*\]))*\]',
    ]
    
    for pattern in json_patterns:
        matches = re.finditer(pattern, content, re.DOTALL)
        for match in matches:
            try:
                candidate = match.group(0)
                result = json.loads(candidate)
                logger.debug(f"✅ Extracted JSON via pattern matching{f' in {context}' if context else ''}")
                return result
            except json.JSONDecodeError:
                continue
    
    # Strategy 4: Last resort - find first { to last } or first [ to last ]
    for start_char, end_char in [('{', '}'), ('[', ']')]:
        first_pos = content.find(start_char)
        last_pos = content.rfind(end_char)
        
        if first_pos != -1 and last_pos != -1 and last_pos > first_pos:
            try:
                candidate = content[first_pos:last_pos + 1]
                result = json.loads(candidate)
                logger.debug(f"✅ Extracted JSON via bracket positions{f' in {context}' if context else ''}")
                return result
            except json.JSONDecodeError:
                continue
    
    # All strategies failed
    error_msg = (
        f"Could not extract valid JSON from LLM response{f' in {context}' if context else ''}. "
        f"Response preview (first 300 chars): {content[:300]}"
    )
    logger.error(error_msg)
    raise ValueError(error_msg)


def safe_json_parse(content: str, fallback: Any = None, context: str = "") -> Optional[Dict[str, Any]]:
    """
    Safely parse JSON with fallback value on failure.
    
    Useful when you want to continue execution even if JSON parsing fails.
    
    Args:
        content: The content to parse
        fallback: Value to return if parsing fails (default: None)
        context: Optional context for logging
    
    Returns:
        Parsed JSON dict or fallback value
    
    Examples:
        >>> safe_json_parse('{"key": "value"}')
        {'key': 'value'}
        
        >>> safe_json_parse('invalid json', fallback={})
        {}
    """
    try:
        return extract_json_from_llm_response(content, context)
    except ValueError as e:
        logger.warning(f"JSON parsing failed{f' in {context}' if context else ''}: {e}, using fallback")
        return fallback


def validate_json_structure(data: Dict[str, Any], required_keys: list, context: str = "") -> bool:
    """
    Validate that parsed JSON contains required keys.
    
    Args:
        data: The parsed JSON dictionary
        required_keys: List of required key names
        context: Optional context for error messages
    
    Returns:
        True if all required keys present
    
    Raises:
        ValueError: If required keys are missing
    
    Examples:
        >>> validate_json_structure({'name': 'test', 'value': 1}, ['name', 'value'])
        True
        
        >>> validate_json_structure({'name': 'test'}, ['name', 'value'])
        ValueError: Missing required keys: ['value']
    """
    if not isinstance(data, dict):
        error_msg = f"Expected dict, got {type(data).__name__}{f' in {context}' if context else ''}"
        logger.error(error_msg)
        raise ValueError(error_msg)
    
    missing_keys = [key for key in required_keys if key not in data]
    
    if missing_keys:
        error_msg = f"Missing required keys: {missing_keys}{f' in {context}' if context else ''}"
        logger.error(error_msg)
        raise ValueError(error_msg)
    
    return True


# Convenience function for common pattern: extract JSON and validate
def extract_and_validate_json(
    content: str,
    required_keys: list = None,
    context: str = ""
) -> Dict[str, Any]:
    """
    Extract JSON from LLM response and optionally validate structure.
    
    Combines extraction and validation in one call.
    
    Args:
        content: The raw LLM response
        required_keys: Optional list of required keys to validate
        context: Optional context for error messages
    
    Returns:
        Validated JSON dictionary
    
    Raises:
        ValueError: If extraction or validation fails
    """
    result = extract_json_from_llm_response(content, context)
    
    if required_keys:
        validate_json_structure(result, required_keys, context)
    
    return result


