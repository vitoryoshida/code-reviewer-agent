"""Coverage checker: compares test coverage between base branch and PR branch."""

import subprocess
import os
import re
from typing import List, Optional
from scripts.utils.language_detector import detect_project_language


def _parse_coverage(output: str, language: str) -> Optional[float]:
    """Extract coverage percentage from command output based on language."""
    if language == "python":
        # pytest --cov output: "TOTAL    ... 85%"
        match = re.search(r'^TOTAL\s+.*?(\d+(?:\.\d+)?)%', output, re.MULTILINE)
        if match:
            return float(match.group(1))

    elif language == "nodejs":
        # jest coverage table: "All files | ... | 85 |"
        match = re.search(r'All files\s*\|[^|]*\|\s*(\d+(?:\.\d+)?)\s*\|', output)
        if match:
            return float(match.group(1))

    elif language == "go":
        # go tool cover -func output: "total:    (statements)  85.0%"
        match = re.search(r'coverage:\s+(\d+(?:\.\d+)?)%\s+of\s+statements', output)
        if match:
            return float(match.group(1))

    return None


def _run_cmd(cmd: str, cwd: str) -> str:
    """Run a shell command and return combined stdout+stderr output."""
    result = subprocess.run(
        cmd,
        shell=True,
        capture_output=True,
        text=True,
        cwd=cwd,
    )
    return result.stdout + result.stderr


def run(pr_info: dict, changed_files: List[str], diff: str) -> dict:
    """Compare test coverage between base branch and PR branch."""
    repo_root = os.getcwd()
    lang = detect_project_language(repo_root)

    if lang["coverage_cmd"] is None:
        return {
            "status": "warning",
            "summary": f"No coverage tool detected for {lang['primary']}",
            "details": [],
        }

    # Get current branch name
    branch_result = subprocess.run(
        ["git", "rev-parse", "--abbrev-ref", "HEAD"],
        capture_output=True,
        text=True,
        cwd=repo_root,
    )
    original_branch = branch_result.stdout.strip()

    stash_applied = False
    try:
        # Stash any working changes
        stash_result = subprocess.run(
            ["git", "stash"],
            capture_output=True,
            text=True,
            cwd=repo_root,
        )
        if "No local changes" not in stash_result.stdout:
            stash_applied = True

        # Checkout base branch
        checkout_result = subprocess.run(
            ["git", "checkout", pr_info["base_branch"]],
            capture_output=True,
            text=True,
            cwd=repo_root,
        )
        if checkout_result.returncode != 0:
            return {
                "status": "warning",
                "summary": f"Could not checkout base branch '{pr_info['base_branch']}'",
                "details": [checkout_result.stderr],
            }

        # Run coverage on base branch
        base_output = _run_cmd(lang["coverage_cmd"], repo_root)
        base_coverage = _parse_coverage(base_output, lang["primary"])

        # Checkout back to PR branch
        checkout_result = subprocess.run(
            ["git", "checkout", original_branch],
            capture_output=True,
            text=True,
            cwd=repo_root,
        )
        if checkout_result.returncode != 0:
            return {
                "status": "warning",
                "summary": f"Could not checkout back to '{original_branch}'",
                "details": [checkout_result.stderr],
            }

        # Restore stashed changes if applicable (after returning to PR branch)
        if stash_applied:
            subprocess.run(
                ["git", "stash", "pop"],
                capture_output=True,
                text=True,
                cwd=repo_root,
            )
            stash_applied = False

        # Run coverage on PR branch
        pr_output = _run_cmd(lang["coverage_cmd"], repo_root)
        pr_coverage = _parse_coverage(pr_output, lang["primary"])

    except Exception as e:
        return {
            "status": "warning",
            "summary": f"Coverage check failed: {e}",
            "details": [],
        }
    finally:
        # Always try to restore state
        current = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True,
            text=True,
            cwd=repo_root,
        ).stdout.strip()
        if current != original_branch:
            subprocess.run(
                ["git", "checkout", original_branch],
                capture_output=True,
                text=True,
                cwd=repo_root,
            )
        if stash_applied:
            subprocess.run(
                ["git", "stash", "pop"],
                capture_output=True,
                text=True,
                cwd=repo_root,
            )

    if base_coverage is None or pr_coverage is None:
        return {
            "status": "warning",
            "summary": "Could not parse coverage output",
            "details": [],
        }

    if pr_coverage < base_coverage:
        delta = pr_coverage - base_coverage
        return {
            "status": "fail",
            "summary": (
                f"Coverage dropped from {base_coverage:.1f}% to {pr_coverage:.1f}% "
                f"(delta: {delta:.1f}%)"
            ),
            "details": [
                f"Base branch coverage: {base_coverage:.1f}%",
                f"PR branch coverage: {pr_coverage:.1f}%",
            ],
        }

    return {
        "status": "pass",
        "summary": f"Coverage maintained: {pr_coverage:.1f}% (base: {base_coverage:.1f}%)",
        "details": [],
    }
