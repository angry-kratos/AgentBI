"""
AgentBI Telemetry — Token Counting & Cost Estimation (Step 2.5)

Estimates token usage and costs for LLM calls based on pricing tables.
"""

import tiktoken

# Pricing per 1M tokens (prompt, completion)
PRICING_TABLE = {
    # OpenAI
    "gpt-5.4": (2.50, 15.0),
    "gpt-5.4-mini": (0.750, 4.500),
    "gpt-5.4-nano": (0.200, 1.250),
    "gpt-5": (1.250, 10.0),
    "gpt-5-mini": (0.250, 2.0),
    "gpt-5-nano": (0.050, 0.400),
    "gpt-4": (30.0, 60.0),
    "gpt-4-turbo": (10.0, 30.0),
    "gpt-4o": (2.50, 10.0),
    "gpt-4o-mini": (0.150, 0.600),
    "gpt-3.5-turbo": (0.50, 1.50),
    
    # Anthropic
    "claude-3-opus-20240229": (15.0, 75.0),
    "claude-3-sonnet-20240229": (3.0, 15.0),
    "claude-3-5-sonnet-20240620": (3.0, 15.0),
    "claude-3-haiku-20240307": (0.25, 1.25),
    
    # Local models
    "qwen3.5:4b": (0.0, 0.0),
    "llama3:8b": (0.0, 0.0),
    "mistral": (0.0, 0.0),
}


def count_tokens(text: str, model: str = "gpt-4o") -> int:
    """Count tokens roughly using tiktoken."""
    if not text:
        return 0
    try:
        try:
            encoding_name = tiktoken.encoding_name_for_model(model)
        except KeyError:
            # Fallback to cl100k_base (used by gpt-4/gpt-3.5)
            encoding_name = "cl100k_base"
        # The first call for an encoding downloads it, so this can fail offline.
        return len(tiktoken.get_encoding(encoding_name).encode(text))
    except Exception:
        # Ultimate fallback heuristic: ~4 chars per token
        return len(text) // 4


def estimate_cost(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    """Calculate USD cost based on pricing table."""
    # Find closest model match
    match_key = None
    for key in PRICING_TABLE:
        if key in model.lower():
            if not match_key or len(key) > len(match_key):
                match_key = key
                
    if not match_key:
        return 0.0  # Unknown models assumed zero cost (e.g. local)
        
    prices = PRICING_TABLE[match_key]
    prompt_cost = (prompt_tokens / 1_000_000.0) * prices[0]
    completion_cost = (completion_tokens / 1_000_000.0) * prices[1]
    
    return round(prompt_cost + completion_cost, 6)
