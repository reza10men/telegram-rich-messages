[🇮🇷 راهنمای فارسی (Persian Documentation)](README_FA.md)

# Telegram Skills Bot — Telegram Bot Skills and Serverless Toolkit

Validation tools, templates, and agent skills for building Telegram bots (Bot API 10.1–10.5) — including Rich Messages, canvas mini-documents, and serverless bot backends — and hosting bot backends on Telegram serverless infrastructure.

[![Telegram Bot API](https://img.shields.io/badge/Telegram_Bot_API-10.1_to_10.5-blue.svg)](https://core.telegram.org/bots/api)
[![Platform](https://img.shields.io/badge/Platform-Claude_Code_|_OpenClaw_|_Cursor_|_Hermes-brightgreen.svg)]()
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero_External-orange.svg)]()
[![License](https://img.shields.io/badge/License-MIT-purple.svg)]()

---

## Overview

Starting with Bot API 10.1, Telegram expanded messages from 4,096-character plain text limits to 32,768-character documents with native layout components. Messages can render formatted tables, LaTeX equations, collapsible sections, in-text buttons, media carousels, and live streaming drafts.

This repository packages specifications, validation scripts, and templates into two agent skills:
- `telegram-skills-bot`: Telegram bot skills — Rich Messages UI formatting, schema validation, canvas templates, and API publishers. Rich Messages is one capability of this skill, not the whole skill.
- `telegram-serverless`: Edge handlers, SQLite migrations, and Mini App endpoints deployed via the `tgcloud` CLI.

### Capabilities

- Messages accept up to 32,768 UTF-8 characters. Wrapping large tables or secondary sections inside `<details>` prevents silent truncation on desktop clients.
- Native data tables accept boolean attributes (`bordered`, `striped`, `compact`), cell alignment, and `colspan`/`rowspan` across up to 20 columns.
- Mathematical equations render inline using `<tg-math>` or `$...$` and as multi-line blocks using `$$...$$`.
- Interactive buttons sit directly inside message text through `<tg-button-row>` (1 to 8 buttons per row) with `primary`, `success`, `danger`, and `link` styles. Inline and reply keyboards support the same three colours (`primary` / `success` / `danger`) via `InlineKeyboardButton.style` / `KeyboardButton.style` since Bot API 9.4 (Feb 9, 2026) — `reply_markup` is not monochrome.
- Media galleries support swipeable carousels (`<tg-slideshow>`) and mosaic grids (`<tg-collage>`).
- Collapsible accordions (`<details>` and `<summary>`), expandable quotes (`<blockquote expandable>`), and magazine pull quotes (`<aside>`).
- Ephemeral live drafts stream via `sendRichMessageDraft` with animated `<tg-thinking>` blocks and finalize using `sendRichMessage`.
- Right-to-left layout renders properly across Persian, Arabic, Hebrew, and Urdu with `"is_rtl": true`.
- One-tap copying on mobile for crypto addresses, order IDs, and voucher codes wrapped in `<code>` or `<pre>`.
- Serverless hosting runs bot handlers, Mini App endpoints, and managed SQLite directly on Telegram infrastructure without external servers.

### What's new in Bot API 10.4 and 10.5

- **Coloured inline/reply buttons (Bot API 9.4, corrected Dec 4, 2026):** `InlineKeyboardButton` and `KeyboardButton` take `style="primary" | "success" | "danger"`. Earlier versions of this skill wrongly called `reply_markup` monochrome and claimed colour required a Rich Message — that is fixed in `SKILL.md` §6.1, `references/decision_matrix.md` §4.2, `references/troubleshooting.md` §10–11 and `references/api_reference.md`. Style renders only on clients released after Feb 9, 2026.

- **HTML widgets (10.4, Nov 9, 2026):** `sendWidget`, `sendSharedWidget`, `answerWidgetQuery`, `editMessageWidgetData`, `editSharedWidgetData` — a sandboxed HTML document (32,768 bytes raw / 4,096 bytes compressed) inside a message. **Blocked for general bots in production since Nov 13, 2026** (`400 INPUT_MEDIA_WIDGET_NOT_ALLOWED`); 10.5 did not restore them.
- **Ephemeral callback-only replies (10.4):** `sendRichMessage` can reply ephemerally with only `callback_query_id`, without `receiver_user_id` or `chat_id`.
- **Quote rich messages (10.4):** `ReplyParameters.quote_rich_texts` and `TextQuote.rich_texts`.
- **New entity types (10.4):** `ton_address` and `bank_card_number`.
- **Expandable block quotations (10.5, breaking):** in `blocks` mode, `RichBlockExpandableBlockQuotation` / `InputRichBlockExpandableBlockQuotation` use `blocks`, not `text`.
- **`setMySettings` and `BotFullInfo` (10.5, Nov 22, 2026):** change bot settings from code, including `callback_query_mode`; `getMe` now returns `BotFullInfo`, not `User`.

---

## Installation

### Claude Code

Run the setup script for your operating system from the repository root:

```bash
# Linux, macOS, or Git Bash
bash install/install.sh

# Windows (PowerShell)
.\install\install.ps1

# Windows (Command Prompt)
install\install.bat
```

The installer registers both skills into `~/.claude/skills/`:
- `telegram-skills-bot`: Telegram bot skills — Rich Messages canvas UI, formatting, validation, and templates
- `telegram-serverless`: tgcloud deployment, V8 handlers, and SQLite schemas

### Other agent environments

For Cursor, Windsurf, OpenClaw, or Hermes, copy the skill directories into your environment's skill folder:

```bash
mkdir -p ~/.claude/skills
cp -r skills/telegram-skills-bot ~/.claude/skills/
cp -r skills/telegram-serverless ~/.claude/skills/
```

If you use Cursor or Windsurf rules, point `.cursor/rules` or `.windsurfrules` to `skills/telegram-skills-bot/SKILL.md`.

---

## Directory layout

```
.
├── README.md
├── README_FA.md
├── package.py                                  # Builds distributable skill archives
├── install/
│   ├── install.sh                              # Bash installer
│   ├── install.ps1                             # PowerShell installer
│   └── install.bat                             # Windows batch installer
├── skills/
│   ├── telegram-skills-bot/                      # Telegram bot skills: Rich Messages canvas UI, tables, LaTeX, and validation
│   │   ├── SKILL.md                            # Agent instructions and API spec
│   │   ├── references/
│   │   │   ├── api_reference.md                # Tag catalogue and TypeScript interfaces
│   │   │   ├── decision_matrix.md              # UX friction levels and interaction patterns
│   │   │   ├── troubleshooting.md              # Limits, client quirks, and error resolutions
│   │   │   └── official/                       # Telegram Bot API 10.1–10.5 changelogs
│   │   └── scripts/
│   │       ├── converter.py                    # Pre-flight payload validator
│   │       ├── publish.py                      # CLI publisher and streaming client
│   │       └── templates/
│   │           ├── invoice_receipt.html        # Billing invoice template
│   │           ├── rates_dashboard.html        # Crypto and forex rate dashboard
│   │           ├── coupon_card.html            # Promotional discount card
│   │           ├── ai_streaming_draft.html     # Live draft with tg-thinking
│   │           ├── ai_report.html              # Analytical report layout
│   │           ├── ecommerce_product.html      # Product card with slideshow
│   │           ├── article_fa.md               # Persian RTL article template
│   │           ├── scientific_paper.md         # Academic paper with LaTeX
│   │           ├── blocks_example.json         # Example blocks-mode payload
│   │           ├── ephemeral_callback_reply.html # Ephemeral callback-only reply template
│   │           ├── quote_rich_message.md       # Quote rich message template
│   │           ├── ton_bank_card.html          # TON address and bank card template
│   │           └── widget.html                 # HTML widget template
│   │
│   └── telegram-serverless/                    # Telegram edge hosting and SQLite backend
│       ├── SKILL.md                            # Serverless architecture and CLI guide
│       ├── references/
│       │   └── serverless.md                   # Runtime specifications and API details
│       └── templates/
│           ├── serverless_rich_lib.js          # Shared helper module
│           └── starter/                        # Project starter with schema and message handler
└── docs/                                       # Additional guides and historical notes
```

---

## CLI and scripts

The scripts in `skills/telegram-skills-bot/scripts/` rely solely on the Python standard library (`urllib.request`) and do not require external packages.

### Pre-flight validation

Validate markup, character counts, table limits, and tag legality before sending:

```bash
# Validate a permanent rich message
python skills/telegram-skills-bot/scripts/converter.py skills/telegram-skills-bot/scripts/templates/invoice_receipt.html

# Validate an ephemeral streaming draft (allows <tg-thinking>)
python skills/telegram-skills-bot/scripts/converter.py skills/telegram-skills-bot/scripts/templates/ai_streaming_draft.html --draft
```

### CLI publishing

Use `publish.py` to send messages, stream drafts, edit messages, or react:

```bash
# Send a permanent rich message
python skills/telegram-skills-bot/scripts/publish.py -t "BOT_TOKEN" -c "@channel_or_chat_id" -f skills/telegram-skills-bot/scripts/templates/invoice_receipt.html

# Stream an ephemeral draft (30-second TTL)
python skills/telegram-skills-bot/scripts/publish.py -t "BOT_TOKEN" -c "123456789" -f skills/telegram-skills-bot/scripts/templates/ai_streaming_draft.html --draft --draft-id 101

# Edit an existing message
python skills/telegram-skills-bot/scripts/publish.py -t "BOT_TOKEN" -c "123456789" -f skills/telegram-skills-bot/scripts/templates/rates_dashboard.html --edit 98765

# Send an emoji reaction
python skills/telegram-skills-bot/scripts/publish.py -t "BOT_TOKEN" -c "123456789" -m 98765 --react "👍"
```

### Python helper

You can also import the helper functions into your own Python scripts:

```python
import sys
sys.path.append("skills/telegram-skills-bot/scripts")
from publish import send_telegram_rich_message

response = send_telegram_rich_message(
    bot_token="YOUR_BOT_TOKEN",
    chat_id=123456789,
    content="<h1>Order Confirmation</h1><p>Your payment has been processed.</p>",
    content_type="html",
    is_rtl=False,
)
print("Delivered:", response.get("ok"))
```

---

## Telegram serverless deployment

For stateful bots, Mini App backends, or token-by-token AI streaming without managing a VPS, you can host your code directly on Telegram edge infrastructure. Detailed runtime specifications are available in [skills/telegram-serverless/references/serverless.md](skills/telegram-serverless/references/serverless.md).

### Quick start with tgcloud

1. Enable Serverless in [@BotFather](https://t.me/BotFather) (`/mybots` -> Bot Settings -> Serverless -> Turn On), then copy the CLI access token from `CLI Access`.
2. Scaffold a project (requires Node.js 18+):
   ```bash
   npm create @tgcloud/bot my-bot
   cd my-bot
   ```
3. Authenticate the CLI:
   ```bash
   npx tgcloud login
   ```
4. Copy the rich message helper into your project:
   ```bash
   cp ../skills/telegram-serverless/templates/serverless_rich_lib.js tgcloud/lib/rich.js
   ```
5. Test handlers locally, then deploy:
   ```bash
   npx tgcloud run handlers/message '{ "chat": { "id": 1 }, "text": "hi" }'
   npx tgcloud push
   npx tgcloud migrate
   ```

### Local CLI vs Serverless runtime

| Operation | CLI script | Serverless handler |
| :--- | :--- | :--- |
| Send rich message | `publish.py -f file.html` | `api.sendRichMessage({ chat_id, rich_message })` |
| Stream draft | `publish.py --draft --draft-id 101` | `api.sendRichMessageDraft({ chat_id, draft_id, rich_message })` |
| Edit message | `publish.py --edit 98765` | `api.editMessageText({ chat_id, message_id, rich_message })` |
| Emoji reaction | `publish.py -m 98765 --react "👍"` | `api.setMessageReaction({ chat_id, message_id, reaction: [...] })` |

### Serverless runtime notes

- Handlers execute in isolated V8 environments without filesystem access or third-party npm modules.
- Local imports require explicit `.js` extensions (for example, `import { rich } from '../lib/rich.js'`).
- The colocated SQLite database is accessed via async SDK calls (`await db.query(...)`).
- The database schema DSL does not support foreign key declarations (`.references()` will throw an error).
- Outbound streaming responses (`fetch` with `res.body`) pipe into `sendRichMessageDraft` loops without hitting message edit rate limits.

---

## Rules and API constraints

Telegram rejects payloads with HTTP 400 if any of these formatting rules are violated:

- Supply exactly one payload field in `InputRichMessage`: either `html`, `markdown`, or `blocks`. Combining multiple formats causes an immediate error.
- Use `<tg-button>` nested within `<tg-button-row>`. The generic HTML `<button>` tag is not recognized. Limit rows to at most 8 buttons. Keeping messages to at most 10 button rows is recommended for readability — there is no official row limit.
- Restrict `<tg-thinking>` to ephemeral drafts sent via `sendRichMessageDraft`. Permanent messages through `sendRichMessage` reject this tag.
- Apply `style="link"` only to `type="callback_data"` buttons. It is not supported on `url` or `web_app` buttons.
- Use standard boolean attributes for tables (`<table bordered striped compact>`). Tables allow up to 20 columns.
- Keep in mind that `type="web_app"` buttons function only in 1-on-1 private bot chats, not in channels or supergroups.
- Wrap long tables or supplementary text in `<details>` blocks to keep initial message size below roughly 8,000 characters. While the API accepts up to 32,768 characters, desktop clients may silently clip larger uncollapsed messages.
- Always set `"is_rtl": true` when publishing content in Persian, Arabic, Hebrew, or Urdu.
- Escape user-supplied data (`&`, `<`, `>`, `"`) before inserting it into HTML strings to prevent broken markup or unintentional button injection.

---

## License

This project is licensed under the MIT License.
