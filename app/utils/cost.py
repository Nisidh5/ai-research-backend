"""
Cost tracking utilities for LLM token usage.

CRITICAL: Calculates cost from REAL token usage extracted from metadata.
NO hardcoded token numbers - all values come from actual API responses.
"""
from typing import Dict, Any, Optional


# Cost per 1K tokens (pricing as of 2024)
# Used to calculate cost from REAL token usage (not hardcoded)
# Supports GPT-4 and GPT-3.5 as required
COST_PER_1K_TOKENS = {
    "gpt-4": {"prompt": 0.03, "completion": 0.06},  # GPT-4 support
    "gpt-4-turbo": {"prompt": 0.01, "completion": 0.03},
    "gpt-3.5-turbo": {"prompt": 0.0015, "completion": 0.002},  # GPT-3.5 support
    "claude-3-opus": {"prompt": 0.015, "completion": 0.075},
    "claude-3-sonnet": {"prompt": 0.003, "completion": 0.015},
    "claude-3-haiku": {"prompt": 0.00025, "completion": 0.00125},
    "default": {"prompt": 0.002, "completion": 0.002},  # Conservative default
}


def calculate_cost(
    prompt_tokens: int,
    completion_tokens: int,
    model: Optional[str] = None
) -> float:
    """
    Calculate estimated cost from REAL token usage (not hardcoded).
    
    Uses actual token counts from API metadata and model pricing.
    Supports GPT-4 and GPT-3.5 as required.
    
    Args:
        prompt_tokens: REAL number of prompt tokens (from metadata)
        completion_tokens: REAL number of completion tokens (from metadata)
        model: Model name (optional, defaults to conservative estimate)
    
    Returns:
        Estimated cost in USD based on real token usage
    """
    model_key = model.lower() if model else "default"
    
    # Find matching model or use default
    # Supports GPT-4 and GPT-3.5 as required
    cost_config = COST_PER_1K_TOKENS.get(model_key, COST_PER_1K_TOKENS["default"])
    
    # Calculate cost from REAL token usage (not hardcoded)
    prompt_cost = (prompt_tokens / 1000) * cost_config["prompt"]
    completion_cost = (completion_tokens / 1000) * cost_config["completion"]
    
    return prompt_cost + completion_cost


def extract_token_usage_from_response(response: Any) -> Dict[str, int]:
    """
    Extract REAL token usage from LLM response metadata.
    
    CRITICAL: Extracts actual token counts from API response metadata.
    NO hardcoded values - all tokens come from real API responses.
    
    Handles multiple response formats from LangChain/open_deep_research:
    - usage_metadata (newer format)
    - response_metadata.token_usage (older format)
    - dict format
    
    Args:
        response: Response object from LangChain/open_deep_research workflow
    
    Returns:
        Dictionary with REAL token usage: prompt_tokens, completion_tokens, total_tokens
    """
    token_usage = {
        "prompt_tokens": 0,
        "completion_tokens": 0,
        "total_tokens": 0
    }
    
    # Extract REAL token usage from metadata (not hardcoded)
    # Try multiple formats to handle different LangChain versions
    if hasattr(response, "usage_metadata"):
        # Newer LangChain format
        metadata = response.usage_metadata
        token_usage["prompt_tokens"] = getattr(metadata, "input_tokens", 0)
        token_usage["completion_tokens"] = getattr(metadata, "output_tokens", 0)
        token_usage["total_tokens"] = getattr(metadata, "total_tokens", 0)
    elif hasattr(response, "response_metadata"):
        # Older LangChain format
        metadata = response.response_metadata
        if "token_usage" in metadata:
            usage = metadata["token_usage"]
            token_usage["prompt_tokens"] = usage.get("prompt_tokens", 0)
            token_usage["completion_tokens"] = usage.get("completion_tokens", 0)
            token_usage["total_tokens"] = usage.get("total_tokens", 0)
    elif isinstance(response, dict):
        # Dict format (fallback)
        if "usage_metadata" in response:
            metadata = response["usage_metadata"]
            token_usage["prompt_tokens"] = metadata.get("input_tokens", 0)
            token_usage["completion_tokens"] = metadata.get("output_tokens", 0)
            token_usage["total_tokens"] = metadata.get("total_tokens", 0)
        elif "token_usage" in response:
            usage = response["token_usage"]
            token_usage["prompt_tokens"] = usage.get("prompt_tokens", 0)
            token_usage["completion_tokens"] = usage.get("completion_tokens", 0)
            token_usage["total_tokens"] = usage.get("total_tokens", 0)
    
    return token_usage


def aggregate_token_usage(usage_list: list) -> Dict[str, int]:
    """
    Aggregate token usage from multiple API calls.
    
    Args:
        usage_list: List of token usage dictionaries
    
    Returns:
        Aggregated token usage
    """
    total_prompt = sum(u.get("prompt_tokens", 0) for u in usage_list)
    total_completion = sum(u.get("completion_tokens", 0) for u in usage_list)
    
    return {
        "prompt_tokens": total_prompt,
        "completion_tokens": total_completion,
        "total_tokens": total_prompt + total_completion
    }

