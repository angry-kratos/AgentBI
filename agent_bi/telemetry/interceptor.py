"""
AgentBI Telemetry — The Interceptor (Step 2.2)

Entrypoint for auto-instrumenting the environment. Patches known LLM providers.
"""

import sys

def auto_instrument():
    """
    Detects installed LLM provider libraries and applies monkey-patches
    to trace requests, responses, tokens, and latency automatically.
    """
    patched = []

    # Check for OpenAI (also covers Ollama Python usage)
    if "openai" in sys.modules or _is_installed("openai"):
        try:
            from agent_bi.telemetry.providers.openai_provider import patch_openai
            patch_openai()
            patched.append("openai")
        except Exception as e:
            print(f"[AgentBI] Failed to patch OpenAI: {e}")

    # Check for Anthropic
    if "anthropic" in sys.modules or _is_installed("anthropic"):
        try:
            from agent_bi.telemetry.providers.anthropic_provider import patch_anthropic
            patch_anthropic()
            patched.append("anthropic")
        except Exception as e:
            pass # Silently proceed if missing

    if not patched:
        print("[AgentBI] Warning: No known LLM providers detected for auto-instrumentation.")
    else:
        print(f"[AgentBI] Auto-instrumented providers: {', '.join(patched)}")


def _is_installed(module_name: str) -> bool:
    try:
        import importlib.util
        return importlib.util.find_spec(module_name) is not None
    except Exception:
        return False
