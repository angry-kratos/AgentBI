"""Project scanner with structural metadata and file hashing."""

from __future__ import annotations

import ast
import hashlib
import os
import time
from pathlib import Path

from agent_bi.core.config import Config
from agent_bi.core.models import FileInfo, ScanResult


class CodeVisitor(ast.NodeVisitor):
    """AST visitor to extract structural metadata from Python code."""

    def __init__(self):
        self.imports: list[str] = []
        self.classes: list[str] = []
        self.functions: list[str] = []
        self.decorators: list[str] = []

    def visit_Import(self, node: ast.Import):
        for alias in node.names:
            self.imports.append(alias.name)
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom):
        if node.module:
            self.imports.append(node.module)
        self.generic_visit(node)

    def visit_ClassDef(self, node: ast.ClassDef):
        self.classes.append(node.name)
        for dec in node.decorator_list:
            if isinstance(dec, ast.Name):
                self.decorators.append(dec.id)
            elif isinstance(dec, ast.Call) and isinstance(dec.func, ast.Name):
                self.decorators.append(dec.func.id)
            elif isinstance(dec, ast.Attribute):
                self.decorators.append(dec.attr)
        self.generic_visit(node)

    def visit_FunctionDef(self, node: ast.FunctionDef):
        self.functions.append(node.name)
        for dec in node.decorator_list:
            if isinstance(dec, ast.Name):
                self.decorators.append(dec.id)
            elif isinstance(dec, ast.Call) and isinstance(dec.func, ast.Name):
                self.decorators.append(dec.func.id)
            elif isinstance(dec, ast.Attribute):
                self.decorators.append(dec.attr)
        self.generic_visit(node)


def is_ignored(path: Path, root: Path) -> bool:
    rel = path.relative_to(root).parts
    for part in rel:
        if part in Config.SCAN_SKIP_DIRS:
            return True
        if part.startswith("."):
            return True
    return False


def _file_hash(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()[:16]


def _classify_role(relative_path: str, imports: list[str], classes: list[str], functions: list[str]) -> str:
    path_lower = relative_path.lower()
    import_blob = " ".join(imports).lower()
    class_blob = " ".join(classes).lower()
    function_blob = " ".join(functions).lower()

    if path_lower.endswith(("main.py", "app.py", "run.py")):
        return "entry_point"
    if any(token in import_blob for token in ["crewai", "langchain", "langgraph", "autogen", "agent"]):
        return "agent"
    if any(token in class_blob for token in ["agent", "crew", "workflow", "graph"]):
        return "agent"
    if any(token in function_blob for token in ["tool", "search", "fetch", "lookup", "write_file", "save_file"]):
        return "tool"
    if "memory" in path_lower or "memory" in function_blob:
        return "memory"
    if "config" in path_lower or path_lower.endswith((".yml", ".yaml", ".json", ".toml")):
        return "config"
    return "other"


def scan_project(project_path: str, previous_hashes: dict[str, str] | None = None) -> ScanResult:
    """Scan a project directory for Python files and extract metadata."""
    start_time = time.time()
    root = Path(project_path).resolve()

    if not root.exists() or not root.is_dir():
        raise ValueError(f"Project path {project_path} does not exist or is not a directory.")

    previous_hashes = previous_hashes or {}
    scanned_files: list[FileInfo] = []
    changed_files = 0
    unchanged_files = 0

    for current_dir, dirs, files in os.walk(root):
        curr_path = Path(current_dir)
        dirs[:] = [d for d in dirs if not is_ignored(curr_path / d, root)]

        for file_name in files:
            file_path = curr_path / file_name
            if file_path.suffix not in Config.SCAN_EXTENSIONS:
                continue
            if is_ignored(file_path, root):
                continue

            try:
                size_bytes = file_path.stat().st_size
                if size_bytes > Config.MAX_FILE_SCAN_SIZE:
                    continue

                with open(file_path, "r", encoding="utf-8") as handle:
                    content = handle.read()

                snippet = "\n".join(content.splitlines()[:50])
                file_hash = _file_hash(content)

                try:
                    tree = ast.parse(content, filename=str(file_path))
                    visitor = CodeVisitor()
                    visitor.visit(tree)
                except SyntaxError:
                    continue

                relative_path = str(file_path.relative_to(root))
                changed = previous_hashes.get(relative_path) != file_hash
                changed_files += int(changed)
                unchanged_files += int(not changed)
                role = _classify_role(relative_path, visitor.imports, visitor.classes, visitor.functions)

                scanned_files.append(
                    FileInfo(
                        path=str(file_path),
                        relative_path=relative_path,
                        size_bytes=size_bytes,
                        role=role,
                        file_hash=file_hash,
                        changed=changed,
                        imports=sorted(set(visitor.imports)),
                        classes=sorted(set(visitor.classes)),
                        functions=sorted(set(visitor.functions)),
                        decorators=sorted(set(visitor.decorators)),
                        snippet=snippet,
                    )
                )
            except Exception:
                continue

    duration_ms = (time.time() - start_time) * 1000.0
    return ScanResult(
        project_path=str(root),
        total_files=len(scanned_files),
        files=scanned_files,
        scan_duration_ms=duration_ms,
        changed_files=changed_files,
        unchanged_files=unchanged_files,
    )
