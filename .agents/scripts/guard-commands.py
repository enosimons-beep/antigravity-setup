#!/usr/bin/env python3
"""Antigravity PreToolUse hook: force explicit user approval on high-impact shell commands."""

import json
import sys

RISKY_PATTERNS = (
    "prisma migrate deploy",
    "supabase db push",
    "terraform apply",
    "terraform destroy",
    "kubectl delete",
    "git push --force",
    "git push -f ",
    "rm -rf /",
)


def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        print(json.dumps({"decision": "allow"}))
        return

    args = (payload.get("toolCall") or {}).get("args") or {}
    cmd = args.get("CommandLine") or ""

    for token in RISKY_PATTERNS:
        if token in cmd:
            print(
                json.dumps(
                    {
                        "decision": "force_ask",
                        "reason": f"High-impact command matched '{token}' and requires explicit approval.",
                    }
                )
            )
            return

    print(json.dumps({"decision": "allow"}))


if __name__ == "__main__":
    main()
