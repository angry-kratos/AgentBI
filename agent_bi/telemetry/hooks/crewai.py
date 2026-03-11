"""
AgentBI Telemetry — CrewAI Hooks
"""

import time
import functools

from agent_bi.core.enums import SpanType
from agent_bi.telemetry.events import create_span
from agent_bi.telemetry.collector import get_collector

_patched = False

def patch_crewai():
    """Apply monkey patches to CrewAI."""
    global _patched
    if _patched:
        return

    try:
        import crewai
        from crewai.agent import Agent
        from crewai.task import Task
        from crewai.crew import Crew
    except ImportError:
        return

    # Patch Crew.kickoff
    orig_kickoff = Crew.kickoff
    @functools.wraps(orig_kickoff)
    def wrapped_kickoff(self, *args, **kwargs):
        start_time = time.time()
        try:
            result = orig_kickoff(self, *args, **kwargs)
            end_time = time.time()
            span = create_span(
                session_id=get_collector().session_id,
                span_type=SpanType.SESSION,
                start_time=start_time,
                end_time=end_time,
                attributes={"crew_name": getattr(self, "name", "UnnamedCrew"), "status": "success"}
            )
            get_collector().record_span(span)
            return result
        except Exception as e:
            end_time = time.time()
            span = create_span(
                session_id=get_collector().session_id,
                span_type=SpanType.SESSION,
                start_time=start_time,
                end_time=end_time,
                attributes={"crew_name": getattr(self, "name", "UnnamedCrew"), "status": "error", "error": str(e)}
            )
            get_collector().record_span(span)
            raise e

    Crew.kickoff = wrapped_kickoff

    # Patch Agent.execute_task
    orig_execute_task = Agent.execute_task
    @functools.wraps(orig_execute_task)
    def wrapped_execute_task(self, task, *args, **kwargs):
        start_time = time.time()
        try:
            result = orig_execute_task(self, task, *args, **kwargs)
            end_time = time.time()
            span = create_span(
                session_id=get_collector().session_id,
                span_type=SpanType.AGENT_STEP,
                start_time=start_time,
                end_time=end_time,
                attributes={"agent_name": self.role, "task_description": task.description, "status": "success"}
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
                attributes={"agent_name": self.role, "task_description": task.description, "status": "error", "error": str(e)}
            )
            get_collector().record_span(span)
            raise e

    Agent.execute_task = wrapped_execute_task
    _patched = True
