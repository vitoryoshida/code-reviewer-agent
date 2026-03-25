"""GitHub CLI client utilities using subprocess to call the `gh` CLI."""

import json
import subprocess


def _run_gh(*args: str) -> str:
    """Run a gh CLI command and return stdout. Raises RuntimeError on non-zero exit."""
    result = subprocess.run(
        ["gh", *args],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip())
    return result.stdout


def detect_open_pr() -> int | None:
    """Run `gh pr view --json number` on current branch. Return PR number or None if no open PR."""
    try:
        output = _run_gh("pr", "view", "--json", "number")
        data = json.loads(output)
        return data["number"]
    except RuntimeError:
        return None


def get_pr_info(pr_number: int) -> dict:
    """Return dict with: number, title, body, base_branch, head_branch, commits, changed_files.

    Uses: gh pr view <N> --json number,title,body,baseRefName,headRefName,commits,files
    Maps 'files' to changed_files (list of file paths).
    Maps 'commits' to list of {sha, message} from the messageHeadline field.
    """
    output = _run_gh(
        "pr", "view", str(pr_number),
        "--json", "number,title,body,baseRefName,headRefName,commits,files",
    )
    data = json.loads(output)
    return {
        "number": data["number"],
        "title": data["title"],
        "body": data["body"],
        "base_branch": data["baseRefName"],
        "head_branch": data["headRefName"],
        "commits": [
            {"sha": c["oid"], "message": c["messageHeadline"]}
            for c in data.get("commits", [])
        ],
        "changed_files": [f["path"] for f in data.get("files", [])],
    }


def get_pr_diff(pr_number: int) -> str:
    """Return raw unified diff text. Uses: gh pr diff <N>"""
    return _run_gh("pr", "diff", str(pr_number))


def get_changed_files(pr_number: int) -> list[str]:
    """Return list of file paths changed in the PR. Uses: gh pr diff --name-only <N>"""
    output = _run_gh("pr", "diff", "--name-only", str(pr_number))
    return [line for line in output.splitlines() if line.strip()]


def post_pr_comment(pr_number: int, body: str) -> None:
    """Post a comment on the PR. Uses: gh pr comment <N> --body <body>"""
    _run_gh("pr", "comment", str(pr_number), "--body", body)
