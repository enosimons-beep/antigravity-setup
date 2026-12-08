#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGET_DIR="${HOME}/.gemini/config"
FORCE=0
WITH_HOOKS=0

usage() {
  cat <<'EOF'
Usage: ./install.sh [options]

Installs the antigravity-setup plugin (antigravity-setup + graphify skills),
the ~300-token global GEMINI.md auto-router, and optionally starter protojson
hooks into ~/.gemini/config/.

Options:
  --target <dir>   Target Antigravity config directory (default: ~/.gemini/config)
  --with-hooks     Also install starter hooks.json and scripts/ into target dir
  --force          Overwrite existing GEMINI.md / hooks.json (backs up originals)
  -h, --help       Show this help message
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target)
      [[ $# -ge 2 ]] || { echo "Error: --target requires a directory argument" >&2; exit 1; }
      TARGET_DIR="$2"
      shift 2
      ;;
    --with-hooks)
      WITH_HOOKS=1
      shift
      ;;
    --force)
      FORCE=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Error: Unknown option '$1'" >&2
      usage >&2
      exit 1
      ;;
  esac
done

PLUGIN_DIR="${TARGET_DIR}/plugins/antigravity-setup"
TIMESTAMP="$(date +%Y%m%d-%H%M%S)"

echo "Installing antigravity-setup into: ${TARGET_DIR}"

# 1. Install native plugin bundle (plugin.json + skills/antigravity-setup + skills/graphify)
mkdir -p "${PLUGIN_DIR}/skills"
cp "${SCRIPT_DIR}/plugin.json" "${PLUGIN_DIR}/plugin.json"
rm -rf "${PLUGIN_DIR}/skills/antigravity-setup" "${PLUGIN_DIR}/skills/graphify"
cp -R "${SCRIPT_DIR}/skills/antigravity-setup" "${PLUGIN_DIR}/skills/antigravity-setup"
cp -R "${SCRIPT_DIR}/skills/graphify" "${PLUGIN_DIR}/skills/graphify"
echo "  [ok] Installed plugin -> ${PLUGIN_DIR}"

# 2. Install ~300-token global GEMINI.md auto-router
GEMINI_DST="${TARGET_DIR}/GEMINI.md"
if [[ -f "${GEMINI_DST}" && "${FORCE}" -eq 0 ]]; then
  echo "  [skip] ${GEMINI_DST} already exists (re-run with --force to back up and replace, or merge from global-config/GEMINI.md)"
else
  if [[ -f "${GEMINI_DST}" ]]; then
    cp "${GEMINI_DST}" "${GEMINI_DST}.bak.${TIMESTAMP}"
    echo "  [backup] Saved previous GEMINI.md -> ${GEMINI_DST}.bak.${TIMESTAMP}"
  fi
  cp "${SCRIPT_DIR}/global-config/GEMINI.md" "${GEMINI_DST}"
  echo "  [ok] Installed global auto-router -> ${GEMINI_DST}"
fi

# 3. Install telemetry & 3-day skill janitor scripts (always available as CLI tools)
SCRIPTS_DST="${TARGET_DIR}/scripts"
mkdir -p "${SCRIPTS_DST}"
cp "${SCRIPT_DIR}/.agents/scripts/token-monitor.py" "${SCRIPT_DIR}/.agents/scripts/skill-janitor.py" "${SCRIPTS_DST}/"
chmod +x "${SCRIPTS_DST}/token-monitor.py" "${SCRIPTS_DST}/skill-janitor.py"
echo "  [ok] Installed token monitor & 3-day skill janitor -> ${SCRIPTS_DST}"

# 4. Optionally install starter protojson hooks globally
if [[ "${WITH_HOOKS}" -eq 1 ]]; then
  HOOKS_DST="${TARGET_DIR}/hooks.json"
  cp "${SCRIPT_DIR}/.agents/scripts/"*.py "${SCRIPTS_DST}/"
  chmod +x "${SCRIPTS_DST}/"*.py
  echo "  [ok] Installed all hook scripts -> ${SCRIPTS_DST}"

  if [[ -f "${HOOKS_DST}" && "${FORCE}" -eq 0 ]]; then
    echo "  [skip] ${HOOKS_DST} already exists (re-run with --force to back up and replace, or merge from .agents/hooks.json)"
  else
    if [[ -f "${HOOKS_DST}" ]]; then
      cp "${HOOKS_DST}" "${HOOKS_DST}.bak.${TIMESTAMP}"
      echo "  [backup] Saved previous hooks.json -> ${HOOKS_DST}.bak.${TIMESTAMP}"
    fi
    cp "${SCRIPT_DIR}/.agents/hooks.json" "${HOOKS_DST}"
    echo "  [ok] Installed global hooks -> ${HOOKS_DST}"
  fi
else
  echo "  [info] Starter hooks not installed globally (pass --with-hooks to enable auto-monitoring & 3-day skill auto-sleep, or copy .agents/ into individual repos)."
fi

echo ""
echo "Done! Next steps:"
echo "  - In any repo, ask Antigravity: 'set up Antigravity for this project' (triggers antigravity-setup)"
echo "  - View token usage & before/after reduction: python3 \"${SCRIPTS_DST}/token-monitor.py\" --report"
echo "  - Inspect/sleep skills unused >=3 days:      python3 \"${SCRIPTS_DST}/skill-janitor.py\" --status"
echo "  - Optional: validate plugin with 'agy plugin validate --strict \"${PLUGIN_DIR}\"'"
