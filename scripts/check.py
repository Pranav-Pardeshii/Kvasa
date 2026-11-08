#!/usr/bin/env python3
"""Cross-platform check script replacing Makefile.

Runs backend and frontend quality checks in order, stopping at the first failure.
Only uses the Python standard library.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path


def resolve_executable(name: str) -> str:
    path = shutil.which(name)
    if not path:
        sys.stderr.write(f"Error: executable '{name}' not found on PATH.\n")
        sys.exit(1)
    return path


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    backend_dir = repo_root / "backend"
    frontend_dir = repo_root / "frontend"

    uv_bin = resolve_executable("uv")
    pnpm_bin = resolve_executable("pnpm")

    steps: list[tuple[str, Path, list[str]]] = [
        (
            "backend pytest",
            backend_dir,
            [uv_bin, "run", "--locked", "pytest", "--cov=app", "--cov-report=term-missing"],
        ),
        (
            "backend ruff check",
            backend_dir,
            [uv_bin, "run", "--locked", "ruff", "check", "."],
        ),
        (
            "backend ruff format",
            backend_dir,
            [uv_bin, "run", "--locked", "ruff", "format", "--check", "."],
        ),
        (
            "backend pyright",
            backend_dir,
            [uv_bin, "run", "--locked", "pyright"],
        ),
        (
            "frontend typecheck",
            frontend_dir,
            [pnpm_bin, "typecheck"],
        ),
        (
            "frontend format",
            frontend_dir,
            [pnpm_bin, "format:check"],
        ),
        (
            "frontend tests",
            frontend_dir,
            [pnpm_bin, "test:run"],
        ),
        (
            "frontend build",
            frontend_dir,
            [pnpm_bin, "build"],
        ),
    ]

    results: list[tuple[str, str]] = []
    pytest_skipped_count = 0

    for name, cwd, cmd in steps:
        sys.stdout.write(f"\n--- Running: {name} (cwd: {cwd.name}) ---\n")
        sys.stdout.flush()

        process = subprocess.Popen(
            cmd,
            cwd=str(cwd),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
        )

        output_lines: list[str] = []
        if process.stdout:
            for line in process.stdout:
                sys.stdout.write(line)
                sys.stdout.flush()
                output_lines.append(line)

        returncode = process.wait()
        full_output = "".join(output_lines)

        if name == "backend pytest":
            # Extract skipped count e.g. "20 passed, 6 skipped"
            match = re.search(r"(\d+)\s+skipped", full_output)
            if match:
                pytest_skipped_count = int(match.group(1))

        if returncode != 0:
            results.append((name, "FAIL"))
            print_summary(results, pytest_skipped_count)
            sys.exit(returncode)

        results.append((name, "PASS"))

    print_summary(results, pytest_skipped_count)

    if os.environ.get("CI"):
        if pytest_skipped_count > 0:
            sys.stderr.write(
                f"\nError: CI environment variable is set and {pytest_skipped_count} test(s) were skipped.\n"
            )
            sys.exit(1)

    sys.exit(0)


def print_summary(results: list[tuple[str, str]], skipped_count: int) -> None:
    sys.stdout.write("\n================ Check Summary ================\n")
    sys.stdout.write(f"{'Step':<25} | {'Status'}\n")
    sys.stdout.write(f"{'-' * 25}-|-{'-' * 10}\n")
    for step, status in results:
        sys.stdout.write(f"{step:<25} | {status}\n")
    sys.stdout.write(f"{'-' * 25}-|-{'-' * 10}\n")
    sys.stdout.write(f"Pytest skipped tests: {skipped_count}\n")
    sys.stdout.write("===============================================\n")
    sys.stdout.flush()


if __name__ == "__main__":
    main()

