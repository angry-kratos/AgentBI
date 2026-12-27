"""
AgentBI Onboard — LLM Analyzer (Step 1.2)

Feeds scanned code metadata to the local LLM (Ollama) to detect frameworks,
agents, tools, and communication patterns without executing the user's code.
"""

import json
import logging
import re
import requests
from typing import Optional

from agent_bi.core.config import Config
from agent_bi.core.models import ScanResult, ProjectAnalysis, AgentInfo
from agent_bi.core.enums import FrameworkType, LLMProvider

logger = logging.getLogger(__name__)


def _framework_heuristic(imports: set[str], files: list) -> tuple[str, str, float]:
    import_blob = " ".join(sorted(imports)).lower()

    framework_rules = [
        (["crewai"], FrameworkType.CREWAI.value, 0.98),
        (["langgraph"], FrameworkType.LANGGRAPH.value, 0.98),
        (["langchain"], FrameworkType.LANGCHAIN.value, 0.92),
        (["autogen"], FrameworkType.AUTOGEN.value, 0.95),
        (["autogpt"], FrameworkType.AUTOGPT.value, 0.95),
        (["smolagents"], FrameworkType.SMOLAGENTS.value, 0.95),
        (["agno"], FrameworkType.AGNO.value, 0.95),
        (["openai.agents", "agents"], FrameworkType.OPENAI_AGENTS.value, 0.7),
    ]

    provider_rules = [
        (["anthropic"], LLMProvider.ANTHROPIC.value),
        (["ollama"], LLMProvider.OLLAMA.value),
        (["openai"], LLMProvider.OPENAI.value),
    ]

    framework = FrameworkType.UNKNOWN.value
    framework_confidence = 0.25
    for needles, match, confidence in framework_rules:
        if any(needle in import_blob for needle in needles):
            framework = match
            framework_confidence = confidence
            break

    if framework == FrameworkType.UNKNOWN.value and any(
        any(token in class_name.lower() for token in ["agent", "team", "crew"])
        for file in files
        for class_name in file.classes
    ):
        framework = FrameworkType.CUSTOM.value
        framework_confidence = 0.65

    provider = LLMProvider.UNKNOWN.value
    for needles, match in provider_rules:
        if any(needle in import_blob for needle in needles):
            provider = match
            break

    return framework, provider, framework_confidence


def _build_heuristic_analysis(scan_result: ScanResult) -> ProjectAnalysis:
    all_imports = set()
    tool_names: set[str] = set()
    agents: list[AgentInfo] = []
    entry_point = None
    communication_pattern = None
    framework_votes: dict[str, int] = {}

    for file in scan_result.files:
        all_imports.update(file.imports)
        if file.relative_path.endswith(("main.py", "app.py", "run.py")) and entry_point is None:
            entry_point = file.relative_path
        if file.role == "entry_point" and entry_point is None:
            entry_point = file.relative_path

        for function_name in file.functions:
            if any(token in function_name.lower() for token in ["tool", "search", "fetch", "lookup", "screen", "risk", "price", "news"]):
                tool_names.add(function_name)

        for class_name in file.classes:
            if any(token in class_name.lower() for token in ["agent", "analyst", "researcher", "reviewer", "committee"]):
                agents.append(
                    AgentInfo(
                        name=class_name,
                        class_name=class_name,
                        file_path=file.relative_path,
                        tools=[],
                    )
                )
        for import_name in file.imports:
            framework_votes[import_name] = framework_votes.get(import_name, 0) + 1

    framework, provider, confidence = _framework_heuristic(all_imports, scan_result.files)
    if framework == FrameworkType.CREWAI.value:
        communication_pattern = "hierarchical"
    elif framework in {FrameworkType.LANGGRAPH.value, FrameworkType.LANGCHAIN.value}:
        communication_pattern = "graph" if framework == FrameworkType.LANGGRAPH.value else "sequential"
    elif len(agents) > 1:
        communication_pattern = "parallel"
    elif len(tool_names) > 2:
        communication_pattern = "sequential"

    if framework == FrameworkType.CUSTOM.value and len(agents) > 2 and any("router" in f.relative_path.lower() for f in scan_result.files):
        communication_pattern = "blackboard"
        confidence = max(confidence, 0.72)

    summary = (
        f"Detected {len(agents)} agent-like classes and {len(tool_names)} tool-like functions across "
        f"{scan_result.total_files} Python files. Changed files in this scan: {scan_result.changed_files}."
    )
    return ProjectAnalysis(
        framework=framework,
        framework_confidence=confidence,
        llm_provider=provider,
        agents=agents[:8],
        tools=sorted(tool_names)[:20],
        entry_point=entry_point,
        communication_pattern=communication_pattern,
        summary=summary,
    )


def _extract_json_object(raw_response: str) -> str:
    raw_response = raw_response.strip()
    if raw_response.startswith("```json"):
        raw_response = raw_response[7:]
    if raw_response.startswith("```"):
        raw_response = raw_response[3:]
    if raw_response.endswith("```"):
        raw_response = raw_response[:-3]
    raw_response = raw_response.strip()

    try:
        json.loads(raw_response)
        return raw_response
    except Exception:
        pass

    match = re.search(r"\{.*\}", raw_response, flags=re.DOTALL)
    if match:
        return match.group(0).strip()
    return raw_response


def _query_ollama(prompt: str, json_format: bool = True) -> str:
    """Send a prompt to Ollama and return the response."""
    url = f"{Config.OLLAMA_BASE_URL}/chat/completions"

    base_payload = {
        "model": Config.OLLAMA_MODEL,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You analyze Python agent codebases. "
                    "Return exactly one valid JSON object and no prose."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.0,
        "max_tokens": 700,
    }

    try:
        payload = dict(base_payload)
        if json_format:
            payload["response_format"] = {"type": "json_object"}

        resp = requests.post(url, json=payload, timeout=Config.LLM_TIMEOUT)
        if resp.status_code >= 400 and json_format:
            payload.pop("response_format", None)
            resp = requests.post(url, json=payload, timeout=Config.LLM_TIMEOUT)
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"]
    except Exception as e:
        logger.warning("LLM query failed during onboarding analysis: %s", e)
        return "{}"


def analyze_project(scan_result: ScanResult) -> ProjectAnalysis:
    """
    Analyze the scanned project using the configured LLM.
    """
    if scan_result.total_files == 0:
        return ProjectAnalysis(
            framework=FrameworkType.UNKNOWN,
            summary="No Python files found to analyze."
        )

    heuristic = _build_heuristic_analysis(scan_result)

    # 1. Prepare context map (imports, classes, decorators)
    context_lines = []
    
    # Collect global imports to hint framework
    all_imports = set()
    for f in scan_result.files:
        all_imports.update(f.imports)
    
    # 2. Extract potential agent files (heuristics)
    agent_like_files = []
    for f in scan_result.files:
        # Check if it has agent-like classes/imports
        is_agent_like = any(kw in str(f.imports).lower() for kw in ["crew", "agent", "langchain", "autogen", "openai"]) or \
                        any("Agent" in c or "Crew" in c for c in f.classes)
        if is_agent_like:
            agent_like_files.append(f)
            
    # Keep the prompt tight; the LLM should classify, not reconstruct the whole repo.
    targets = agent_like_files[:6] if agent_like_files else scan_result.files[:4]
    
    for f in targets:
        context_lines.append(f"File: {f.relative_path}")
        if f.imports:
            context_lines.append(f"  Imports: {', '.join(f.imports[:15])}")
        if f.classes:
            context_lines.append(f"  Classes: {', '.join(f.classes)}")
        if f.functions:
            context_lines.append(f"  Functions: {', '.join(f.functions[:15])}")
        if f.decorators:
            context_lines.append(f"  Decorators: {', '.join(f.decorators)}")
        context_lines.append("")

    context_str = "\n".join(context_lines)
    if len(context_str) > 4500:
        context_str = context_str[:4500]
    
    # 3. Build the prompt
    prompt = f"""You are an expert AI system architect analyzer. Given the structural metadata of a Python repository, determine what multi-agent framework they are using, the LLM provider, and list the agents and tools.

Available Frameworks (exact match): {", ".join([f.value for f in FrameworkType])}
Available LLM Providers (exact match): {", ".join([p.value for p in LLMProvider])}

Heuristic baseline:
{{
    "framework": "{heuristic.framework}",
    "framework_confidence": {heuristic.framework_confidence},
    "llm_provider": "{heuristic.llm_provider}",
    "entry_point": {json.dumps(heuristic.entry_point)},
    "tools": {json.dumps(heuristic.tools[:12])},
    "agents": {json.dumps([a.model_dump() for a in heuristic.agents[:8]])}
}}

Codebase Metadata:
{context_str}

Respond STRICTLY with valid JSON. Do NOT include markdown wrap (```json) or any explanation.
If uncertain, keep the heuristic baseline values and lower confidence.
Use this EXACT schema:
{{
    "framework": "crewai|langchain|autogen|openai_agents|autogpt|agno|smolagents|custom|unknown",
    "framework_confidence": 0.0 to 1.0,
    "llm_provider": "openai|anthropic|ollama|azure_openai|google|cohere|mistral|local|unknown",
    "agents": [
        {{"name": "AgentName", "class_name": "ClassName", "tools": ["tool1", "tool2"], "role": null, "file_path": ""}}
    ],
    "tools": ["list of discovered tool names"],
    "entry_point": "filename.py if obvious, else null",
    "communication_pattern": "sequential|hierarchical|parallel|blackboard|null",
    "summary": "1-2 sentence overview of what this multi-agent system does"
}}
"""

    raw_response = _query_ollama(prompt)
    raw_response = _extract_json_object(raw_response)

    # 4. Parse the response
    try:
        data = json.loads(raw_response)
        
        agents = []
        for ag in data.get("agents", []):
            agents.append(AgentInfo(
                name=ag.get("name", "UnknownAgent"),
                class_name=ag.get("class_name"),
                tools=ag.get("tools", []),
                role=ag.get("role"),
                file_path=ag.get("file_path", ""),
            ))
        if "agents" not in data:
            # No usable reply (for example no model server): keep what the heuristics found.
            agents = heuristic.agents
            
        return ProjectAnalysis(
            framework=data.get("framework", heuristic.framework),
            framework_confidence=data.get("framework_confidence", heuristic.framework_confidence),
            llm_provider=data.get("llm_provider", heuristic.llm_provider),
            agents=agents,
            tools=data.get("tools", heuristic.tools),
            entry_point=data.get("entry_point", heuristic.entry_point),
            communication_pattern=data.get("communication_pattern", heuristic.communication_pattern),
            summary=data.get("summary", heuristic.summary or "Analysis completed."),
            raw_llm_response=raw_response,
        )
        
    except json.JSONDecodeError:
        logger.info("LLM response was not valid JSON; falling back to heuristic onboarding analysis.")
        heuristic.raw_llm_response = raw_response
        heuristic.summary = heuristic.summary + " LLM refinement failed; using heuristic analysis."
        return heuristic
