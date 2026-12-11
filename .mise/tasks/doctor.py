#!/usr/bin/env python
#MISE description="Check that the development environment is ready"
"""Report each development environment check; extend with project-specific checks."""

import os
from pathlib import Path
import re
import shutil
import sys
import tomllib
from typing import Callable, Optional

# Executables required by mise tasks. gh is needed only by release.
REQUIRED_TOOLS = ["git", "go", "golangci-lint", "deadcode", "gotestsum", "go-arch-lint", "gh"]


def project_root() -> Path:
    """Resolve the target project root from MISE_PROJECT_ROOT or cwd."""
    env_root = os.environ.get("MISE_PROJECT_ROOT", "").strip()
    return Path(env_root) if env_root else Path.cwd()


def missing_tools(tools: list[str], which: Callable[[str], Optional[str]] = shutil.which) -> list[str]:
    """Return tools that are not found on PATH."""
    return [tool for tool in tools if not which(tool)]


def go_version_problem(root: Path) -> Optional[str]:
    """Compare the go.mod language version with the mise Go toolchain version.

    The versions are aligned when they share major.minor; go.mod may name an
    older patch release than the installed toolchain.
    """
    match = re.search(r"^go\s+(\S+)\s*$", (root / "go.mod").read_text(encoding="utf-8"), re.MULTILINE)
    if not match:
        return "go.mod has no go directive"
    with (root / ".mise" / "config.toml").open("rb") as config:
        mise_version = tomllib.load(config).get("tools", {}).get("go")
    if not mise_version:
        return ".mise/config.toml has no go tool version"
    go_mod_version = match.group(1)
    if go_mod_version.split(".")[:2] != str(mise_version).split(".")[:2]:
        return f"go.mod declares go {go_mod_version}, mise installs go {mise_version}"
    return None


def non_executable_tasks(directory: Path) -> list[Path]:
    """Return Python task scripts that mise cannot discover on Linux and macOS."""
    return sorted(path for path in directory.glob("*.py") if not os.access(path, os.X_OK))


def diagnose(root: Path, which: Callable[[str], Optional[str]] = shutil.which) -> int:
    """Print one ok or FAIL line per check with its problems; return 1 on any failure."""
    version_problem = go_version_problem(root)
    checks = [
        (
            f"tools on PATH ({', '.join(REQUIRED_TOOLS)})",
            [f"missing {tool}; run 'mise install'" for tool in missing_tools(REQUIRED_TOOLS, which)],
        ),
        ("Go version in go.mod matches mise (major.minor)", [version_problem] if version_problem else []),
    ]
    if sys.platform != "win32":
        checks.append((
            "task scripts in .mise/tasks are executable",
            [
                f"{path.relative_to(root).as_posix()}; "
                f"run 'git add --chmod=+x -- {path.relative_to(root).as_posix()}'"
                for path in non_executable_tasks(root / ".mise" / "tasks")
            ],
        ))
    failed = False
    for name, problems in checks:
        print(f"doctor: {'FAIL' if problems else 'ok'}: {name}")
        for problem in problems:
            print(f"  {problem}")
        failed = failed or bool(problems)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(diagnose(project_root()))
