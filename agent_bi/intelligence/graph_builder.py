"""
AgentBI Intelligence — DAG Builder v2 (Step 4.2)

Reconstructs a validated DAG from a raw list of span dictionaries.
Handles orphan spans, multi-root structures, cycles, concurrency, and assigns hierarchical layers.
"""
from typing import Dict, Any, List, Optional, Set
from collections import defaultdict

class GraphBuilder:
    
    @staticmethod
    def build(spans: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Build a guaranteed-valid DAG from a list of span dicts.
        Expected span keys: span_id, parent_span_id, span_type, start_time, end_time, attributes
        """
        if not spans:
            return {"nodes": [], "edges": [], "roots": [], "summary": {}}

        # Sort spans by start_time for temporal fallbacks
        spans = sorted(spans, key=lambda s: s.get("start_time") or "")
        
        span_map: Dict[str, Dict[str, Any]] = {s["span_id"]: s for s in spans}
        span_ids: Set[str] = set(span_map.keys())

        nodes: List[Dict[str, Any]] = []
        edges: List[Dict[str, Any]] = []
        roots: List[str] = []
        orphans: List[str] = []

        children: Dict[str, List[str]] = defaultdict(list)

        for span in spans:
            # Parse times
            start = span.get("start_time")
            end = span.get("end_time")
            
            # Use precalculated duration or calc it if missing
            duration_ms = span.get("duration_ms")
            # If not provided but we have ISO strings, we'd calculate it. 
            # Assuming main.py provides it or we leave it.

            attrs = span.get("attributes", {})
            span_type = span.get("span_type", "UNKNOWN")
            
            node: Dict[str, Any] = {
                "id": span["span_id"],
                "type": span_type,
                "label": attrs.get("function") or attrs.get("name") or attrs.get("block_name") or span_type,
                "start": start,
                "end": end,
                "duration_ms": duration_ms,
                "attributes": attrs,
                "is_root": False,
                "is_orphan": False,
                "layer": 0,  # To be assigned
            }

            parent_id = span.get("parent_span_id")

            if not parent_id:
                node["is_root"] = True
                roots.append(span["span_id"])
            elif parent_id in span_ids:
                edges.append({
                    "source": parent_id,
                    "target": span["span_id"],
                    "type": "causal",
                })
                children[parent_id].append(span["span_id"])
            else:
                node["is_orphan"] = True
                orphans.append(span["span_id"])

                # Temporal fallback
                fallback_parent = GraphBuilder._find_temporal_parent(spans, span, span_ids)
                if fallback_parent:
                    edges.append({
                        "source": fallback_parent,
                        "target": span["span_id"],
                        "type": "temporal_fallback",
                    })
                    children[fallback_parent].append(span["span_id"])
                else:
                    node["is_root"] = True
                    roots.append(span["span_id"])

            nodes.append(node)

        # ── Cycle guard ──
        edges = GraphBuilder._remove_cycles(edges, span_ids)
        
        # ── Rebuild Adjacency after cycle removal ──
        clean_children = defaultdict(list)
        for e in edges:
            clean_children[e["source"]].append(e["target"])

        # ── Layer Assignment (BFS) ──
        GraphBuilder._assign_layers(nodes, clean_children, roots)

        # ── Detect concurrent spans ──
        concurrency_groups = GraphBuilder._detect_concurrency(spans)

        return {
            "nodes": nodes,
            "edges": edges,
            "roots": roots,
            "orphans": orphans,
            "concurrency_groups": concurrency_groups,
            "summary": {
                "total_nodes": len(nodes),
                "total_edges": len(edges),
                "root_count": len(roots),
                "orphan_count": len(orphans),
            },
        }

    @staticmethod
    def _find_temporal_parent(
        spans: List[Dict[str, Any]], current: Dict[str, Any], valid_ids: Set[str]
    ) -> Optional[str]:
        best = None
        current_start = current.get("start_time")
        if not current_start:
            return None
            
        for s in spans:
            if s["span_id"] == current["span_id"]:
                continue
            if s["span_id"] not in valid_ids:
                continue
            s_start = s.get("start_time")
            if s_start and s_start < current_start:
                if best is None or s_start > best.get("start_time", ""):
                    best = s
        return best["span_id"] if best else None

    @staticmethod
    def _remove_cycles(
        edges: List[Dict[str, Any]], node_ids: Set[str]
    ) -> List[Dict[str, Any]]:
        adj: Dict[str, List[str]] = defaultdict(list)
        for e in edges:
            adj[e["source"]].append(e["target"])

        visited: Set[str] = set()
        in_stack: Set[str] = set()
        back_edges: Set[tuple] = set()

        def dfs(node: str):
            visited.add(node)
            in_stack.add(node)
            for child in adj.get(node, []):
                if child in in_stack:
                    back_edges.add((node, child))
                elif child not in visited:
                    dfs(child)
            in_stack.discard(node)

        for nid in node_ids:
            if nid not in visited:
                dfs(nid)

        if not back_edges:
            return edges
        return [e for e in edges if (e["source"], e["target"]) not in back_edges]
        
    @staticmethod
    def _assign_layers(nodes: List[Dict], children: Dict[str, List[str]], roots: List[str]):
        """Assign BFS depth layer to each node for layout rendering."""
        node_map = {n["id"]: n for n in nodes}
        queue = [(r, 0) for r in roots]
        visited = set()
        
        while queue:
            curr_id, depth = queue.pop(0)
            if curr_id in visited:
                continue
            visited.add(curr_id)
            
            if curr_id in node_map:
                # Keep the deepest layer assignment
                node_map[curr_id]["layer"] = max(node_map[curr_id].get("layer", 0), depth)
                
            for child_id in children.get(curr_id, []):
                if child_id not in visited:
                    queue.append((child_id, depth + 1))

    @staticmethod
    def _detect_concurrency(spans: List[Dict[str, Any]]) -> List[List[str]]:
        groups: List[List[str]] = []
        active: List[Dict] = []

        for span in spans:
            start = span.get("start_time")
            end = span.get("end_time")
            if not start or not end:
                continue
            active = [a for a in active if a.get("end_time") and a["end_time"] > start]
            if active:
                group_ids = [a["span_id"] for a in active] + [span["span_id"]]
                if not groups or set(group_ids) != set(groups[-1]):
                    groups.append(group_ids)
            active.append(span)

        return groups
