"""Result formatting utilities for terminal output and GitHub PR comments."""

from typing import List

STATUS_ICONS = {"pass": "✅", "fail": "❌", "warning": "⚠️"}


def format_terminal_line(agent_name: str, status: str, message: str) -> str:
    """Return a formatted terminal line: '[AGENT_NAME] icon message'"""
    icon = STATUS_ICONS.get(status, "")
    return f"[{agent_name.upper()}] {icon} {message}"


def format_github_comment(agent_name: str, status: str, summary: str, details: List[str]) -> str:
    """Return a markdown string for a GitHub PR comment.

    Format:
        ## [icon] Agent Name — status
        summary text

        **Details:**
        - detail 1
        - detail 2
        ...

    If details is empty, the Details section is omitted.
    Agent name is formatted as title case with spaces (e.g., 'build_checker' → 'Build Checker').
    """
    icon = STATUS_ICONS.get(status, "")
    formatted_name = agent_name.replace("_", " ").title()
    lines = [
        f"## {icon} {formatted_name} — {status}",
        "",
        summary,
    ]

    if details:
        lines.append("")
        lines.append("**Details:**")
        for detail in details:
            lines.append(f"- {detail}")

    return "\n".join(lines)
