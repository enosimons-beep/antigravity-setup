#!/usr/bin/env python3
"""Antigravity Stop hook: run a fast typecheck on dirty repos with loop protection."""

import json
import os
import shutil
import subprocess
import sys


def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        print("{}")
        return

    # Only verify normal turn completions, and never loop when already continuing from a Stop hook.
    if payload.get("terminationReason") != "NO_TOOL_CALL" or payload.get("continuationActive"):
        print("{}")
        return

    cwd = payload.get("cwd") or os.getcwd()
    try:
        diff = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=cwd,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        print("{}")
        return

    if not diff.stdout.strip():
        print("{}")
        return

    # Customize this check for your project's fast verification command.
    cmd = None
    if os.path.isfile(os.path.join(cwd, "tsconfig.json")) and shutil.which("npx"):
        cmd = ["npx", "--no-install", "tsc", "--noEmit"]
    elif os.path.isfile(os.path.join(cwd, "pyproject.toml")) and shutil.which("ruff"):
        cmd = ["ruff", "check", "."]

    if not cmd:
        print("{}")
        return

    try:
        chk = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=False)
    except OSError:
        print("{}")
        return

    if chk.returncode != 0:
        snippet = (chk.stdout + "\n" + chk.stderr).strip()[:800]
        print(
            json.dumps(
                {
                    "decision": "continue",
                    "reason": f"Verification failed (`{' '.join(cmd)}`). Please fix before finishing:\n{snippet}",
                }
            )
        )
    else:
        print("{}")


if __name__ == "__main__":
    main()
