# code-reviewer-agent

A `/review-pr` Claude Code skill that runs 8 parallel checks on an open Pull Request and posts individual GitHub PR comments with suggestions.

## How it works

```
/review-pr skill
    ├── [parallel] build_checker        — detects language, runs build
    ├── [parallel] lint_checker         — runs lint on changed files only
    ├── [parallel] commit_checker       — validates commit messages are in English
    ├── [parallel] github_flow_checker  — branch naming + PR description
    ├── [parallel] coverage_checker     — compares coverage vs base branch
    ├── [parallel] test_reviewer        — Claude agent: unit/integration/e2e coverage
    ├── [parallel] architecture_reviewer — Claude agent: pattern and layer consistency
    └── [parallel] complexity_reviewer  — Claude agent: complexity with simplification tips
```

Results are streamed to the terminal and posted as individual GitHub PR comments.

## Setup

```bash
./setup.sh
```

This configures git hooks and installs Python dependencies (`langdetect`).

**Requirements:** Python 3, [GitHub CLI (`gh`)](https://cli.github.com/) authenticated.

## Usage

### Manual

Run in Claude Code while on a feature branch with an open PR:

```
/review-pr
```

### Automatic (pre-push hook)

The pre-push hook runs the Python checks automatically when you push a branch that has an open PR:

```bash
git push  # triggers review if PR exists
```

Use `git push --no-verify` to skip.

## Project structure

```
skills/
└── review-pr.md              # Claude Code skill definition
scripts/
├── orchestrator.py           # Runs 5 Python checkers in parallel
├── checkers/
│   ├── build_checker.py
│   ├── lint_checker.py
│   ├── commit_checker.py
│   ├── github_flow_checker.py
│   └── coverage_checker.py
└── utils/
    ├── gh_client.py          # GitHub CLI wrapper
    ├── language_detector.py  # Auto-detects Python/Node.js/Go/Java/Rust
    └── result_formatter.py   # Terminal + GitHub comment formatting
.githooks/
├── pre-commit                # Blocks direct commits to master
└── pre-push                  # Triggers PR review on push
```

## Supported languages

Language is auto-detected from the repository root:

| Language | Build | Lint | Coverage |
|----------|-------|------|----------|
| Python | — | ruff / flake8 | pytest --cov |
| Node.js | npm run build | eslint | jest --coverage |
| Go | go build ./... | golangci-lint | go test -cover |
| Java | mvn compile | — | mvn test jacoco:report |
| Rust | cargo build | cargo clippy | — |
