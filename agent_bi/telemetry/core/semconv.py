from __future__ import annotations

import hashlib
import json
from typing import Any


class ResourceAttributes:
    SERVICE_NAME = "service.name"
    SERVICE_VERSION = "service.version"
    DEPLOYMENT_ENVIRONMENT = "deployment.environment"
    AGENTBI_PROJECT_ID = "agentbi.project.id"
    AGENTBI_PROJECT_NAME = "agentbi.project.name"
    AGENTBI_FRAMEWORK = "agentbi.framework"
    AGENTBI_LLM_PROVIDER = "agentbi.llm.provider"


class SpanAttributes:
    ENTITY_KIND = "agentbi.entity.kind"

    AGENT_NAME = "agent.name"
    AGENT_ROLE = "agent.role"
    AGENT_TURN_INDEX = "agent.turn_index"

    TASK_NAME = "task.name"

    WORKFLOW_NAME = "workflow.name"
    WORKFLOW_TYPE = "workflow.type"
    WORKFLOW_COMMUNICATION_PATTERN = "workflow.communication_pattern"
    WORKFLOW_MEMORY_TYPE = "workflow.memory_type"
    WORKFLOW_OUTPUT_IMAGE_COUNT = "workflow.output.image_count"
    WORKFLOW_OUTPUT_FILE_COUNT = "workflow.output.file_count"
    WORKFLOW_OUTPUT_AUDIO_DURATION_MS = "workflow.output.audio_duration_ms"

    OPERATION_NAME = "operation.name"

    TOOL_NAME = "tool.name"
    TOOL_ARGUMENTS_HASH = "tool.call.arguments_hash"
    TOOL_ARGUMENTS_PREVIEW = "tool.call.arguments_preview"
    TOOL_RESULT_PREVIEW = "tool.result.preview"
    TOOL_STATUS = "tool.status"

    LLM_REQUEST_MODEL = "gen_ai.request.model"
    LLM_REQUEST_PROVIDER = "gen_ai.request.provider"
    LLM_REQUEST_TEMPERATURE = "gen_ai.request.temperature"
    LLM_REQUEST_TOP_P = "gen_ai.request.top_p"
    LLM_REQUEST_MAX_TOKENS = "gen_ai.request.max_tokens"
    LLM_REQUEST_STOP_SEQUENCES = "gen_ai.request.stop_sequences"
    LLM_REQUEST_STREAMING = "gen_ai.request.streaming"

    LLM_RESPONSE_ID = "gen_ai.response.id"
    LLM_RESPONSE_FINISH_REASON = "gen_ai.response.finish_reason"
    LLM_RESPONSE_STOP_REASON = "gen_ai.response.stop_reason"
    LLM_RESPONSE_SYSTEM_FINGERPRINT = "gen_ai.openai.system_fingerprint"

    LLM_STREAMING_TIME_TO_FIRST_TOKEN = "gen_ai.streaming.time_to_first_token"
    LLM_STREAMING_TIME_TO_GENERATE = "gen_ai.streaming.time_to_generate"
    LLM_STREAMING_CHUNK_COUNT = "gen_ai.streaming.chunk_count"
    LLM_STREAMING_FIRST_TOOL_CALL_TIME = "gen_ai.streaming.first_tool_call_time"

    MEMORY_TYPE = "memory.type"
    MESSAGE_ROLE = "message.role"

    DIAGNOSTIC_DETECTOR = "diagnostic.detector"
    DIAGNOSTIC_CONFIDENCE = "diagnostic.confidence"


class MetricNames:
    AGENT_RUNS = "gen_ai.agent.runs"
    AGENT_TURNS = "gen_ai.agent.turns"
    WORKFLOW_RUNS = "gen_ai.workflow.runs"
    LLM_CALLS = "gen_ai.client.calls"
    TOOL_CALLS = "gen_ai.tool.calls"
    ERRORS = "gen_ai.errors"
    TOKEN_USAGE = "gen_ai.client.token.usage"
    COST_USAGE = "gen_ai.client.cost.usage"
    TTFT = "gen_ai.client.ttft"
    GENERATION_TIME = "gen_ai.client.generation.time"
    TOOL_DURATION = "gen_ai.tool.duration"
    SESSION_DURATION = "gen_ai.session.duration"


def truncate_preview(value: Any, limit: int = 300) -> str:
    if value is None:
        return ""
    text = value if isinstance(value, str) else json.dumps(value, default=str, sort_keys=True)
    return text[:limit]


def normalize_model_name(model: Any) -> str:
    return str(model or "unknown").strip() or "unknown"


def normalize_stop_sequences(stop: Any) -> list[str]:
    if stop is None:
        return []
    if isinstance(stop, str):
        return [stop]
    if isinstance(stop, (list, tuple, set)):
        return [str(item) for item in stop if item is not None]
    return [str(stop)]


def stable_argument_hash(value: Any) -> str:
    payload = json.dumps(value, default=str, sort_keys=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def normalize_request_attributes(
    *,
    provider: str,
    model: Any,
    temperature: Any = None,
    top_p: Any = None,
    max_tokens: Any = None,
    stop: Any = None,
    stream: Any = None,
) -> dict[str, Any]:
    attrs = {
        "provider": provider,
        "model": normalize_model_name(model),
        SpanAttributes.LLM_REQUEST_PROVIDER: provider,
        SpanAttributes.LLM_REQUEST_MODEL: normalize_model_name(model),
        SpanAttributes.LLM_REQUEST_STOP_SEQUENCES: normalize_stop_sequences(stop),
    }
    if temperature is not None:
        attrs[SpanAttributes.LLM_REQUEST_TEMPERATURE] = temperature
    if top_p is not None:
        attrs[SpanAttributes.LLM_REQUEST_TOP_P] = top_p
    if max_tokens is not None:
        attrs[SpanAttributes.LLM_REQUEST_MAX_TOKENS] = max_tokens
    if stream is not None:
        attrs["stream"] = bool(stream)
        attrs[SpanAttributes.LLM_REQUEST_STREAMING] = bool(stream)
    return attrs


def normalize_response_attributes(
    *,
    response_id: Any = None,
    finish_reason: Any = None,
    stop_reason: Any = None,
    system_fingerprint: Any = None,
    response_preview: Any = None,
    status: Any = None,
) -> dict[str, Any]:
    attrs: dict[str, Any] = {}
    if response_id is not None:
        attrs[SpanAttributes.LLM_RESPONSE_ID] = str(response_id)
    if finish_reason is not None:
        attrs[SpanAttributes.LLM_RESPONSE_FINISH_REASON] = str(finish_reason)
    if stop_reason is not None:
        attrs[SpanAttributes.LLM_RESPONSE_STOP_REASON] = str(stop_reason)
    if system_fingerprint is not None:
        attrs[SpanAttributes.LLM_RESPONSE_SYSTEM_FINGERPRINT] = str(system_fingerprint)
    if response_preview is not None:
        attrs["response_preview"] = truncate_preview(response_preview, 500)
    if status is not None:
        attrs["status"] = status
    return attrs


def normalize_streaming_attributes(
    *,
    chunk_count: int,
    time_to_first_token_ms: float | None = None,
    time_to_generate_ms: float | None = None,
    first_tool_call_time_ms: float | None = None,
) -> dict[str, Any]:
    attrs = {
        "stream": True,
        SpanAttributes.LLM_REQUEST_STREAMING: True,
        SpanAttributes.LLM_STREAMING_CHUNK_COUNT: chunk_count,
    }
    attrs[SpanAttributes.LLM_STREAMING_TIME_TO_FIRST_TOKEN] = time_to_first_token_ms
    attrs[SpanAttributes.LLM_STREAMING_TIME_TO_GENERATE] = time_to_generate_ms
    if first_tool_call_time_ms is not None:
        attrs[SpanAttributes.LLM_STREAMING_FIRST_TOOL_CALL_TIME] = first_tool_call_time_ms
    return attrs


def normalize_agent_attributes(*, name: str, role: str | None = None, turn_index: int | None = None) -> dict[str, Any]:
    attrs = {
        SpanAttributes.ENTITY_KIND: "agent",
        "entity_kind": "agent",
        "agent_name": name,
        SpanAttributes.AGENT_NAME: name,
    }
    if role is not None:
        attrs["role"] = role
        attrs[SpanAttributes.AGENT_ROLE] = role
    if turn_index is not None:
        attrs[SpanAttributes.AGENT_TURN_INDEX] = turn_index
    return attrs


def normalize_task_attributes(*, name: str) -> dict[str, Any]:
    return {
        SpanAttributes.ENTITY_KIND: "task",
        "entity_kind": "task",
        "task_name": name,
        SpanAttributes.TASK_NAME: name,
    }


def normalize_workflow_attributes(
    *,
    name: str,
    workflow_type: str | None = None,
    communication_pattern: str | None = None,
    memory_type: str | None = None,
    output_image_count: int | None = None,
    output_file_count: int | None = None,
    output_audio_duration_ms: float | None = None,
) -> dict[str, Any]:
    attrs = {
        SpanAttributes.ENTITY_KIND: "workflow",
        "entity_kind": "workflow",
        "workflow_name": name,
        SpanAttributes.WORKFLOW_NAME: name,
    }
    if workflow_type is not None:
        attrs[SpanAttributes.WORKFLOW_TYPE] = workflow_type
    if communication_pattern is not None:
        attrs[SpanAttributes.WORKFLOW_COMMUNICATION_PATTERN] = communication_pattern
    if memory_type is not None:
        attrs[SpanAttributes.WORKFLOW_MEMORY_TYPE] = memory_type
    if output_image_count is not None:
        attrs[SpanAttributes.WORKFLOW_OUTPUT_IMAGE_COUNT] = output_image_count
    if output_file_count is not None:
        attrs[SpanAttributes.WORKFLOW_OUTPUT_FILE_COUNT] = output_file_count
    if output_audio_duration_ms is not None:
        attrs[SpanAttributes.WORKFLOW_OUTPUT_AUDIO_DURATION_MS] = output_audio_duration_ms
    return attrs


def normalize_operation_attributes(*, name: str) -> dict[str, Any]:
    return {
        SpanAttributes.ENTITY_KIND: "operation",
        "entity_kind": "operation",
        "operation_name": name,
        SpanAttributes.OPERATION_NAME: name,
    }


def normalize_tool_attributes(
    *,
    name: str,
    arguments: Any = None,
    result: Any = None,
    status: str | None = None,
) -> dict[str, Any]:
    attrs = {
        SpanAttributes.ENTITY_KIND: "tool",
        "entity_kind": "tool",
        "tool_name": name,
        SpanAttributes.TOOL_NAME: name,
    }
    if arguments is not None:
        attrs[SpanAttributes.TOOL_ARGUMENTS_HASH] = stable_argument_hash(arguments)
        attrs[SpanAttributes.TOOL_ARGUMENTS_PREVIEW] = truncate_preview(arguments)
    if result is not None:
        attrs[SpanAttributes.TOOL_RESULT_PREVIEW] = truncate_preview(result)
    if status is not None:
        attrs[SpanAttributes.TOOL_STATUS] = status
    return attrs
