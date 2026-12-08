[CmdletBinding()]
param(
    [string]$Target = (Join-Path $HOME ".gemini\config"),
    [switch]$WithHooks,
    [switch]$Force
)

$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$PluginDir = Join-Path $Target "plugins\antigravity-setup"
$SkillsDst = Join-Path $PluginDir "skills"
$Timestamp = Get-Date -Format "yyyyMMdd-HHmmss"

Write-Host "Installing antigravity-setup into: $Target"

# 1. Install native plugin bundle (plugin.json + skills/antigravity-setup + skills/graphify)
New-Item -ItemType Directory -Force -Path $SkillsDst | Out-Null
Copy-Item -Path (Join-Path $ScriptDir "plugin.json") -Destination (Join-Path $PluginDir "plugin.json") -Force

foreach ($SkillName in @("antigravity-setup", "graphify")) {
    $DestSkill = Join-Path $SkillsDst $SkillName
    if (Test-Path $DestSkill) {
        Remove-Item -Path $DestSkill -Recurse -Force
    }
    Copy-Item -Path (Join-Path $ScriptDir "skills\$SkillName") -Destination $DestSkill -Recurse -Force
}
Write-Host "  [ok] Installed plugin -> $PluginDir"

# 2. Install ~300-token global GEMINI.md auto-router
$GeminiDst = Join-Path $Target "GEMINI.md"
if ((Test-Path $GeminiDst) -and (-not $Force)) {
    Write-Host "  [skip] $GeminiDst already exists (re-run with -Force to back up and replace, or merge from global-config\GEMINI.md)"
} else {
    if (Test-Path $GeminiDst) {
        $Backup = "$GeminiDst.bak.$Timestamp"
        Copy-Item -Path $GeminiDst -Destination $Backup -Force
        Write-Host "  [backup] Saved previous GEMINI.md -> $Backup"
    }
    Copy-Item -Path (Join-Path $ScriptDir "global-config\GEMINI.md") -Destination $GeminiDst -Force
    Write-Host "  [ok] Installed global auto-router -> $GeminiDst"
}

# 3. Optionally install starter protojson hooks globally
if ($WithHooks) {
    $HooksDst = Join-Path $Target "hooks.json"
    $ScriptsDst = Join-Path $Target "scripts"
    New-Item -ItemType Directory -Force -Path $ScriptsDst | Out-Null
    Copy-Item -Path (Join-Path $ScriptDir ".agents\scripts\*.py") -Destination $ScriptsDst -Force
    Write-Host "  [ok] Installed hook scripts -> $ScriptsDst"

    if ((Test-Path $HooksDst) -and (-not $Force)) {
        Write-Host "  [skip] $HooksDst already exists (re-run with -Force to back up and replace, or merge from .agents\hooks.json)"
    } else {
        if (Test-Path $HooksDst) {
            $HooksBackup = "$HooksDst.bak.$Timestamp"
            Copy-Item -Path $HooksDst -Destination $HooksBackup -Force
            Write-Host "  [backup] Saved previous hooks.json -> $HooksBackup"
        }

        # Detect working Python command on Windows so hooks run cleanly under cmd /c
        $PyCmd = "python3"
        if (-not (Get-Command python3 -ErrorAction SilentlyContinue)) {
            if (Get-Command python -ErrorAction SilentlyContinue) {
                $PyCmd = "python"
            } elseif (Get-Command py -ErrorAction SilentlyContinue) {
                $PyCmd = "py -3"
            }
        }

        $HooksRaw = Get-Content -Path (Join-Path $ScriptDir ".agents\hooks.json") -Raw -Encoding UTF8
        if ($PyCmd -ne "python3") {
            $HooksRaw = $HooksRaw -replace 'python3 \./scripts/', "$PyCmd ./scripts/"
            Write-Host "  [info] Adapted hook commands to use '$PyCmd'"
        }
        [System.IO.File]::WriteAllText($HooksDst, $HooksRaw, (New-Object System.Text.UTF8Encoding($false)))
        Write-Host "  [ok] Installed global hooks -> $HooksDst"
    }
} else {
    Write-Host "  [info] Starter hooks not installed globally (pass -WithHooks, or copy .agents\ into individual repos)."
}

Write-Host ""
Write-Host "Done! Next steps:"
Write-Host "  - In any repo, ask Antigravity: 'set up Antigravity for this project' (triggers antigravity-setup)"
Write-Host "  - On 50+ file repos, run 'graphify extract .' or ask to build a local AST graph"
Write-Host "  - Optional: validate plugin with 'agy plugin validate --strict `"$PluginDir`"'"
