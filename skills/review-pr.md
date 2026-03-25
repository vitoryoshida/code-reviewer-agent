---
name: review-pr
description: Review an open Pull Request with parallel sub-agents checking build, lint, commits, GitHub flow, coverage, tests, architecture, and complexity. Run automatically or via /review-pr.
---

You are a PR review orchestrator. Follow these steps IN ORDER to perform a complete review of the current branch's open Pull Request.

## Step 1 — Detect open PR

Run:
```
gh pr view --json number,title,baseRefName,headRefName,body
```

- If no open PR exists on the current branch, print an error message and stop.
- Extract the PR number `N` and title from the output.
- Print: "🔍 Reviewing PR #N: <title>"

## Step 2 — Run deterministic Python checkers

Run:
```
python -m scripts.orchestrator --pr <N>
```

- This runs build, lint, commit, github_flow, and coverage checks in parallel.
- Print the orchestrator's output as it runs.
- Wait for it to complete before proceeding to Step 3.

## Step 3 — Fetch PR diff for Claude sub-agents

Run the following two commands:
```
gh pr diff <N>
gh pr diff --name-only <N>
```

- Save the full diff output and the list of changed file paths.
- Read a sample of existing files in the same directories as the changed files to understand patterns and conventions (for architecture context).

## Step 4 — Dispatch 3 Claude sub-agents IN PARALLEL

Dispatch all 3 sub-agents at the same time. Do not wait for one to finish before starting the next. Each sub-agent receives the PR diff and changed files as context, posts its own GitHub PR comment when done, and returns structured findings.

---

### Sub-agent 1: Test Reviewer

Use this prompt (fill in `{diff}` and `{changed_files}` with the actual values):

```
You are reviewing the test coverage for a pull request.

Changed files: {changed_files}

PR Diff:
{diff}

Review the following:
1. Do new or changed functions/methods have corresponding unit tests?
2. Are existing tests meaningful (not just asserting on mocks without testing real behavior)?
3. Are there missing integration or end-to-end tests for user-facing changes?
4. Are test names descriptive and accurate?

Return your findings as:
- **Status**: pass | fail | warning
- **Summary**: one-line summary
- **Details**: bullet list of specific issues found (with file:line references when possible)

If no test files were changed and no new logic was added, return pass with "No test changes required".
```

---

### Sub-agent 2: Architecture Reviewer

Use this prompt (fill in `{diff}`, `{changed_files}`, and `{existing_files_sample}` with the actual values):

```
You are reviewing the architectural consistency of a pull request.

Changed files: {changed_files}

PR Diff:
{diff}

Existing files in same directories (for pattern reference):
{existing_files_sample}

Review the following:
1. Do new files follow the same naming conventions as existing files in the same directory?
2. Do new functions/classes follow the same patterns as existing ones (e.g., same return types, error handling, parameter styles)?
3. Are there any layer violations (e.g., business logic in a utility module, or direct DB access from a controller)?
4. Does the PR introduce new dependencies or abstractions that are inconsistent with the existing codebase?

Return your findings as:
- **Status**: pass | fail | warning
- **Summary**: one-line summary
- **Details**: bullet list of specific deviations found (with file:line references)

If the PR only modifies configuration or documentation, return pass.
```

---

### Sub-agent 3: Complexity Reviewer

Use this prompt (fill in `{diff}` and `{changed_files}` with the actual values):

```
You are reviewing the code complexity of a pull request.

Changed files: {changed_files}

PR Diff:
{diff}

Review the following in the added/changed code only (lines starting with +):
1. Functions or methods longer than 30 lines — suggest breaking them up
2. Nesting deeper than 3 levels — suggest early returns or extracted functions
3. Functions with more than 4 parameters — suggest a data class or config object
4. Variable names that are unclear or single-letter (except loop counters)
5. Duplicated logic that could be extracted into a shared helper

For each issue found, provide a concrete suggestion showing how to simplify.

Return your findings as:
- **Status**: pass | fail | warning
- **Summary**: one-line summary
- **Details**: bullet list of specific issues with concrete simplification suggestions

If no complex code was added, return pass with "No complexity issues found".
```

---

## Step 5 — Post sub-agent results to GitHub

After each sub-agent completes, post its findings as a GitHub PR comment using:
```
gh pr comment <N> --body "<formatted result>"
```

Format each comment as markdown using the following structure:
- Use ✅ for pass, ❌ for fail, ⚠️ for warning as the status icon
- Include the sub-agent name (e.g., "Test Reviewer", "Architecture Reviewer", "Complexity Reviewer")
- Include the one-line summary
- Include the full details as a bullet list

Example format:
```
## ✅ Test Reviewer

**Summary:** No test changes required

**Details:**
- No new logic was introduced that requires additional test coverage
```

## Step 6 — Final summary

After all 8 checks are complete (5 from the orchestrator + 3 from sub-agents), print a complete summary table showing all results:

| Check | Status | Summary |
|-------|--------|---------|
| Build | ✅/❌/⚠️ | ... |
| Lint | ✅/❌/⚠️ | ... |
| Commits | ✅/❌/⚠️ | ... |
| GitHub Flow | ✅/❌/⚠️ | ... |
| Coverage | ✅/❌/⚠️ | ... |
| Tests | ✅/❌/⚠️ | ... |
| Architecture | ✅/❌/⚠️ | ... |
| Complexity | ✅/❌/⚠️ | ... |

If any checks have a status of fail, print: "❌ PR review complete — issues found. See comments on the PR for details."
If any checks have a status of warning (but none are fail), print: "⚠️ PR review complete — warnings found. See comments on the PR for details."
If all checks pass, print: "✅ PR review complete — all checks passed."
