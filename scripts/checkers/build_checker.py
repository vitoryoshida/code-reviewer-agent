"""Build checker: detects project language and runs the build command."""

import subprocess
import os
from typing import List
from scripts.utils.language_detector import detect_project_language


def run(pr_info: dict, changed_files: List[str], diff: str) -> dict:
    """Detect project language and run the build command."""
    repo_root = os.getcwd()
    lang = detect_project_language(repo_root)

    if lang["build_cmd"] is None:
        return {
            "status": "warning",
            "summary": f"No build command detected for {lang['primary']}",
            "details": [],
        }

    result = subprocess.run(
        lang["build_cmd"],
        shell=True,
        capture_output=True,
        text=True,
        cwd=repo_root,
    )

    if result.returncode != 0:
        details = [line for line in result.stderr.splitlines() if line.strip()]
        if not details:
            details = [line for line in result.stdout.splitlines() if line.strip()]
        return {
            "status": "fail",
            "summary": f"Build failed with exit code {result.returncode}",
            "details": details,
        }

    return {
        "status": "pass",
        "summary": "Build passed",
        "details": [],
    }
