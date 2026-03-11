import openai
from functools import wraps
from datetime import datetime
import json
import logging

from .client import _client
from .models import SpanType

logger = logging.getLogger(__name__)

def patch_openai():
    """
    Monkey-patches the OpenAI synchronous completion creation to automatically
    capture LLM calls and Prompt Composition as StrictSpans.
    """
    original_create = openai.resources.chat.completions.Completions.create

    @wraps(original_create)
    def patched_create(*args, **kwargs):
        if not getattr(_client, '_session', None):
             return original_create(*args, **kwargs)

        # 1. Capture the PromptCompose event (what prompt is being assembled)
        compose_start = datetime.utcnow()
        # In a real app we would diff the memory injected vs base prompt.
        messages = kwargs.get("messages", [])
        _client.record_span(
            span_type=SpanType.PROMPT_COMPOSE,
            start_time=compose_start,
            end_time=datetime.utcnow(),
            attributes={"messages_count": len(messages), "system_injected": "system" in str(messages)}
        )

        start_time = datetime.utcnow()
        error = None
        response = None
        
        try:
            response = original_create(*args, **kwargs)
            return response
        except Exception as e:
            error = str(e)
            raise e
        finally:
            end_time = datetime.utcnow()
            
            # Build attributes
            attrs = {
                "model": kwargs.get("model", "unknown"),
                "provider": "openai",
                "temperature": kwargs.get("temperature"),
                "tools_provided": bool(kwargs.get("tools")),
            }
            if error:
                attrs["error"] = error
                
            if response and hasattr(response, "usage") and response.usage:
                attrs["prompt_tokens"] = response.usage.prompt_tokens
                attrs["completion_tokens"] = response.usage.completion_tokens
                attrs["total_tokens"] = response.usage.total_tokens
                
            if response and hasattr(response, "choices") and response.choices:
                first_choice = response.choices[0].message
                attrs["finish_reason"] = response.choices[0].finish_reason
                attrs["tool_calls_requested"] = bool(first_choice.tool_calls)
                
            _client.record_span(
                span_type=SpanType.LLM_CALL,
                start_time=start_time,
                end_time=end_time,
                attributes=attrs
            )

    # Apply the monkey patch
    openai.resources.chat.completions.Completions.create = patched_create
    logger.info("AgentBI: Successfully patched OpenAI client for auto-instrumentation")
