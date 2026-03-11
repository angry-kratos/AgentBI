from typing import Dict, Any, List

def detect_tool_loop(dag: Dict[str, Any], threshold: int = 3) -> List[Dict[str, Any]]:
    """
    Detect instances where the same tool is called repeatedly with identical/similar arguments.
    """
    findings = []
    
    # Extract tool calls ordered chronologically (assumed ordered from DAG builder)
    tool_nodes = [n for n in dag.get("nodes", []) if n.get("type") == "TOOL_CALL"]
    
    if len(tool_nodes) < threshold:
        return findings
        
    consecutive_counts = {}
    current_streak = []
    
    for node in tool_nodes:
        attrs = node.get("attributes", {})
        # Identity of a tool call event (function name + JSON stringified args)
        tool_identity = f"{attrs.get('function')}_{attrs.get('args')}"
        
        if not current_streak:
            current_streak = [node]
            continue
            
        prev_attrs = current_streak[-1].get("attributes", {})
        prev_identity = f"{prev_attrs.get('function')}_{prev_attrs.get('args')}"
        
        if tool_identity == prev_identity:
            current_streak.append(node)
        else:
            # Check if streak broke threshold
            if len(current_streak) >= threshold:
                findings.append({
                    "detector": "tool_loop",
                    "severity": "critical",
                    "confidence": 0.95,
                    "description": f"Tool '{prev_attrs.get('function')}' was called {len(current_streak)} consecutive times with identical arguments.",
                    "nodes": [n["id"] for n in current_streak]
                })
            # Reset
            current_streak = [node]
            
    # Final check
    if len(current_streak) >= threshold:
        prev_attrs = current_streak[-1].get("attributes", {})
        findings.append({
            "detector": "tool_loop",
            "severity": "critical",
            "confidence": 0.95,
            "description": f"Tool '{prev_attrs.get('function')}' was called {len(current_streak)} consecutive times with identical arguments.",
            "nodes": [n["id"] for n in current_streak]
        })
        
    return findings

def detect_context_bloat(dag: Dict[str, Any], token_growth_threshold: int = 1500) -> List[Dict[str, Any]]:
    """
    Detect when the prompt size grows unsustainably fast between LLM calls.
    """
    findings = []
    llm_nodes = [n for n in dag.get("nodes", []) if n.get("type") == "LLM_CALL"]
    
    if len(llm_nodes) < 2:
         return findings
         
    for i in range(1, len(llm_nodes)):
        prev_node = llm_nodes[i-1]
        curr_node = llm_nodes[i]
        
        prev_tokens = prev_node.get("attributes", {}).get("prompt_tokens", 0)
        curr_tokens = curr_node.get("attributes", {}).get("prompt_tokens", 0)
        
        if not curr_tokens or not prev_tokens:
            continue
            
        growth = curr_tokens - prev_tokens
        
        if growth > token_growth_threshold:
            findings.append({
                "detector": "context_bloat",
                "severity": "warning",
                "confidence": 0.85,
                "description": f"Context size spiked by {growth} tokens in a single step (Threshold: {token_growth_threshold}). Risk of context window exhaustion.",
                "nodes": [prev_node["id"], curr_node["id"]],
                "metrics": {"growth": growth, "from": prev_tokens, "to": curr_tokens}
            })
            
    return findings
    

def detect_evidence_mismatch(dag: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Detect when an LLM claims an action without corresponding tool/artifact spans.
    Rough deterministic proxy using text scanning inside responses.
    """
    findings = []
    # Very basic string match for a V1
    suspect_phrases = ["I have updated the file", "I saved the document", "File successfully written"]
    
    llm_nodes = [n for n in dag.get("nodes", []) if n.get("type") == "LLM_CALL"]
    artifact_nodes = [n for n in dag.get("nodes", []) if n.get("type") == "ARTIFACT_CHANGE"]
    
    # If there are NO artifact changes in the entire trace, but the model claims to have done one
    for node in llm_nodes:
        response_text = node.get("attributes", {}).get("response_content", "")
        # For our mock implementation, we don't capture full response_content to save space in the DB, 
        # so this is mostly structural stub for V1.
        if any(phrase.lower() in str(response_text).lower() for phrase in suspect_phrases):
             if len(artifact_nodes) == 0:
                 findings.append({
                    "detector": "evidence_mismatch",
                    "severity": "high",
                    "confidence": 0.8,
                    "description": "Agent claimed to modify a file but no ARTIFACT_CHANGE events were recorded.",
                    "nodes": [node["id"]]
                })
                 
    return findings
