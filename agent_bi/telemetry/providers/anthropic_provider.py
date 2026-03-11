"""
AgentBI Telemetry — Anthropic Provider Interceptor
"""

import time
import functools

from agent_bi.core.enums import EventType, SpanType
from agent_bi.core.config import Config
from agent_bi.telemetry.core.semconv import (
    normalize_request_attributes,
    normalize_response_attributes,
)
from agent_bi.telemetry.events import create_span, create_structured_event
from agent_bi.telemetry.collector import get_collector
from agent_bi.telemetry.counter import count_tokens, estimate_cost
from agent_bi.telemetry.providers.anthropic_streaming import AnthropicStreamManagerWrapper

_patched = False

def patch_anthropic():
    """Apply monkey patches to anthropic library."""
    global _patched
    if _patched:
        return

    try:
        import anthropic
        from anthropic.resources.messages import Messages
    except ImportError:
        return

    original_create = Messages.create
    original_stream = getattr(Messages, "stream", None)
    
    @functools.wraps(original_create)
    def wrapped_create(*args, **kwargs):
        start_time = time.time()
        
        model = kwargs.get("model", "unknown")
        messages = kwargs.get("messages", [])
        max_tokens = kwargs.get("max_tokens")
        stop = kwargs.get("stop_sequences")
        
        prompt_text = "\n".join(str(m.get("content", "")) for m in messages if isinstance(m, dict))
        prompt_preview = prompt_text[:Config.PROMPT_TRUNCATE_LENGTH]
        collector = get_collector()
        collector.record_event(
            create_structured_event(
                session_id=collector.session_id,
                event_type=EventType.LLM_REQUEST,
                attributes={
                    "prompt_preview": prompt_preview,
                    **normalize_request_attributes(
                        provider="anthropic",
                        model=model,
                        max_tokens=max_tokens,
                        stop=stop,
                        stream=kwargs.get("stream"),
                    ),
                },
                context={"provider": "anthropic", "model": model},
            )
        )
        
        try:
            result = original_create(*args, **kwargs)
            end_time = time.time()
            
            usage = getattr(result, "usage", None)
            if usage:
                prompt_tokens = getattr(usage, "input_tokens", count_tokens(prompt_text, "claude"))
                completion_tokens = getattr(usage, "output_tokens", 0)
            else:
                prompt_tokens = count_tokens(prompt_text, "claude")
                completion_tokens = 0
                
            cost = estimate_cost(model, prompt_tokens, completion_tokens)
            
            span = create_span(
                session_id=collector.session_id,
                span_type=SpanType.LLM_CALL,
                start_time=start_time,
                end_time=end_time,
                attributes={
                    "prompt_preview": prompt_preview,
                    **normalize_request_attributes(
                        provider="anthropic",
                        model=model,
                        max_tokens=max_tokens,
                        stop=stop,
                        stream=kwargs.get("stream"),
                    ),
                    **normalize_response_attributes(
                        response_id=getattr(result, "id", None),
                        stop_reason=getattr(result, "stop_reason", None),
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
                        **normalize_request_attributes(provider="anthropic", model=model),
                        **normalize_response_attributes(
                            response_id=getattr(result, "id", None),
                            stop_reason=getattr(result, "stop_reason", None),
                            status="success",
                        ),
                    },
                    metrics={
                        "duration_ms": span.duration_ms or 0.0,
                        "prompt_tokens": prompt_tokens,
                        "completion_tokens": completion_tokens,
                        "cost_usd": cost,
                    },
                    context={"provider": "anthropic", "model": model},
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
                    "error_msg": str(e),
                    **normalize_request_attributes(
                        provider="anthropic",
                        model=model,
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
                        "error_msg": str(e),
                        **normalize_request_attributes(provider="anthropic", model=model),
                        **normalize_response_attributes(status="error"),
                    },
                    metrics={"duration_ms": span.duration_ms or 0.0},
                    context={"provider": "anthropic", "model": model},
                )
            )
            raise e

    Messages.create = wrapped_create
    if original_stream is not None:
        @functools.wraps(original_stream)
        def wrapped_stream(*args, **kwargs):
            model = kwargs.get("model", "unknown")
            messages = kwargs.get("messages", [])
            prompt_text = "\n".join(str(m.get("content", "")) for m in messages if isinstance(m, dict))
            prompt_preview = prompt_text[:Config.PROMPT_TRUNCATE_LENGTH]
            collector = get_collector()
            collector.record_event(
                create_structured_event(
                    session_id=collector.session_id,
                    event_type=EventType.LLM_REQUEST,
                    attributes={
                        "prompt_preview": prompt_preview,
                        **normalize_request_attributes(
                            provider="anthropic",
                            model=model,
                            max_tokens=kwargs.get("max_tokens"),
                            stop=kwargs.get("stop_sequences"),
                            stream=True,
                        ),
                    },
                    context={"provider": "anthropic", "model": model},
                )
            )
            manager = original_stream(*args, **kwargs)
            return AnthropicStreamManagerWrapper(
                manager,
                collector=collector,
                model=model,
                prompt_text=prompt_text,
                prompt_preview=prompt_preview,
            )

        Messages.stream = wrapped_stream
    _patched = True
