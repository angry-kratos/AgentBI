"""
Robust DAG reconstruction from raw SpanRecords.
Handles orphan spans, out-of-order timestamps, multi-root structures, and cycles.
"""
from typing import Dict, Any, List, Optional, Set
from sqlmodel import Session, select
from collections import defaultdict

from agent_bi.api.models.database import SpanRecord


class GraphBuilder:
    def __init__(self, db: Session, session_id: str):
        self.db = db
        self.session_id = session_id

    def build_snapshot(self) -> Dict[str, Any]:
        """Fetch all spans and reconstruct a validated DAG snapshot."""
        spans = self.db.exec(
            select(SpanRecord)
            .where(SpanRecord.session_id == self.session_id)
            .order_by(SpanRecord.start_time)
        ).all()

        if not spans:
            return {"session_id": self.session_id, "nodes": [], "edges": [], "roots": [], "summary": {}}

        span_map: Dict[str, SpanRecord] = {s.span_id: s for s in spans}
        span_ids: Set[str] = set(span_map.keys())

        nodes: List[Dict[str, Any]] = []
        edges: List[Dict[str, Any]] = []
        roots: List[str] = []
        orphans: List[str] = []

        # Build adjacency for cycle detection
        children: Dict[str, List[str]] = defaultdict(list)

        for span in spans:
            # ── Build node ──
            duration_ms = None
            if span.start_time and span.end_time:
                duration_ms = round((span.end_time - span.start_time).total_seconds() * 1000, 1)

            node: Dict[str, Any] = {
                "id": span.span_id,
                "type": span.span_type,
                "label": (span.attributes or {}).get("function", span.span_type),
                "start": span.start_time.isoformat() if span.start_time else None,
                "end": span.end_time.isoformat() if span.end_time else None,
                "duration_ms": duration_ms,
                "attributes": span.attributes or {},
                "is_root": False,
                "is_orphan": False,
            }

            parent_id = span.parent_span_id

            if not parent_id:
                # Genuine root span
                node["is_root"] = True
                roots.append(span.span_id)
            elif parent_id in span_ids:
                # Valid parent → add causal edge
                edges.append({
                    "source": parent_id,
                    "target": span.span_id,
                    "type": "causal",
                })
                children[parent_id].append(span.span_id)
            else:
                # Orphan: parent_span_id doesn't exist in this session.
                # Temporal fallback: attach to nearest preceding span by start_time.
                node["is_orphan"] = True
                orphans.append(span.span_id)

                fallback_parent = self._find_temporal_parent(spans, span, span_ids)
                if fallback_parent:
                    edges.append({
                        "source": fallback_parent,
                        "target": span.span_id,
                        "type": "temporal_fallback",
                    })
                    children[fallback_parent].append(span.span_id)
                else:
                    # Truly isolated — make it a root
                    node["is_root"] = True
                    roots.append(span.span_id)

            nodes.append(node)

        # ── Cycle guard ──
        edges = self._remove_cycles(edges, span_ids)

        # ── Detect concurrent spans ──
        concurrency_groups = self._detect_concurrency(spans)

        return {
            "session_id": self.session_id,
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
        spans: List[SpanRecord], current: SpanRecord, valid_ids: Set[str]
    ) -> Optional[str]:
        """Find the nearest span that started before this one as a fallback parent."""
        best: Optional[SpanRecord] = None
        for s in spans:
            if s.span_id == current.span_id:
                continue
            if s.span_id not in valid_ids:
                continue
            if s.start_time and current.start_time and s.start_time < current.start_time:
                if best is None or s.start_time > best.start_time:
                    best = s
        return best.span_id if best else None

    @staticmethod
    def _remove_cycles(
        edges: List[Dict[str, Any]], node_ids: Set[str]
    ) -> List[Dict[str, Any]]:
        """Remove edges that would create cycles using DFS."""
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
    def _detect_concurrency(spans: List[SpanRecord]) -> List[List[str]]:
        """Identify groups of spans that overlap in execution time."""
        groups: List[List[str]] = []
        active: List[SpanRecord] = []

        for span in spans:
            if not span.start_time or not span.end_time:
                continue
            # Prune ended spans
            active = [a for a in active if a.end_time and a.end_time > span.start_time]
            if active:
                # This span overlaps with active ones
                group_ids = [a.span_id for a in active] + [span.span_id]
                # Only append if this is a new group
                if not groups or set(group_ids) != set(groups[-1]):
                    groups.append(group_ids)
            active.append(span)

        return groups
