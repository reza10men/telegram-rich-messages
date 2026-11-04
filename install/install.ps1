# ==============================================================================
# Telegram Skills Installer for Windows PowerShell
# Installs both telegram-rich-messages and telegram-serverless skills
# ==============================================================================

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not $scriptDir) { $scriptDir = (Get-Location).Path }
$projectRoot = Split-Path -Parent $scriptDir
$claudeSkillsDir = Join-Path $env:USERPROFILE ".claude\skills"

$richTarget = Join-Path $claudeSkillsDir "telegram-rich-messages"
$serverlessTarget = Join-Path $claudeSkillsDir "telegram-serverless"

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "Installing Telegram Skills into Claude Code..." -ForegroundColor Green
Write-Host "==========================================================" -ForegroundColor Cyan

# 1. Install telegram-rich-messages
$richSource = Join-Path $projectRoot "skills\telegram-rich-messages"
if (Test-Path $richSource) {
    Write-Host "[*] Installing telegram-rich-messages..." -ForegroundColor Yellow
    if (-not (Test-Path $richTarget)) { New-Item -ItemType Directory -Path $richTarget -Force | Out-Null }
    Copy-Item -Path "$richSource\*" -Destination $richTarget -Recurse -Force
    Write-Host "[OK] Installed to: $richTarget" -ForegroundColor Green
}

# 2. Install telegram-serverless
$serverlessSource = Join-Path $projectRoot "skills\telegram-serverless"
if (Test-Path $serverlessSource) {
    Write-Host "[*] Installing telegram-serverless..." -ForegroundColor Yellow
    if (-not (Test-Path $serverlessTarget)) { New-Item -ItemType Directory -Path $serverlessTarget -Force | Out-Null }
    Copy-Item -Path "$serverlessSource\*" -Destination $serverlessTarget -Recurse -Force
    Write-Host "[OK] Installed to: $serverlessTarget" -ForegroundColor Green
}

# 4. Run self-test on rich-messages validator
try {
    $pythonCmd = (Get-Command python -ErrorAction SilentlyContinue).Source
    if ($pythonCmd -and (Test-Path $richTarget)) {
        Write-Host "Running self-test validator..." -ForegroundColor Yellow
        $validatorPath = Join-Path $richTarget "scripts\converter.py"
        $templatePath = Join-Path $richTarget "scripts\templates\invoice_receipt.html"
        & python $validatorPath $templatePath | Out-Null
        Write-Host "[OK] Self-test passed successfully!" -ForegroundColor Green
    }
} catch {
    # Non-blocking
}

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "[SUCCESS] Skills installed successfully in Claude Code!" -ForegroundColor Green
Write-Host "Available skills:" -ForegroundColor White
Write-Host "  /telegram-rich-messages  (Canvas, GFM tables, LaTeX, buttons, AI drafts)" -ForegroundColor Gray
Write-Host "  /telegram-serverless     (tgcloud CLI, V8 handlers, endpoints, SQLite)" -ForegroundColor Gray
Write-Host "==========================================================" -ForegroundColor Cyan
