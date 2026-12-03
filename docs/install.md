---
name: telegram-skills-bot-install
description: Install and configure telegram-skills-bot skill into Claude Code, Hermes, Cursor, Codex, and other AI agent environments.
---

# Installation & Setup: Telegram Skills Bot

This guide explains how to install, register, and configure the `telegram-skills-bot` skill across AI agent environments including **Claude Code**, **Cursor**, **Codex**, and **Hermes Agent**.

---

## 1. Global Installation in Claude Code (Recommended)

Claude Code automatically discovers skills located in `~/.claude/skills/` across all projects and sessions.

### Automated 1-Click Installation:

- **Windows:**  
  Double-click `install.bat` (or run `.\install.ps1` in PowerShell).

- **Linux / macOS / Git Bash:**  
  ```bash
  bash install/install.sh
  ```

This automatically installs both specialized skills:
1. `telegram-skills-bot`: Telegram bot skills — Rich Messages canvas UI, tables, LaTeX, buttons, AI drafts, and API publishers.
2. `telegram-serverless`: tgcloud CLI, V8 handlers, endpoints, SQLite database.

### Manual Installation:

Copy each skill directory into your user-level skills folder:

```bash
# Linux / macOS:
mkdir -p ~/.claude/skills
cp -r skills/telegram-skills-bot ~/.claude/skills/
cp -r skills/telegram-serverless ~/.claude/skills/

# Windows (PowerShell):
Copy-Item -Recurse -Force skills\telegram-skills-bot "$HOME\.claude\skills\"
Copy-Item -Recurse -Force skills\telegram-serverless "$HOME\.claude\skills\"
```

---

## 2. Project-Level Installation in Claude Code

To scope this skill specifically to a single repository or project, run the following from inside `skills/telegram-skills-bot/`:

```bash
mkdir -p .claude/skills/telegram-skills-bot
cp -r SKILL.md scripts references .claude/skills/telegram-skills-bot/
```

---

## 3. Cursor & Windsurf Integration

Copy the instructions from `SKILL.md` into your project rules:
- **Cursor:** `.cursor/rules/telegram-skills-bot.mdc`
- **Windsurf:** `.windsurfrules`

This ensures the coding assistant respects Telegram Rich Messages limits, tag legality, table bounds, and formatting rules.

---

## 4. OpenClaw Agent Installation

To install this skill in OpenClaw environments:

```bash
# Using openclaw CLI registry:
openclaw skill install telegram-skills-bot

# Or manually into your OpenClaw workspace:
mkdir -p ~/.openclaw/workspace/skills/telegram-skills-bot
cp -r SKILL.md scripts references ~/.openclaw/workspace/skills/telegram-skills-bot/
```

Ensure `channels.telegram.capabilities.inlineButtons` is configured in your `openclaw.json`:
```json
{
  "channels": {
    "telegram": {
      "capabilities": {
        "inlineButtons": "all"
      }
    }
  }
}
```

---

## 5. Bot API Credentials Setup (Optional for Publishing)

To enable direct publishing from the command line or within scripts via `scripts/publish.py`, run the following from inside `skills/telegram-skills-bot/`:

```bash
cp .env.example .env
```

Set your credentials:
```bash
TELEGRAM_BOT_TOKEN=your_bot_token_here
TELEGRAM_CHAT_ID="@your_channel_or_chat_id"
```

---

## 6. Telegram Serverless Deployment (Optional)

To run the bot backend on Telegram's infrastructure rather than a VPS, you need the `tgcloud` CLI instead of `publish.py`. Prerequisites: **Node.js 18+**, and **Serverless enabled in @BotFather** (bot → Serverless → on), which unlocks the CLI access token.

```bash
# Scaffold a project (installs the CLI locally into it)
npm create @tgcloud/bot my-bot
cd my-bot

# Link the project to your bot — CLI access token, NOT the bot API token
npx tgcloud login

# Drop in the Rich Message helpers (encodes SKILL.md §2 rules as runtime assertions)
# Run from inside the scaffolded project, with this repo as its parent folder:
cp ../skills/telegram-serverless/templates/serverless_rich_lib.js tgcloud/lib/rich.js

# Test locally without deploying, then deploy
npx tgcloud run handlers/message '{ chat: { id: 1 }, text: "hi" }'
npx tgcloud push
npx tgcloud migrate      # only when schema.js changed
```

Full command reference, database model, Mini App hosting, and limits: [references/serverless.md](../skills/telegram-serverless/references/serverless.md).

---

## 7. Verification & Health Check

Test the converter and validator on the bundled templates (run from the repository root):

```bash
python skills/telegram-skills-bot/scripts/converter.py skills/telegram-skills-bot/scripts/templates/invoice_receipt.html
python skills/telegram-skills-bot/scripts/converter.py skills/telegram-skills-bot/scripts/templates/ai_streaming_draft.html --draft
```

If the validator outputs `Overall Status: ✅ VALID & STANDARD`, the skill is fully functional.
