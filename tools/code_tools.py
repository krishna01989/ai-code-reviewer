"""
TOOLS — These are the "hands" of our agent.
Each function does one concrete thing. The agent decides when to call them.

Interview concept: Tools turn an LLM into an agent. Without tools,
it can only reason. With tools, it can ACT on the real world.
"""

import os
import ast
import json
from pathlib import Path


def read_file(file_path: str) -> dict:
    """Read a source code file and return its contents."""
    try:
        path = Path(file_path).expanduser().resolve()
        if not path.exists():
            return {"error": f"File not found: {file_path}"}
        if path.stat().st_size > 50_000:  # 50KB limit
            return {"error": "File too large (>50KB). Use a smaller file."}
        content = path.read_text(encoding="utf-8", errors="replace")
        return {
            "file_path": str(path),
            "content": content,
            "lines": content.count("\n") + 1,
            "size_bytes": path.stat().st_size,
        }
    except Exception as e:
        return {"error": str(e)}


def list_files(directory: str, extension: str = ".py") -> dict:
    """List all source files in a directory with the given extension."""
    try:
        path = Path(directory).expanduser().resolve()
        if not path.exists():
            return {"error": f"Directory not found: {directory}"}
        files = []
        for f in path.rglob(f"*{extension}"):
            # Skip hidden dirs, __pycache__, venv
            if any(part.startswith((".","__")) or part in ("venv","node_modules")
                   for part in f.parts):
                continue
            files.append(str(f))
        return {"files": files[:20], "total_found": len(files)}  # cap at 20
    except Exception as e:
        return {"error": str(e)}


def check_python_syntax(file_path: str) -> dict:
    """Parse a Python file and report syntax errors."""
    result = read_file(file_path)
    if "error" in result:
        return result
    try:
        ast.parse(result["content"])
        return {"syntax_ok": True, "file_path": file_path}
    except SyntaxError as e:
        return {
            "syntax_ok": False,
            "file_path": file_path,
            "error": str(e),
            "line": e.lineno,
        }


def search_pattern(file_path: str, pattern: str) -> dict:
    """Search for a text pattern in a file, returns matching lines."""
    result = read_file(file_path)
    if "error" in result:
        return result
    matches = []
    for i, line in enumerate(result["content"].splitlines(), 1):
        if pattern.lower() in line.lower():
            matches.append({"line": i, "content": line.rstrip()})
    return {"pattern": pattern, "matches": matches, "count": len(matches)}


def write_report(output_path: str, content: str) -> dict:
    """Write the final review report to a Markdown file."""
    try:
        path = Path(output_path).expanduser().resolve()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return {"success": True, "report_path": str(path)}
    except Exception as e:
        return {"error": str(e)}


# ─── Tool registry ────────────────────────────────────────────────────────────
# This is what we hand to Claude: a description of every tool so it knows
# WHAT each tool does and WHEN to call it (via function calling / tool use).

TOOL_DEFINITIONS = [
    {
        "name": "read_file",
        "description": "Read the full content of a source code file. Use this to examine code before reviewing it.",
        "input_schema": {
            "type": "object",
            "properties": {
                "file_path": {"type": "string", "description": "Absolute or relative path to the file"}
            },
            "required": ["file_path"],
        },
    },
    {
        "name": "list_files",
        "description": "List all source files in a directory filtered by extension. Use this to discover what files exist before reading them.",
        "input_schema": {
            "type": "object",
            "properties": {
                "directory": {"type": "string", "description": "Path to the directory to scan"},
                "extension": {"type": "string", "description": "File extension to filter by, e.g. '.py', '.js'", "default": ".py"},
            },
            "required": ["directory"],
        },
    },
    {
        "name": "check_python_syntax",
        "description": "Check if a Python file has syntax errors. Always run this before deeper review.",
        "input_schema": {
            "type": "object",
            "properties": {
                "file_path": {"type": "string", "description": "Path to the Python file to check"}
            },
            "required": ["file_path"],
        },
    },
    {
        "name": "search_pattern",
        "description": "Search for a text pattern inside a file. Useful for finding specific anti-patterns, TODO comments, hardcoded secrets, etc.",
        "input_schema": {
            "type": "object",
            "properties": {
                "file_path": {"type": "string", "description": "Path to the file"},
                "pattern": {"type": "string", "description": "Text pattern to search for (case-insensitive)"},
            },
            "required": ["file_path", "pattern"],
        },
    },
    {
        "name": "write_report",
        "description": "Write the final code review report as a Markdown file. Call this ONLY when the review is complete.",
        "input_schema": {
            "type": "object",
            "properties": {
                "output_path": {"type": "string", "description": "Where to save the report, e.g. 'review_report.md'"},
                "content": {"type": "string", "description": "Full Markdown content of the review report"},
            },
            "required": ["output_path", "content"],
        },
    },
]

# Map tool names to actual Python functions
TOOL_FUNCTIONS = {
    "read_file": read_file,
    "list_files": list_files,
    "check_python_syntax": check_python_syntax,
    "search_pattern": search_pattern,
    "write_report": write_report,
}
