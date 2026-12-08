#!/usr/bin/env python3
"""Antigravity PreToolUse hook: block direct edits to .env, secret files, and lockfiles."""

import json
import os
import sys

LOCKFILES = {
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "bun.lock",
    "bun.lockb",
    "Cargo.lock",
    "poetry.lock",
    "Pipfile.lock",
    "uv.lock",
}

SECRET_FILES = {
    "credentials.json",
    "secrets.yaml",
    "secrets.yml",
    "secrets.json",
}

ALLOWED_ENV_TEMPLATES = {
    ".env.example",
    ".env.sample",
    ".env.template",
}


def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        print(json.dumps({"decision": "allow"}))
        return

    args = (payload.get("toolCall") or {}).get("args") or {}
    target = args.get("TargetFile") or ""
    base = os.path.basename(target)

    if (base.startswith(".env") and base not in ALLOWED_ENV_TEMPLATES) or base in SECRET_FILES:
        print(
            json.dumps(
                {
                    "decision": "deny",
                    "reason": f"Direct edits to secret/env file '{base}' are blocked by hooks.json.",
                }
            )
        )
    elif base in LOCKFILES:
        print(
            json.dumps(
                {
                    "decision": "deny",
                    "reason": (
                        f"Direct edits to lockfile '{base}' are blocked; "
                        "update dependencies via the package manager instead."
                    ),
                }
            )
        )
    else:
        print(json.dumps({"decision": "allow"}))


if __name__ == "__main__":
    main()
