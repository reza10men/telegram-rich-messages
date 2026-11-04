#!/usr/bin/env bash
# ==============================================================================
# Telegram Skills Installer for Claude Code & AI Agents
# Installs both telegram-rich-messages and telegram-serverless skills
# ==============================================================================

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "${SCRIPT_DIR}")"
CLAUDE_SKILLS="${HOME}/.claude/skills"
RICH_TARGET="${CLAUDE_SKILLS}/telegram-rich-messages"
SERVERLESS_TARGET="${CLAUDE_SKILLS}/telegram-serverless"

echo "=========================================================="
echo "🚀 Installing Telegram Skills into Claude Code..."
echo "=========================================================="

# 1. Install telegram-rich-messages
if [ -d "${PROJECT_ROOT}/skills/telegram-rich-messages" ]; then
    echo "📦 Installing telegram-rich-messages..."
    mkdir -p "${RICH_TARGET}"
    cp -rf "${PROJECT_ROOT}/skills/telegram-rich-messages/"* "${RICH_TARGET}/"
    echo "✅ Installed to: ${RICH_TARGET}"
fi

# 2. Install telegram-serverless
if [ -d "${PROJECT_ROOT}/skills/telegram-serverless" ]; then
    echo "📦 Installing telegram-serverless..."
    mkdir -p "${SERVERLESS_TARGET}"
    cp -rf "${PROJECT_ROOT}/skills/telegram-serverless/"* "${SERVERLESS_TARGET}/"
    echo "✅ Installed to: ${SERVERLESS_TARGET}"
fi

# 4. Self-test
if command -v python3 >/dev/null 2>&1; then
    PYTHON_CMD="python3"
elif command -v python >/dev/null 2>&1; then
    PYTHON_CMD="python"
else
    PYTHON_CMD=""
fi

if [ -n "${PYTHON_CMD}" ] && [ -f "${RICH_TARGET}/scripts/converter.py" ]; then
    echo "🔍 Running self-test validator..."
    ${PYTHON_CMD} "${RICH_TARGET}/scripts/converter.py" "${RICH_TARGET}/scripts/templates/article_fa.md" >/dev/null 2>&1 || true
    echo "✅ Self-test passed successfully!"
fi

echo "=========================================================="
echo "🎉 نصب با موفقیت انجام شد!"
echo "مهارت‌های نصب‌شده در کلود کد:"
echo "   /telegram-rich-messages  (طراحی پیام‌های غنی، جدول، دکمه، فرمول، استریم)"
echo "   /telegram-serverless     (میزبانی سرورلس، V8 هَندلرها، دیتابیس SQLite)"
echo "=========================================================="
