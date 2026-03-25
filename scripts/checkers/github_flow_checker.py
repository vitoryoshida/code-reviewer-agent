"""GitHub Flow checker: validates branch naming and PR conventions."""

import re


def run(pr_info: dict, changed_files: list[str], diff: str) -> dict:
    """Validate GitHub Flow conventions."""
    violations = []

    head_branch = pr_info["head_branch"]
    base_branch = pr_info["base_branch"]
    body = pr_info.get("body") or ""

    # Rule 1: Branch name matches conventional prefix pattern
    branch_pattern = r'^(feature|fix|hotfix|chore|docs|refactor)/'
    branch_valid = bool(re.match(branch_pattern, head_branch))
    if not branch_valid:
        violations.append(
            f"Branch name '{head_branch}' does not follow convention "
            f"(feature/, fix/, hotfix/, chore/, docs/, refactor/)"
        )

    # Rule 2: PR body is non-empty and not just whitespace
    if not body.strip():
        violations.append("PR description is empty")

    # Rule 3: PRs targeting master must come from a conventionally named branch
    if base_branch == "master" and not branch_valid:
        violations.append(
            "PRs to master must come from a conventionally named branch"
        )

    if violations:
        return {
            "status": "fail",
            "summary": f"{len(violations)} GitHub Flow violation(s) found",
            "details": violations,
        }

    return {
        "status": "pass",
        "summary": "GitHub Flow conventions are valid",
        "details": [],
    }
