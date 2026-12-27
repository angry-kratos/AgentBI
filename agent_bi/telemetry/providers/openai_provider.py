"""
AgentBI Telemetry — OpenAI Provider Interceptor
"""

import functools
import time

from agent_bi.core.enums import EventType, SpanType
from agent_bi.core.config import Config
from agent_bi.telemetry.core.semconv import (
    normalize_request_attributes,
    normalize_response_attributes,
)
from agent_bi.telemetry.events import create_span, create_structured_event
from agent_bi.telemetry.collector import get_collector
from agent_bi.telemetry.counter import count_tokens, estimate_cost
from agent_bi.telemetry.providers.openai_streaming import OpenAIAsyncStreamWrapper, OpenAIStreamWrapper

_patched = False


def _detect_provider(args) -> str:
    self_ref = args[0] if args else None
    provider = "openai"
    if self_ref:
        try:
            base_url = str(getattr(self_ref._client, "base_url", ""))
            if "11434" in base_url or "ollama" in base_url.lower():
                provider = "ollama"
        except Exception:
            pass
    return provider

def patch_openai():
    """Apply monkey patches to openai library."""
    global _patched
    if _patched:
        return

    try:
        import openai
        from openai.resources.chat.completions import Completions, AsyncCompletions
    except ImportError:
        return

    # Patch Sync
    original_create = Completions.create
    original_async_create = AsyncCompletions.create
    
    @functools.wraps(original_create)
    def wrapped_create(*args, **kwargs):
        start_time = time.time()
        
        # Capture payload
        model = kwargs.get("model", "unknown")
        messages = kwargs.get("messages", [])
        temperature = kwargs.get("temperature")
        top_p = kwargs.get("top_p")
        max_tokens = kwargs.get("max_tokens")
        stop = kwargs.get("stop")
        
        # Try to extract the self reference for base_url detection
        provider = _detect_provider(args)
        
        # Serialize prompt for attributes (truncated)
        prompt_text = "\n".join(str(m.get("content", "")) for m in messages if isinstance(m, dict))
        prompt_preview = prompt_text[:Config.PROMPT_TRUNCATE_LENGTH]
        collector = get_collector()
        collector.record_event(
            create_structured_event(
                session_id=collector.session_id,
                event_type=EventType.LLM_REQUEST,
                attributes={
                    "function": "chat.completions.create",
                    "prompt_preview": prompt_preview,
                    **normalize_request_attributes(
                        provider=provider,
                        model=model,
                        temperature=temperature,
                        top_p=top_p,
                        max_tokens=max_tokens,
                        stop=stop,
                        stream=kwargs.get("stream"),
                    ),
                },
                context={"provider": provider, "model": model},
            )
        )
        
        try:
            # Execute original call
            result = original_create(*args, **kwargs)
            if kwargs.get("stream"):
                return OpenAIStreamWrapper(
                    result,
                    collector=collector,
                    provider=provider,
                    model=model,
                    prompt_text=prompt_text,
                    prompt_preview=prompt_preview,
                    start_time=start_time,
                )
            end_time = time.time()
            
            # Extract tokens
            usage = getattr(result, "usage", None)
            if usage:
                prompt_tokens = usage.prompt_tokens
                completion_tokens = usage.completion_tokens
            else:
                # Fallback purely on estimation if not returned
                response_text = str(result.choices[0].message.content) if hasattr(result, "choices") and result.choices else ""
                prompt_tokens = count_tokens(prompt_text, model)
                completion_tokens = count_tokens(response_text, model)

            cost = estimate_cost(model, prompt_tokens, completion_tokens)
            
            # Extract response preview
            response_preview = ""
            if hasattr(result, "choices") and result.choices:
                response_preview = str(result.choices[0].message.content or "")[:500]
            finish_reason = None
            if hasattr(result, "choices") and result.choices:
                finish_reason = getattr(result.choices[0], "finish_reason", None)
            
            span = create_span(
                session_id=collector.session_id,
                span_type=SpanType.LLM_CALL,
                start_time=start_time,
                end_time=end_time,
                attributes={
                    "function": "chat.completions.create",
                    "prompt_preview": prompt_preview,
                    **normalize_request_attributes(
                        provider=provider,
                        model=model,
                        temperature=temperature,
                        top_p=top_p,
                        max_tokens=max_tokens,
                        stop=stop,
                        stream=kwargs.get("stream"),
                    ),
                    **normalize_response_attributes(
                        response_id=getattr(result, "id", None),
                        finish_reason=finish_reason,
                        system_fingerprint=getattr(result, "system_fingerprint", None),
                        response_preview=response_preview,
                        status="success",
                    ),
                },
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                cost_usd=cost,
            )
            collector.record_span(span)
            collector.record_event(
                create_structured_event(
                    session_id=collector.session_id,
                    event_type=EventType.LLM_RESPONSE,
                    span_id=span.span_id,
                    attributes={
                        **normalize_request_attributes(provider=provider, model=model),
                        **normalize_response_attributes(
                            response_id=getattr(result, "id", None),
                            finish_reason=finish_reason,
                            system_fingerprint=getattr(result, "system_fingerprint", None),
                            response_preview=response_preview,
                            status="success",
                        ),
                    },
                    metrics={
                        "duration_ms": span.duration_ms or 0.0,
                        "prompt_tokens": prompt_tokens,
                        "completion_tokens": completion_tokens,
                        "cost_usd": cost,
                    },
                    context={"provider": provider, "model": model},
                )
            )
            return result
            
        except Exception as e:
            end_time = time.time()
            span = create_span(
                session_id=collector.session_id,
                span_type=SpanType.LLM_CALL,
                start_time=start_time,
                end_time=end_time,
                attributes={
                    "prompt_preview": prompt_preview,
                    "error_type": type(e).__name__,
                    "error_msg": str(e),
                    **normalize_request_attributes(
                        provider=provider,
                        model=model,
                        temperature=temperature,
                        top_p=top_p,
                        max_tokens=max_tokens,
                        stop=stop,
                        stream=kwargs.get("stream"),
                    ),
                    **normalize_response_attributes(status="error"),
                }
            )
            collector.record_span(span)
            collector.record_event(
                create_structured_event(
                    session_id=collector.session_id,
                    event_type=EventType.LLM_RESPONSE,
                    span_id=span.span_id,
                    attributes={
                        "error_type": type(e).__name__,
                        "error_msg": str(e),
                        **normalize_request_attributes(provider=provider, model=model),
                        **normalize_response_attributes(status="error"),
                    },
                    metrics={"duration_ms": span.duration_ms or 0.0},
                    context={"provider": provider, "model": model},
                )
            )
            raise e

    @functools.wraps(original_async_create)
    async def wrapped_async_create(*args, **kwargs):
        start_time = time.time()
        model = kwargs.get("model", "unknown")
        messages = kwargs.get("messages", [])
        temperature = kwargs.get("temperature")
        top_p = kwargs.get("top_p")
        max_tokens = kwargs.get("max_tokens")
        stop = kwargs.get("stop")
        provider = _detect_provider(args)
        prompt_text = "\n".join(str(m.get("content", "")) for m in messages if isinstance(m, dict))
        prompt_preview = prompt_text[:Config.PROMPT_TRUNCATE_LENGTH]
        collector = get_collector()
        collector.record_event(
            create_structured_event(
                session_id=collector.session_id,
                event_type=EventType.LLM_REQUEST,
                attributes={
                    "function": "chat.completions.create",
                    "prompt_preview": prompt_preview,
                    **normalize_request_attributes(
                        provider=provider,
                        model=model,
                        temperature=temperature,
                        top_p=top_p,
                        max_tokens=max_tokens,
                        stop=stop,
                        stream=kwargs.get("stream"),
                    ),
                },
                context={"provider": provider, "model": model},
            )
        )
        try:
            result = await original_async_create(*args, **kwargs)
            if kwargs.get("stream"):
                return OpenAIAsyncStreamWrapper(
                    result,
                    collector=collector,
                    provider=provider,
                    model=model,
                    prompt_text=prompt_text,
                    prompt_preview=prompt_preview,
                    start_time=start_time,
                )
            end_time = time.time()
            response_text = str(result.choices[0].message.content) if hasattr(result, "choices") and result.choices else ""
            usage = getattr(result, "usage", None)
            if usage:
                prompt_tokens = usage.prompt_tokens
                completion_tokens = usage.completion_tokens
            else:
                prompt_tokens = count_tokens(prompt_text, model)
                completion_tokens = count_tokens(response_text, model)
            cost = estimate_cost(model, prompt_tokens, completion_tokens)
            finish_reason = None
            if hasattr(result, "choices") and result.choices:
                finish_reason = getattr(result.choices[0], "finish_reason", None)
            span = create_span(
                session_id=collector.session_id,
                span_type=SpanType.LLM_CALL,
                start_time=start_time,
                end_time=end_time,
                attributes={
                    "function": "chat.completions.create",
                    "prompt_preview": prompt_preview,
                    **normalize_request_attributes(
                        provider=provider,
                        model=model,
                        temperature=temperature,
                        top_p=top_p,
                        max_tokens=max_tokens,
                        stop=stop,
                        stream=kwargs.get("stream"),
                    ),
                    **normalize_response_attributes(
                        response_id=getattr(result, "id", None),
                        finish_reason=finish_reason,
                        system_fingerprint=getattr(result, "system_fingerprint", None),
                        response_preview=response_text[:500],
                        status="success",
                    ),
                },
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                cost_usd=cost,
            )
            collector.record_span(span)
            collector.record_event(
                create_structured_event(
                    session_id=collector.session_id,
                    event_type=EventType.LLM_RESPONSE,
                    span_id=span.span_id,
                    attributes={
                        **normalize_request_attributes(provider=provider, model=model),
                        **normalize_response_attributes(
                            response_id=getattr(result, "id", None),
                            finish_reason=finish_reason,
                            system_fingerprint=getattr(result, "system_fingerprint", None),
                            response_preview=response_text[:500],
                            status="success",
                        ),
                    },
                    metrics={
                        "duration_ms": span.duration_ms or 0.0,
                        "prompt_tokens": prompt_tokens,
                        "completion_tokens": completion_tokens,
                        "cost_usd": cost,
                    },
                    context={"provider": provider, "model": model},
                )
            )
            return result
        except Exception as e:
            end_time = time.time()
            span = create_span(
                session_id=collector.session_id,
                span_type=SpanType.LLM_CALL,
                start_time=start_time,
                end_time=end_time,
                attributes={
                    "prompt_preview": prompt_preview,
                    "error_type": type(e).__name__,
                    "error_msg": str(e),
                    **normalize_request_attributes(
                        provider=provider,
                        model=model,
                        temperature=temperature,
                        top_p=top_p,
                        max_tokens=max_tokens,
                        stop=stop,
                        stream=kwargs.get("stream"),
                    ),
                    **normalize_response_attributes(status="error"),
                },
            )
            collector.record_span(span)
            collector.record_event(
                create_structured_event(
                    session_id=collector.session_id,
                    event_type=EventType.LLM_RESPONSE,
                    span_id=span.span_id,
                    attributes={
                        "error_type": type(e).__name__,
                        "error_msg": str(e),
                        **normalize_request_attributes(provider=provider, model=model),
                        **normalize_response_attributes(status="error"),
                    },
                    metrics={"duration_ms": span.duration_ms or 0.0},
                    context={"provider": provider, "model": model},
                )
            )
            raise e

    Completions.create = wrapped_create
    AsyncCompletions.create = wrapped_async_create
    _patched = True
