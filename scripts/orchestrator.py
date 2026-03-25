"""Orchestrator for PR review: runs 5 Python checkers in parallel and posts results."""

import argparse
import concurrent.futures
import sys

from scripts.utils import gh_client, result_formatter
from scripts.checkers import (
    build_checker,
    lint_checker,
    commit_checker,
    github_flow_checker,
    coverage_checker,
)

CHECKERS = {
    "build_checker": build_checker,
    "lint_checker": lint_checker,
    "commit_checker": commit_checker,
    "github_flow_checker": github_flow_checker,
    "coverage_checker": coverage_checker,
}


def run_checker(name, checker, pr_info, changed_files, diff):
    """Run a single checker, catching any exceptions and treating them as warnings."""
    try:
        result = checker.run(pr_info, changed_files, diff)
    except Exception as e:
        result = {
            "status": "fail",
            "summary": f"Checker raised exception: {e}",
            "details": [],
        }
    return name, result


def main():
    parser = argparse.ArgumentParser(description="Run PR review checks.")
    parser.add_argument("--pr", type=int, default=None, help="PR number to review")
    parser.add_argument(
        "--fail-on-warning",
        action="store_true",
        help="Exit with code 1 if any checker returns a warning",
    )
    args = parser.parse_args()

    # Detect PR number
    pr_number = args.pr
    if pr_number is None:
        pr_number = gh_client.detect_open_pr()
    if pr_number is None:
        print("Error: No open PR found. Use --pr to specify a PR number.")
        sys.exit(1)

    # Fetch PR data
    pr_info = gh_client.get_pr_info(pr_number)
    changed_files = pr_info["changed_files"]
    diff = gh_client.get_pr_diff(pr_number)

    # Print header
    print(f"\n🔍 Reviewing PR #{pr_info['number']}: {pr_info['title']}\n")

    # Run checkers in parallel
    results = {}
    with concurrent.futures.ThreadPoolExecutor() as executor:
        futures = {
            executor.submit(run_checker, name, checker, pr_info, changed_files, diff): name
            for name, checker in CHECKERS.items()
        }
        for future in concurrent.futures.as_completed(futures):
            name, result = future.result()
            results[name] = result

            # Print terminal line
            terminal_line = result_formatter.format_terminal_line(
                name, result["status"], result["summary"]
            )
            print(terminal_line)

            # Post GitHub comment
            comment_body = result_formatter.format_github_comment(
                name, result["status"], result["summary"], result.get("details", [])
            )
            try:
                gh_client.post_pr_comment(pr_number, comment_body)
            except RuntimeError as e:
                print(f"  ⚠️  Could not post comment: {e}", file=sys.stderr)

    # Track overall status
    has_failure = any(r["status"] == "fail" for r in results.values())
    has_warning = any(r["status"] == "warning" for r in results.values())

    # Print final summary table
    print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print("PR Review Summary")
    for name in CHECKERS:
        if name in results:
            status = results[name]["status"]
            icon = result_formatter.STATUS_ICONS.get(status, "❓")
            print(f"  [{name}] {icon} {status}")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print("Note: 3 Claude sub-agents (test, architecture, complexity) are running via the skill")

    # Exit code
    if has_failure:
        sys.exit(1)
    if args.fail_on_warning and has_warning:
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
