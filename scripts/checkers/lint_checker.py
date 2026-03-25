"""Lint checker: detects project language and runs lint on changed files only."""

import subprocess
import os
from typing import List
from scripts.utils.language_detector import detect_project_language


def run(pr_info: dict, changed_files: List[str], diff: str) -> dict:
    """Detect project language and run lint on changed_files only."""
    repo_root = os.getcwd()
    lang = detect_project_language(repo_root)

    if lang["lint_tool"] is None:
        return {
            "status": "warning",
            "summary": "No lint tool detected",
            "details": [],
        }

    existing_files = [f for f in changed_files if os.path.exists(os.path.join(repo_root, f))]

    if not existing_files:
        return {
            "status": "warning",
            "summary": "No changed files to lint",
            "details": [],
        }

    lint_tool_parts = lang["lint_tool"].split()
    cmd = lint_tool_parts + [os.path.join(repo_root, f) for f in existing_files]
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        cwd=repo_root,
    )

    if result.returncode != 0:
        details = [line for line in result.stdout.splitlines() if line.strip()]
        return {
            "status": "fail",
            "summary": f"Lint failed with exit code {result.returncode}",
            "details": details,
        }

    return {
        "status": "pass",
        "summary": "Lint passed",
        "details": [],
    }
