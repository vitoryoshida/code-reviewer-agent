"""Language detection utility for determining project type and tooling commands."""

import json
import os
import shutil


def detect_project_language(repo_root: str) -> dict:
    """Inspect repo_root for indicator files and return a dict with language metadata.

    Returns:
        {
            "primary": str,           # "python" | "nodejs" | "go" | "java" | "rust" | "unknown"
            "build_cmd": str | None,  # build command or None
            "lint_tool": str | None,  # lint tool name or None
            "test_cmd": str | None,   # test command or None
            "coverage_cmd": str | None  # command that runs tests with coverage output
        }

    Detection rules (first match wins):
    - pyproject.toml or setup.py or setup.cfg → python
    - package.json → nodejs
    - go.mod → go
    - pom.xml → java
    - Cargo.toml → rust
    - fallback → unknown
    """

    def exists(*paths: str) -> bool:
        return any(os.path.exists(os.path.join(repo_root, p)) for p in paths)

    # --- Python ---
    if exists("pyproject.toml", "setup.py", "setup.cfg"):
        if shutil.which("ruff"):
            lint_tool = "ruff"
        elif shutil.which("flake8"):
            lint_tool = "flake8"
        else:
            lint_tool = None
        return {
            "primary": "python",
            "build_cmd": None,
            "lint_tool": lint_tool,
            "test_cmd": "pytest",
            "coverage_cmd": "pytest --cov --cov-report=term-missing",
        }

    # --- Node.js ---
    if exists("package.json"):
        build_cmd = None
        package_json_path = os.path.join(repo_root, "package.json")
        try:
            with open(package_json_path, "r", encoding="utf-8") as f:
                pkg = json.load(f)
            if "build" in pkg.get("scripts", {}):
                build_cmd = "npm run build"
        except (OSError, json.JSONDecodeError):
            pass

        lint_tool = None
        eslint_patterns = [
            ".eslintrc",
            ".eslintrc.js",
            ".eslintrc.cjs",
            ".eslintrc.yaml",
            ".eslintrc.yml",
            ".eslintrc.json",
            "eslint.config.js",
            "eslint.config.mjs",
        ]
        if exists(*eslint_patterns):
            lint_tool = "eslint"

        return {
            "primary": "nodejs",
            "build_cmd": build_cmd,
            "lint_tool": lint_tool,
            "test_cmd": "npm test",
            "coverage_cmd": "npm test -- --coverage",
        }

    # --- Go ---
    if exists("go.mod"):
        lint_tool = "golangci-lint" if shutil.which("golangci-lint") else None
        return {
            "primary": "go",
            "build_cmd": "go build ./...",
            "lint_tool": lint_tool,
            "test_cmd": "go test ./...",
            "coverage_cmd": "go test -coverprofile=coverage.out ./... && go tool cover -func=coverage.out",
        }

    # --- Java ---
    if exists("pom.xml"):
        return {
            "primary": "java",
            "build_cmd": "mvn compile",
            "lint_tool": None,
            "test_cmd": "mvn test",
            "coverage_cmd": "mvn test jacoco:report",
        }

    # --- Rust ---
    if exists("Cargo.toml"):
        return {
            "primary": "rust",
            "build_cmd": "cargo build",
            "lint_tool": "cargo clippy",
            "test_cmd": "cargo test",
            "coverage_cmd": None,
        }

    # --- Fallback ---
    return {
        "primary": "unknown",
        "build_cmd": None,
        "lint_tool": None,
        "test_cmd": None,
        "coverage_cmd": None,
    }
