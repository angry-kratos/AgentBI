"""Auto-instrumentation entrypoint for supported provider SDKs."""

from __future__ import annotations

import importlib.util
import logging
import sys

logger = logging.getLogger(__name__)


def auto_instrument() -> list[str]:
    """Patch supported SDKs and return the provider keys that were activated."""
    patched: list[str] = []

    if "openai" in sys.modules or _is_installed("openai"):
        try:
            from agent_bi.telemetry.providers.openai_provider import patch_openai

            patch_openai()
            patched.append("openai-compatible")
        except Exception as exc:
            logger.warning("Failed to patch OpenAI-compatible SDKs: %s", exc)

    if "litellm" in sys.modules or _is_installed("litellm"):
        try:
            from agent_bi.telemetry.providers.litellm_provider import patch_litellm

            patch_litellm()
            patched.append("litellm")
        except Exception as exc:
            logger.warning("Failed to patch LiteLLM SDKs: %s", exc)

    if "anthropic" in sys.modules or _is_installed("anthropic"):
        try:
            from agent_bi.telemetry.providers.anthropic_provider import patch_anthropic

            patch_anthropic()
            patched.append("anthropic")
        except Exception as exc:
            logger.warning("Failed to patch Anthropic SDKs: %s", exc)

    if patched:
        logger.info("Auto-instrumented providers: %s", ", ".join(patched))
    else:
        logger.info(
            "No supported provider SDKs detected. Use manual decorators or import a supported SDK before init()."
        )

    return patched


def _is_installed(module_name: str) -> bool:
    try:
        return importlib.util.find_spec(module_name) is not None
    except Exception:
        return False
