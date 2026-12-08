#!/usr/bin/env python3
"""Antigravity SessionStart hook: <50ms workspace context & skill auto-router."""

import json
import os
import sys


def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        print("{}")
        return

    roots = payload.get("workspacePaths") or []
    root = roots[0] if roots else (payload.get("cwd") or os.getcwd())

    hints = []
    if os.path.isfile(os.path.join(root, "graphify-out", "graph.json")):
        hints.append(
            "graphify-out/graph.json detected: load `graphify` skill and use "
            "`def`/`callers`/`importers`/`outline`/`query --budget 1500` before multi-file greps."
        )
    if os.path.isfile(os.path.join(root, "CONTEXT.md")):
        hints.append(
            "CONTEXT.md detected: read CONTEXT.md for recent project decisions before planning non-trivial changes."
        )

    pkg_path = os.path.join(root, "package.json")
    if os.path.isfile(pkg_path):
        try:
            with open(pkg_path, encoding="utf-8") as f:
                pkg = f.read()
            if any(fw in pkg for fw in ('"react"', '"next"', '"vue"', '"svelte"', '"tailwindcss"')):
                hints.append(
                    "Frontend UI stack detected: load `impeccable` before UI/styling edits "
                    "(and `product-cro` for auth/onboarding/paywall flows)."
                )
        except OSError:
            pass

    if hints:
        print(
            json.dumps(
                {
                    "injectSteps": [
                        {
                            "systemMessage": {
                                "systemMessage": "[Workspace Auto-Router] " + " | ".join(hints)
                            }
                        }
                    ]
                }
            )
        )
    else:
        print("{}")


if __name__ == "__main__":
    main()
