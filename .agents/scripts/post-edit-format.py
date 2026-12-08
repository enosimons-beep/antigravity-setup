#!/usr/bin/env python3
"""Antigravity PostToolUse hook: auto-format edited files silently while keeping stdout clean."""

import json
import os
import shutil
import subprocess
import sys


def run_quiet(cmd: list[str], cwd: str) -> None:
    try:
        subprocess.run(
            cmd,
            cwd=cwd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
    except OSError:
        pass


def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        print("{}")
        return

    if not payload.get("error"):
        cwd = payload.get("cwd") or os.getcwd()
        target = ((payload.get("toolCall") or {}).get("args") or {}).get("TargetFile") or ""
        if target and os.path.isfile(target):
            if target.endswith((".ts", ".tsx", ".js", ".jsx", ".json", ".css", ".md")):
                if shutil.which("npx"):
                    run_quiet(["npx", "--no-install", "prettier", "--write", target], cwd)
            elif target.endswith(".py"):
                if shutil.which("ruff"):
                    run_quiet(["ruff", "format", target], cwd)
            elif target.endswith(".go"):
                if shutil.which("gofmt"):
                    run_quiet(["gofmt", "-w", target], cwd)
            elif target.endswith(".rs"):
                if shutil.which("rustfmt"):
                    run_quiet(["rustfmt", target], cwd)

    print("{}")


if __name__ == "__main__":
    main()
