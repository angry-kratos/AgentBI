from __future__ import annotations

import functools
import time

from agent_bi.core.config import Config
from agent_bi.core.enums import EventType, SpanType
from agent_bi.telemetry.collector import get_collector
from agent_bi.telemetry.core.semconv import normalize_request_attributes, normalize_response_attributes
from agent_bi.telemetry.counter import count_tokens, estimate_cost
from agent_bi.telemetry.events import create_span, create_structured_event

_patched = False


def _detect_provider(model: str, kwargs: dict) -> str:
    lowered = (model or "").lower()
    custom_provider = (kwargs.get("custom_llm_provider") or "").lower()
    api_base = str(kwargs.get("api_base") or kwargs.get("base_url") or "").lower()

    if "ollama" in lowered or "ollama" in custom_provider or "11434" in api_base:
        return "ollama"
    if lowered.startswith("openai/") or "openai" in custom_provider:
        return "openai"
    if lowered.startswith("anthropic/") or "anthropic" in custom_provider:
        return "anthropic"
    if lowered.startswith("gemini/") or "google" in custom_provider:
        return "google"
    if "/" in lowered:
        return lowered.split("/", 1)[0]
    return custom_provider or "litellm"


def _preview_messages(messages) -> tuple[str, str]:
    prompt_text = "\n".join(str(message.get("content", "")) for message in (messages or []) if isinstance(message, dict))
    return prompt_text, prompt_text[: Config.PROMPT_TRUNCATE_LENGTH]


def patch_litellm() -> None:
    global _patched
    if _patched:
        return

    try:
        import litellm
    except ImportError:
        return

    original_completion = litellm.completion
    original_acompletion = litellm.acompletion

    @functools.wraps(original_completion)
    def wrapped_completion(*args, **kwargs):
        start_time = time.time()
        model = kwargs.get("model", "unknown")
        messages = kwargs.get("messages", [])
        temperature = kwargs.get("temperature")
        top_p = kwargs.get("top_p")
        max_tokens = kwargs.get("max_tokens") or kwargs.get("max_completion_tokens")
        stop = kwargs.get("stop")
        provider = _detect_provider(model, kwargs)
        prompt_text, prompt_preview = _preview_messages(messages)
        collector = get_collector()

        collector.record_event(
            create_structured_event(
                session_id=collector.session_id,
                event_type=EventType.LLM_REQUEST,
                attributes={
                    "function": "litellm.completion",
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
            result = original_completion(*args, **kwargs)
            end_time = time.time()
            response_text = _response_text(result)
            prompt_tokens, completion_tokens = _extract_usage(result, prompt_text, response_text, model)
            cost = estimate_cost(model, prompt_tokens, completion_tokens)
            finish_reason = _finish_reason(result)
            span = create_span(
                session_id=collector.session_id,
                span_type=SpanType.LLM_CALL,
                start_time=start_time,
                end_time=end_time,
                attributes={
                    "function": "litellm.completion",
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
        except Exception as exc:
            _record_error(
                collector=collector,
                start_time=start_time,
                model=model,
                provider=provider,
                prompt_preview=prompt_preview,
                kwargs=kwargs,
                error=exc,
                function_name="litellm.completion",
            )
            raise

    @functools.wraps(original_acompletion)
    async def wrapped_acompletion(*args, **kwargs):
        start_time = time.time()
        model = kwargs.get("model", "unknown")
        messages = kwargs.get("messages", [])
        temperature = kwargs.get("temperature")
        top_p = kwargs.get("top_p")
        max_tokens = kwargs.get("max_tokens") or kwargs.get("max_completion_tokens")
        stop = kwargs.get("stop")
        provider = _detect_provider(model, kwargs)
        prompt_text, prompt_preview = _preview_messages(messages)
        collector = get_collector()

        collector.record_event(
            create_structured_event(
                session_id=collector.session_id,
                event_type=EventType.LLM_REQUEST,
                attributes={
                    "function": "litellm.acompletion",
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
            result = await original_acompletion(*args, **kwargs)
            end_time = time.time()
            if kwargs.get("stream"):
                return result

            response_text = _response_text(result)
            prompt_tokens, completion_tokens = _extract_usage(result, prompt_text, response_text, model)
            cost = estimate_cost(model, prompt_tokens, completion_tokens)
            finish_reason = _finish_reason(result)
            span = create_span(
                session_id=collector.session_id,
                span_type=SpanType.LLM_CALL,
                start_time=start_time,
                end_time=end_time,
                attributes={
                    "function": "litellm.acompletion",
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
        except Exception as exc:
            _record_error(
                collector=collector,
                start_time=start_time,
                model=model,
                provider=provider,
                prompt_preview=prompt_preview,
                kwargs=kwargs,
                error=exc,
                function_name="litellm.acompletion",
            )
            raise

    litellm.completion = wrapped_completion
    litellm.acompletion = wrapped_acompletion
    _patched = True


def _response_text(result) -> str:
    try:
        if getattr(result, "choices", None):
            message = result.choices[0].message
            return str(getattr(message, "content", "") or "")
    except Exception:
        pass
    return ""


def _finish_reason(result) -> str | None:
    try:
        if getattr(result, "choices", None):
            return getattr(result.choices[0], "finish_reason", None)
    except Exception:
        return None
    return None


def _extract_usage(result, prompt_text: str, response_text: str, model: str) -> tuple[int, int]:
    usage = getattr(result, "usage", None)
    if usage:
        prompt_tokens = getattr(usage, "prompt_tokens", None)
        completion_tokens = getattr(usage, "completion_tokens", None)
        if prompt_tokens is not None and completion_tokens is not None:
            return int(prompt_tokens), int(completion_tokens)
    return count_tokens(prompt_text, model), count_tokens(response_text, model)


def _record_error(*, collector, start_time: float, model: str, provider: str, prompt_preview: str, kwargs: dict, error: Exception, function_name: str) -> None:
    end_time = time.time()
    span = create_span(
        session_id=collector.session_id,
        span_type=SpanType.LLM_CALL,
        start_time=start_time,
        end_time=end_time,
        attributes={
            "function": function_name,
            "prompt_preview": prompt_preview,
            "error_type": type(error).__name__,
            "error_msg": str(error),
            **normalize_request_attributes(
                provider=provider,
                model=model,
                temperature=kwargs.get("temperature"),
                top_p=kwargs.get("top_p"),
                max_tokens=kwargs.get("max_tokens") or kwargs.get("max_completion_tokens"),
                stop=kwargs.get("stop"),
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
                "error_type": type(error).__name__,
                "error_msg": str(error),
                **normalize_request_attributes(provider=provider, model=model),
                **normalize_response_attributes(status="error"),
            },
            metrics={"duration_ms": span.duration_ms or 0.0},
            context={"provider": provider, "model": model},
        )
    )
