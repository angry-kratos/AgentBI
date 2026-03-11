"""
AgentBI Telemetry — AutoGPT Hooks
"""

import time
import functools

from agent_bi.core.enums import SpanType
from agent_bi.telemetry.events import create_span
from agent_bi.telemetry.collector import get_collector

_patched = False

def patch_autogpt_blocks():
    """Apply monkey patches to AutoGPT block execution."""
    global _patched
    if _patched:
        return

    try:
        # Assuming typical AutoGPT platform block executor pattern
        from autogpt_platform.backend.backend.blocks.block import Block
    except ImportError:
        return

    orig_execute = Block.execute
    
    @functools.wraps(orig_execute)
    def wrapped_execute(self, *args, **kwargs):
        start_time = time.time()
        block_name = getattr(self, "name", self.__class__.__name__)
        
        try:
            # Execute block
            result = orig_execute(self, *args, **kwargs)
            end_time = time.time()
            
            span = create_span(
                session_id=get_collector().session_id,
                span_type=SpanType.AGENT_STEP,
                start_time=start_time,
                end_time=end_time,
                attributes={
                    "block_name": block_name,
                    "status": "success",
                }
            )
            get_collector().record_span(span)
            return result
            
        except Exception as e:
            end_time = time.time()
            span = create_span(
                session_id=get_collector().session_id,
                span_type=SpanType.AGENT_STEP,
                start_time=start_time,
                end_time=end_time,
                attributes={
                    "block_name": block_name,
                    "status": "error",
                    "error": str(e)
                }
            )
            get_collector().record_span(span)
            raise e

    Block.execute = wrapped_execute
    _patched = True
