"""Commit checker: verifies all commit messages are written in English."""

from typing import List
from langdetect import detect, LangDetectException, DetectorFactory

DetectorFactory.seed = 0


def run(pr_info: dict, changed_files: List[str], diff: str) -> dict:
    """Check all commit messages in pr_info["commits"] are in English."""
    commits = pr_info["commits"]  # list of {"sha": str, "message": str}

    non_english = []
    for commit in commits:
        sha = commit["sha"]
        message = commit["message"]
        try:
            if len(message.strip()) < 15:
                continue  # too short to reliably detect language, treat as pass
            lang = detect(message)
            if lang != "en":
                non_english.append(commit)
        except LangDetectException:
            # Cannot determine language — treat as pass
            pass

    if non_english:
        details = [
            f"{c['sha'][:7]}: {c['message'][:60]}" for c in non_english
        ]
        return {
            "status": "fail",
            "summary": f"{len(non_english)} commit message(s) appear to be non-English",
            "details": details,
        }

    return {
        "status": "pass",
        "summary": "All commit messages are in English",
        "details": [],
    }
