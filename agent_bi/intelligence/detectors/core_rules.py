"""Normalized detector rules for BI-grade diagnostics."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from agent_bi.core.enums import Severity, SpanType
from agent_bi.telemetry.core.semconv import SpanAttributes


SEVERITY_PENALTY = {
    Severity.CRITICAL.value: 30.0,
    Severity.HIGH.value: 15.0,
    Severity.WARNING.value: 5.0,
    Severity.INFO.value: 1.0,
}


@dataclass
class NormalizedSpan:
    span_id: str
    parent_span_id: str | None
    span_type: str
    start_time: Any
    end_time: Any
    duration_ms: float
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    cost_usd: float
    status: str
    attrs: dict[str, Any]
    provider: str
    model: str
    agent_name: str
    tool_name: str
    tool_arguments_hash: str
    tool_result_preview: str
    response_preview: str
    ttft_ms: float | None
    generation_ms: float | None
    chunk_count: int
    workflow_name: str
    communication_pattern: str
    memory_type: str


def _normalize_span(span: dict[str, Any]) -> NormalizedSpan:
    attrs = span.get("attributes", {}) or {}
    return NormalizedSpan(
        span_id=span["span_id"],
        parent_span_id=span.get("parent_span_id"),
        span_type=span.get("span_type", "UNKNOWN"),
        start_time=span.get("start_time"),
        end_time=span.get("end_time"),
        duration_ms=float(span.get("duration_ms") or 0.0),
        prompt_tokens=int(span.get("prompt_tokens") or 0),
        completion_tokens=int(span.get("completion_tokens") or 0),
        total_tokens=int(span.get("total_tokens") or 0),
        cost_usd=float(span.get("cost_usd") or 0.0),
        status=str(attrs.get("status", "success")),
        attrs=attrs,
        provider=str(attrs.get(SpanAttributes.LLM_REQUEST_PROVIDER) or attrs.get("provider") or "unknown"),
        model=str(attrs.get(SpanAttributes.LLM_REQUEST_MODEL) or attrs.get("model") or "unknown"),
        agent_name=str(attrs.get(SpanAttributes.AGENT_NAME) or attrs.get("agent_name") or attrs.get("function") or "unknown"),
        tool_name=str(attrs.get(SpanAttributes.TOOL_NAME) or attrs.get("tool_name") or "unknown"),
        tool_arguments_hash=str(attrs.get(SpanAttributes.TOOL_ARGUMENTS_HASH) or ""),
        tool_result_preview=str(attrs.get(SpanAttributes.TOOL_RESULT_PREVIEW) or attrs.get("result_preview") or ""),
        response_preview=str(attrs.get("response_preview") or ""),
        ttft_ms=attrs.get(SpanAttributes.LLM_STREAMING_TIME_TO_FIRST_TOKEN),
        generation_ms=attrs.get(SpanAttributes.LLM_STREAMING_TIME_TO_GENERATE),
        chunk_count=int(attrs.get(SpanAttributes.LLM_STREAMING_CHUNK_COUNT) or 0),
        workflow_name=str(attrs.get(SpanAttributes.WORKFLOW_NAME) or attrs.get("workflow_name") or ""),
        communication_pattern=str(attrs.get(SpanAttributes.WORKFLOW_COMMUNICATION_PATTERN) or ""),
        memory_type=str(attrs.get(SpanAttributes.WORKFLOW_MEMORY_TYPE) or attrs.get(SpanAttributes.MEMORY_TYPE) or ""),
    )


def _finding(detector: str, severity: str, description: str, nodes: list[str], confidence: float, metrics: dict[str, Any]) -> dict[str, Any]:
    return {
        "detector": detector,
        "severity": severity,
        "description": description,
        "confidence": round(confidence, 2),
        "nodes": nodes,
        "metrics": metrics,
    }


def detect_tool_thrash(spans: list[NormalizedSpan]) -> list[dict[str, Any]]:
    findings = []
    tools = [span for span in spans if span.span_type == SpanType.TOOL_CALL.value]
    tools.sort(key=lambda span: span.start_time or "")
    streak: list[NormalizedSpan] = []
    for span in tools:
        if not streak:
            streak = [span]
            continue
        if (
            span.parent_span_id == streak[-1].parent_span_id
            and span.tool_name == streak[-1].tool_name
            and span.tool_arguments_hash
            and span.tool_arguments_hash == streak[-1].tool_arguments_hash
        ):
            streak.append(span)
        else:
            if len(streak) >= 3:
                findings.append(
                    _finding(
                        "tool_thrash",
                        Severity.CRITICAL.value,
                        f"Tool '{streak[-1].tool_name}' repeated {len(streak)} times with the same normalized arguments.",
                        [item.span_id for item in streak],
                        0.96,
                        {"loop_count": len(streak), "tool": streak[-1].tool_name},
                    )
                )
            streak = [span]
    if len(streak) >= 3:
        findings.append(
            _finding(
                "tool_thrash",
                Severity.CRITICAL.value,
                f"Tool '{streak[-1].tool_name}' repeated {len(streak)} times with the same normalized arguments.",
                [item.span_id for item in streak],
                0.96,
                {"loop_count": len(streak), "tool": streak[-1].tool_name},
            )
        )
    return findings


def detect_context_bloat(spans: list[NormalizedSpan]) -> list[dict[str, Any]]:
    findings = []
    llm_calls = [span for span in spans if span.span_type == SpanType.LLM_CALL.value]
    llm_calls.sort(key=lambda span: span.start_time or "")
    for previous, current in zip(llm_calls, llm_calls[1:]):
        if previous.prompt_tokens > 100 and current.prompt_tokens > previous.prompt_tokens:
            growth = current.prompt_tokens - previous.prompt_tokens
            ratio = current.prompt_tokens / previous.prompt_tokens
            if growth > 1500 or (ratio > 1.5 and current.prompt_tokens > 3000):
                findings.append(
                    _finding(
                        "context_bloat",
                        Severity.WARNING.value,
                        f"Prompt size grew by {growth} tokens in one step.",
                        [previous.span_id, current.span_id],
                        0.84,
                        {"growth_tokens": growth, "ratio": round(ratio, 2)},
                    )
                )
    return findings


def detect_ttft_threshold(spans: list[NormalizedSpan], threshold_ms: float = 2000.0) -> list[dict[str, Any]]:
    findings = []
    for span in spans:
        if span.span_type == SpanType.LLM_CALL.value and span.ttft_ms is not None and float(span.ttft_ms) > threshold_ms:
            findings.append(
                _finding(
                    "ttft_threshold",
                    Severity.HIGH.value,
                    f"TTFT exceeded threshold for model '{span.model}'.",
                    [span.span_id],
                    0.91,
                    {"ttft_ms": float(span.ttft_ms), "threshold_ms": threshold_ms, "model": span.model},
                )
            )
    return findings


def detect_model_latency_regression(spans: list[NormalizedSpan]) -> list[dict[str, Any]]:
    findings = []
    llm_calls = [span for span in spans if span.span_type == SpanType.LLM_CALL.value and span.ttft_ms is not None]
    baselines: dict[tuple[str, str], list[NormalizedSpan]] = {}
    for span in llm_calls:
        baselines.setdefault((span.provider, span.model), []).append(span)
    for (provider, model), model_spans in baselines.items():
        if len(model_spans) < 3:
            continue
        previous = model_spans[:-1]
        latest = model_spans[-1]
        baseline = sum(float(span.ttft_ms) for span in previous if span.ttft_ms is not None) / len(previous)
        if latest.ttft_ms and baseline > 0 and float(latest.ttft_ms) > baseline * 1.75 and float(latest.ttft_ms) - baseline > 400:
            findings.append(
                _finding(
                    "model_latency_regression",
                    Severity.WARNING.value,
                    f"Model '{model}' shows TTFT regression against its session baseline.",
                    [latest.span_id],
                    0.79,
                    {"provider": provider, "model": model, "baseline_ttft_ms": round(baseline, 3), "ttft_ms": float(latest.ttft_ms)},
                )
            )
    return findings


def detect_streaming_anomaly(spans: list[NormalizedSpan]) -> list[dict[str, Any]]:
    findings = []
    for span in spans:
        if span.span_type == SpanType.LLM_CALL.value and span.chunk_count >= 12 and len(span.response_preview.strip()) < 40:
            findings.append(
                _finding(
                    "streaming_anomaly",
                    Severity.WARNING.value,
                    "High chunk count produced very little output.",
                    [span.span_id],
                    0.74,
                    {"chunk_count": span.chunk_count, "response_length": len(span.response_preview.strip())},
                )
            )
    return findings


def detect_session_cost_spike(spans: list[NormalizedSpan]) -> list[dict[str, Any]]:
    total_cost = sum(span.cost_usd for span in spans)
    if total_cost > 5.0:
        nodes = [span.span_id for span in spans if span.cost_usd > 0]
        return [
            _finding(
                "session_cost_spike",
                Severity.HIGH.value,
                "Session cost exceeded the local spike threshold.",
                nodes,
                0.82,
                {"session_cost_usd": round(total_cost, 4), "threshold_usd": 5.0},
            )
        ]
    return []


def detect_model_cost_outlier(spans: list[NormalizedSpan]) -> list[dict[str, Any]]:
    findings = []
    llm_calls = [span for span in spans if span.span_type == SpanType.LLM_CALL.value and span.cost_usd > 0]
    groups: dict[tuple[str, str], list[NormalizedSpan]] = {}
    for span in llm_calls:
        groups.setdefault((span.provider, span.model), []).append(span)
    for (provider, model), model_spans in groups.items():
        if len(model_spans) < 3:
            continue
        prior = model_spans[:-1]
        latest = model_spans[-1]
        baseline = sum(span.cost_usd for span in prior) / len(prior)
        if latest.cost_usd > max(0.05, baseline * 2.0):
            findings.append(
                _finding(
                    "model_cost_outlier",
                    Severity.WARNING.value,
                    f"Model '{model}' cost spiked relative to its session baseline.",
                    [latest.span_id],
                    0.77,
                    {"provider": provider, "model": model, "cost_usd": round(latest.cost_usd, 4), "baseline_cost_usd": round(baseline, 4)},
                )
            )
    return findings


def detect_prompt_inefficiency(spans: list[NormalizedSpan]) -> list[dict[str, Any]]:
    findings = []
    for span in spans:
        if span.span_type == SpanType.LLM_CALL.value and span.prompt_tokens > 4000 and span.completion_tokens < max(100, int(span.prompt_tokens * 0.1)):
            findings.append(
                _finding(
                    "prompt_inefficiency",
                    Severity.INFO.value,
                    "Large prompt produced disproportionately small completion output.",
                    [span.span_id],
                    0.7,
                    {"prompt_tokens": span.prompt_tokens, "completion_tokens": span.completion_tokens},
                )
            )
    return findings


def detect_evidence_mismatch(spans: list[NormalizedSpan]) -> list[dict[str, Any]]:
    findings = []
    tool_spans = [span for span in spans if span.span_type == SpanType.TOOL_CALL.value]
    file_action_tools = {"write", "save", "edit", "artifact", "file"}
    for span in spans:
        if span.span_type != SpanType.LLM_CALL.value:
            continue
        text = span.response_preview.lower()
        if "saved" in text or "updated the file" in text or "wrote the file" in text:
            has_file_evidence = any(any(token in tool.tool_name.lower() for token in file_action_tools) for tool in tool_spans)
            if has_file_evidence:
                continue
            findings.append(
                _finding(
                    "evidence_mismatch",
                    Severity.HIGH.value,
                    "Model claimed an external action but no tool evidence was recorded.",
                    [span.span_id],
                    0.81,
                    {"response_preview": span.response_preview[:120]},
                )
            )
    return findings


def detect_silent_failure(spans: list[NormalizedSpan], dag: dict[str, Any]) -> list[dict[str, Any]]:
    findings = []
    child_map: dict[str, list[str]] = {}
    for edge in dag.get("edges", []):
        child_map.setdefault(edge["source"], []).append(edge["target"])
    for span in spans:
        if span.span_type != SpanType.AGENT_STEP.value:
            continue
        if span.status == "error":
            findings.append(
                _finding(
                    "explicit_error",
                    Severity.HIGH.value,
                    f"Agent '{span.agent_name}' ended in error status.",
                    [span.span_id],
                    1.0,
                    {"agent_name": span.agent_name},
                )
            )
            continue
        if not child_map.get(span.span_id) and span.duration_ms < 500:
            findings.append(
                _finding(
                    "silent_failure",
                    Severity.INFO.value,
                    "Agent step completed with no child LLM/tool work.",
                    [span.span_id],
                    0.63,
                    {"duration_ms": span.duration_ms, "agent_name": span.agent_name},
                )
            )
    return findings


def detect_memory_churn(spans: list[NormalizedSpan]) -> list[dict[str, Any]]:
    memory_ops = [
        span
        for span in spans
        if span.span_type in {SpanType.MEMORY_READ.value, SpanType.MEMORY_WRITE.value}
        or span.memory_type
    ]
    if len(memory_ops) >= 6:
        return [
            _finding(
                "memory_churn",
                Severity.WARNING.value,
                "High volume of memory operations detected in a single session.",
                [span.span_id for span in memory_ops],
                0.73,
                {"operation_count": len(memory_ops)},
            )
        ]
    return []


def run_all_detectors(spans: list[dict[str, Any]], dag: dict[str, Any]) -> tuple[list[dict[str, Any]], float]:
    normalized = [_normalize_span(span) for span in spans]
    findings: list[dict[str, Any]] = []
    findings.extend(detect_tool_thrash(normalized))
    findings.extend(detect_context_bloat(normalized))
    findings.extend(detect_ttft_threshold(normalized))
    findings.extend(detect_model_latency_regression(normalized))
    findings.extend(detect_streaming_anomaly(normalized))
    findings.extend(detect_session_cost_spike(normalized))
    findings.extend(detect_model_cost_outlier(normalized))
    findings.extend(detect_prompt_inefficiency(normalized))
    findings.extend(detect_evidence_mismatch(normalized))
    findings.extend(detect_silent_failure(normalized, dag))
    findings.extend(detect_memory_churn(normalized))

    findings.sort(key=lambda item: (SEVERITY_PENALTY.get(item["severity"], 0) * -1, -item["confidence"]))
    health_score = max(0.0, round(100.0 - sum(SEVERITY_PENALTY.get(item["severity"], 0.0) for item in findings), 1))
    return findings, health_score
