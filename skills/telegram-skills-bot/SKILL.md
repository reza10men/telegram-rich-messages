---
name: telegram-skills-bot
description: Authoritative Telegram bot skills engine for Bot API 10.1-10.5: Rich Messages and native canvas mini-documents, articles, native GFM data tables, LaTeX expressions, interactive button grids, collapsible drawers, swipeable carousels, live AI streaming, and HTML widgets (10.4, currently blocked for general bots). Rich Messages is one capability of this general Telegram bot skill, not the whole skill.
platforms: [windows, linux, macos]
metadata:
  openclaw:
    requires:
      plugins: ["telegram"]
  hermes:
    tags: [telegram, telegram-bot, telegram-skills-bot, rich-message, formatting, markdown, latex, gfm, articles, native-tables, ai-streaming, bot-api, widgets]
---

# Telegram Skills Bot — Telegram Bot Skills & Rich Messages Engine (Bot API 10.1–10.5)

> **Official Telegram Bot API:** 10.1+ (with incremental enhancements in 10.2, 10.3, 10.4 — Nov 9, 2026 — and 10.5 — Nov 22, 2026, current as of Dec 1, 2026)
> **Button colours on `reply_markup` are Bot API 9.4 (Feb 9, 2026), not 10.x — corrected Dec 4, 2026, see §6.1.** `InlineKeyboardButton` and `KeyboardButton` take `style="primary" | "success" | "danger"`. Do NOT claim inline/reply keyboards are monochrome.
> **Skill Purpose:** General Telegram bot skills — authoritative engineering specification, validation rules, formatting patterns, API method signatures, and production toolkits for Telegram bots. Rich Messages is one capability of this skill: rendering native canvas mini-documents, articles, data tables, LaTeX formulas, interactive button rows, collapsible drawers, swipeable carousels, and live AI streaming within Telegram chats.
> **Compatibility:** Claude Code, OpenClaw (`openclaw skill install telegram-skills-bot`), Hermes Agent, and Cursor.
> **Companion Skill:** For deploying bot backends and webhook handlers directly onto Telegram infrastructure without a VPS, see the companion skill `telegram-serverless`.

## Quick Navigation & Local References
- **[Decision Matrix & Agent UX](references/decision_matrix.md):** The Friction Hierarchy (Levels 0–4), Mobile Tap-to-Copy standard, Button ergonomics, Plain text vs Rich Message decision rule.
- **[Technical API Reference](references/api_reference.md):** Complete technical specification of 24+ native HTML tags, API methods, and TypeScript data models.
- **[Troubleshooting & Limits](references/troubleshooting.md):** Hard limits matrix, common API errors (400/429), and client quirk mitigations.

---

## 1. Principles & Architecture

Telegram Rich Messages (introduced in Bot API 10.1 and enhanced across 10.2, 10.3, 10.4 & 10.5) revolutionize bot communications by transforming legacy single-thread 4,096-character plain text into an interactive, **native block-based mini-document canvas**.

### Legacy Messages vs. Rich Messages

| Capability | Standard Message (Legacy) | Rich Message (Bot API 10.1–10.5) |
| :--- | :--- | :--- |
| **Max Character Limit** | 4,096 UTF-8 characters | **32,768 UTF-8 characters (8x increase)** |
| **Data Tables** | Not supported (simulated with mono `code`) | **Native tables with borders (`bordered`), stripes (`striped`), compact density (`compact`), cell merging (`colspan`/`rowspan`), and cell alignment** |
| **Collapsible Drawers** | Not supported | **Native `<details>` & `<summary>` accordions toggled interactively inside chat** |
| **Button Placement** | Bottom only (Inline Keyboard) | **In-text interactive button rows (`<tg-button-row>`) with custom alignment and styles** |
| **Inline Media** | Single photo/video or separate album | **Native collage grid (`<tg-collage>`) and swipeable carousel (`<tg-slideshow>`)** |
| **Interactive Checklists** | Manual text editing or static emojis | **Native checkboxes (`<input type="checkbox">` or `- [x]`)** |
| **Live AI Streaming** | Repeated `editMessageText` (high rate-limit risk) | **Native ephemeral draft streaming via `sendRichMessageDraft` with `<tg-thinking>`** |
| **Right-to-Left (RTL)** | Relies on first strong character or client locale | **Native parameter `"is_rtl": true` for Persian, Arabic, and Hebrew** |
| **Mathematical Formulas** | Plain unicode | **Native LaTeX expressions inline (`<tg-math>`, `$...$`) and display block (`$$...$$`)** |

---

## 2. Hard Rules (Production Correctness — Non-Negotiable)

Deviation from these rules produces API validation errors (HTTP 400), rejected payloads, or broken client rendering:

1. **Strictly Single-Mode Input in `InputRichMessage`:**  
   The `rich_message` object MUST contain **exactly one** of `html`, `markdown`, or `blocks`. Combining two or more triggers an immediate HTTP 400 Bad Request.
2. **`<tg-thinking>` Restriction:**  
   The `<tg-thinking>` tag/block is permitted **only** in ephemeral draft streaming via `sendRichMessageDraft`. It is **strictly forbidden** in permanent messages (`sendRichMessage`) and will be rejected by the Telegram API.
3. **Safe Character Threshold (<8,000 Chars — UNOFFICIAL HEURISTIC):**  
   While Telegram's hard limit is 32,768 UTF-8 characters, desktop and legacy clients suffer from silent truncation when messages contain large tables exceeding ~8,000 characters. For long articles, wrap supplementary sections inside `<details><summary>...</summary>...</details>`. **Note:** the 8,000 figure is this skill's own heuristic, not an official Telegram limit — the other numbers in this section (32,768 / 500 / 16 / 50 / 20) are official.
4. **Button Tags & Grids:**  
   NEVER use standard HTML `<button>`. ALWAYS use `<tg-button>` enclosed in `<tg-button-row align="left|center|right">`. Maximum **8 buttons per row** (official, `InputRichBlockButtons`: "List of 1-8 buttons to send"). There is **no official limit on button rows per message** — verified 2026-12-02 against core.telegram.org/bots/api: the official Rich Message Limits list (32,768 chars, 500 blocks, 16 nesting, 50 media, 20 columns) has no row limit and "10 rows" appears nowhere in the official docs. The skill **recommends at most 10 rows** for readability (design guideline only; the validator warns, it does not reject).
5. **Button Style Constraints:**  
   `style="link"` (borderless text hyperlink) is valid **strictly and only** for `type="callback_data"`. It is forbidden on `url` or `web_app` buttons.
6. **Web App Button Scope:**  
   `type="web_app"` buttons inside Rich Messages function **only in 1-on-1 private chats** between user and bot. They are disabled in channels, groups, and business accounts.
7. **Ephemeral Draft Expiration (~30s Lifetime):**  
   Drafts sent via `sendRichMessageDraft` are ephemeral and expire in ~30 seconds, and are cleared when the permanent message is sent with `sendRichMessage`. Upon streaming completion, always call `sendRichMessage` to persist the final message.
8. **HTML Table Attributes:**  
   Use standard HTML boolean attributes: `<table bordered striped compact>` (NOT JSON attributes like `is_compact="true"`). Maximum **20 columns** per table.
9. **Markdown Inside HTML Block Tags:**  
   Markdown formatting does NOT parse inside HTML block tags, with exactly **three exceptions**: `<details>`, `<tg-collage>`, and `<tg-slideshow>`. In other HTML blocks, use valid HTML tags.
10. **Right-to-Left (RTL) Rule:**  
    Whenever generating content in Persian, Arabic, Hebrew, or Urdu, **ALWAYS** set `"is_rtl": true` in `InputRichMessage`.
11. **Expandable Block Quotations in 10.5 (BREAKING):**  
    In `blocks` mode, `RichBlockExpandableBlockQuotation` / `InputRichBlockExpandableBlockQuotation` no longer take `text` — they take `blocks` (arbitrary nested blocks). Old payloads using `text` will be rejected. In HTML mode, `<blockquote expandable>` is unchanged.
12. **HTML Widgets in 10.4 — CURRENTLY BLOCKED FOR GENERAL BOTS:**  
    `sendWidget` exists since Bot API 10.4 (Nov 9, 2026), but since Nov 13, 2026 Telegram blocks general bots from sending widgets even in private chats (`400 INPUT_MEDIA_WIDGET_NOT_ALLOWED`, confirmed by Bot API contributor levlam). Do NOT promise widget delivery in production. Build widget HTML for the test server / future re-enablement only, and always offer a Rich Message fallback. See §3.4.
13. **Ephemeral Callback-Only Replies in 10.4:**  
    `sendRichMessage` (and other send methods) can now reply ephemerally with only `callback_query_id` in `ephemeral_message_parameters`, without `receiver_user_id` and without `chat_id`. Handle `CallbackQuery` accordingly — see §3.5 for `callback_query_mode`.

---

## 3. Telegram API Methods

### 3.1. `sendRichMessage` (Final / Persistent Message)
Publishes a permanent Rich Message to a chat, group, or channel. On success the sent `Message` is returned. If the message contains a block with a media element, the bot must have the right to send that media to the chat.

```json
{
  "chat_id": 123456789,
  "rich_message": {
    "html": "<h1>Order Receipt</h1><p>Thank you for your purchase.</p>",
    "is_rtl": false
  },
  "disable_notification": false,
  "protect_content": false
}
```

**Key Parameters:**
- `chat_id` (Integer | String, Required *unless* the message is sent as an ephemeral reply to a callback query — see Hard Rule 13): Target chat ID or `@channel_username`.
- `rich_message` (`InputRichMessage`, Required): The Rich Message payload.
- `business_connection_id` (String, Optional): Business connection identifier. A bot can send rich messages on behalf of a business account only if the corresponding user can send rich messages.
- `message_thread_id` (Integer, Optional): Topic ID — only for forum supergroups and private chats of bots with forum topic mode enabled.
- `direct_messages_topic_id` (Integer, Optional): DM topic identifier. **Required if the message is sent to a direct messages chat.**
- `ephemeral_message_parameters` (`EphemeralMessageParameters`, Optional): Private ephemeral view. Must contain `receiver_user_id` **or** `callback_query_id` (see §3.7). `replace_callback_query_message: true` shows the ephemeral message in place of the original message — but it must be `false` for callback queries from ephemeral messages.
- `reply_parameters` (`ReplyParameters`, Optional): Description of the message to reply to — see §3.8 for `quote_rich_texts` semantics (max 32 quoted texts, total ≤1,024 chars).
- `reply_markup` (`InlineKeyboardMarkup` | `ReplyKeyboardMarkup` | `ReplyKeyboardRemove` | `ForceReply`, Optional): Additional interface options. This is a legal `sendRichMessage` parameter. `InlineKeyboardButton` and `KeyboardButton` also support `style` since Bot API 9.4 — see §6.1. `reply_markup` is NOT monochrome; use it when buttons must sit below a plain message.
- `message_effect_id` (String, Optional): Visual animated message effect ID (private chats only).
- `suggested_post_parameters` (`SuggestedPostParameters`, Optional): Parameters of a suggested post; direct-messages chats only. **If the message is sent as a reply to another suggested post, that suggested post is automatically declined.**
- `disable_notification` (Boolean, Optional): Sends silently without alert sound.
- `protect_content` (Boolean, Optional): Prevents forwarding, saving, and screenshots.
- `allow_paid_broadcast` (Boolean, Optional): Allows up to **1,000 messages per second**, ignoring broadcast limits, for 0.1 Telegram Stars per message. Only successfully delivered messages are charged; Stars are withdrawn from the bot's balance. Must be enabled in @BotFather (requires a 100,000-Star balance and 100,000 MAU).

### 3.2. `sendRichMessageDraft` (Live AI Streaming Preview)
Streams dynamic output with real-time animated updates and an ephemeral lifetime of ~30 seconds. Returns `True` on success — not a `Message`.

```json
{
  "chat_id": 123456789,
  "draft_id": 101,
  "rich_message": {
    "html": "<tg-thinking>Analyzing query and querying cloud models...</tg-thinking><p>Partial answer...</p>",
    "is_rtl": false
  },
  "can_stop": true,
  "keep_on_stop": true
}
```

**Key Parameters:**
- `chat_id` (Integer, Required): Target user's private chat ID.
- `draft_id` (Integer, Required): Non-zero unique numeric draft ID. Consecutive updates with the **same** `draft_id` are animated (smooth streaming); a different ID replaces the draft without animation.
- `rich_message` (`InputRichMessage`, Required): Partial draft payload (may include `<tg-thinking>`). Direct upload of new files and explicit upload of files by URL **is not supported** — reference existing Telegram file IDs only.
- `message_thread_id` (Integer, Optional): Topic ID in private chats with forum mode.
- `can_stop` (Boolean, Optional): Displays a native Stop Generation button.
- `keep_on_stop` (Boolean, Optional): Keeps the draft on screen if the user clicks Stop — **but only briefly**: the draft still disappears after a short time or if the bot sends a message. To fully preserve the partial draft, send it as a new message with `sendRichMessage`.

**Lifecycle:** Drafts expire in ~30 seconds and are cleared when the permanent message is sent with `sendRichMessage`. Sending an empty draft, or a draft containing only `<tg-thinking>…</tg-thinking>` (or `InputRichBlockThinking`), renders an animated "thinking" placeholder.

**Webhook Event on Stop Generation:**  
When the user clicks the native Stop button, Telegram delivers an update containing `stopped_message_generation` with `chat`, `draft_id`, and `message_thread_id`. On receiving it, cancel the generation loop — the draft will not keep itself alive.

### 3.3. `editMessageText` (Rich Message Update)
Transforms a legacy text message or an existing Rich Message into an updated Rich Message. Returns the edited `Message`, or `True` if an inline message was edited.

```json
{
  "chat_id": 123456789,
  "message_id": 98765,
  "rich_message": {
    "html": "<h1>Updated Report</h1><p>Status changed to completed.</p>",
    "is_rtl": false
  }
}
```

| Parameter | Type | Required | Description |
| :--- | :--- | :---: | :--- |
| `business_connection_id` | String | No | Business connection identifier |
| `chat_id` | Integer \| String | Conditionally | Required if `inline_message_id` is not specified |
| `message_id` | Integer | Conditionally | Required if `inline_message_id` is not specified |
| `inline_message_id` | String | Conditionally | Identifier of the inline message; required if `chat_id` + `message_id` are not specified |
| `text` | String | Conditionally | 1–4,096 characters after entity parsing; required if `rich_message` is not specified |
| `parse_mode` | String | No | `HTML`, `Markdown`, or `MarkdownV2` (only with `text`) |
| `entities` | Array of `MessageEntity` | No | Entities for `text` |
| `link_preview_options` | `LinkPreviewOptions` | No | Link preview options for `text` |
| `rich_message` | `InputRichMessage` | Conditionally | Required if `text` is not specified |
| `reply_markup` | `InlineKeyboardMarkup` | No | Inline keyboard only |

**Rules:**
- `text` and `rich_message` are either/or — exactly one must be provided.
- **48-hour business-edit window:** business messages not sent by the bot and without an inline keyboard can only be edited within 48 hours.
- **Upload ban is inline-only:** direct upload of new files / upload by URL is not supported **when an inline message is edited**. Ordinary (chat) edits are not subject to that ban as a blanket rule.
- Editing a message to identical content fails with `message is not modified` — make edits idempotent-aware (see Troubleshooting §2).

### 3.7. Ephemeral Edit / Delete Methods (Bot API 10.2–10.3)

Ephemeral messages are **not** addressed by `message_id` — their `message_id` is `0`. They are addressed by the triple (`chat_id`, `receiver_user_id`, `ephemeral_message_id`).

| Method | Key parameters | Returns | Notes |
| :--- | :--- | :---: | :--- |
| `editEphemeralMessageText` | `chat_id`, `receiver_user_id`, `ephemeral_message_id` (all required); `text` 1–4,096 **or** `rich_message`; `parse_mode`, `entities`, `link_preview_options`, `reply_markup` | `True` | Delivery of the edit is not guaranteed, especially if the user is offline. `rich_message` support added in 10.3. |
| `editEphemeralMessageMedia` | Same triple; new media | `True` | New-file upload supported since 10.3. |
| `editEphemeralMessageCaption` | Same triple; caption | `True` | `show_caption_above_media` added in 10.3. |
| `editEphemeralMessageReplyMarkup` | Same triple; `reply_markup` | `True` | — |
| `deleteEphemeralMessage` | Same triple | `True` | — |

### 3.8. `ReplyParameters` and Quoting Rich Messages (Bot API 10.4)

```typescript
interface ReplyParameters {
  message_id?: number;              // required unless ephemeral_message_id is given
  chat_id?: number | string;        // reply in a different chat; not supported for business-account, channel-DM or ephemeral messages
  ephemeral_message_id?: number;    // reply to an ephemeral message: the reply must itself be ephemeral, within 15 s
  allow_sending_without_reply?: boolean;
  quote?: string;                   // 0–1,024 chars; must be an exact substring of the quoted message, including bold/italic/underline/strikethrough/spoiler/custom-emoji/date_time entities, or the send fails
  quote_parse_mode?: string;
  quote_entities?: MessageEntity[];
  quote_position?: number;
  quote_rich_texts?: RichText[];    // one element per quoted text of a RichMessage, in order of appearance
  checklist_task_id?: number;
  poll_option_id?: number;
}
```

`quote_rich_texts` semantics: one `RichText` element **for each quoted text** of the message, in order of appearance. A "quoted text" is: paragraph / heading / preformatted / footer / math text; block- or pull-quote text **and credit**; details summary; table caption **and each cell**; media / collage / slideshow / map caption **and credit**. At most **32 quoted texts**, total length **≤1,024 characters**. The read-side counterpart is `TextQuote.rich_texts`.

### 3.4. HTML Widgets — Bot API 10.4 (Nov 9, 2026) — BLOCKED FOR GENERAL BOTS SINCE NOV 13, 2026

A widget is a small interactive HTML document sent *inside* a message, not a separate Mini App. One self-contained HTML document, max **32,768 bytes raw, 4,096 bytes after zlib level-9 compression**, run in a sandbox on the user's device with **no network access** (`fetch` / `WebSocket` fail). State is bot-controlled only: `chat_data` (per message) and `public_data` (shared wherever the widget is shown).

New methods: `sendWidget`, `sendSharedWidget`, `answerWidgetQuery`, `editMessageWidgetData`, `editSharedWidgetData`. New updates: `widget_query`, `shared_widget_query` (types: `WidgetQueryTypeData`, `WidgetQueryTypeSignData`, `WidgetQueryTypeSentTransaction`, `WidgetQueryWallet` — TON wallet signing / transactions). New classes: `Widget`, `InputWidgetMessageContent`, `InputSharedWidgetMessageContent`. Widget messages can't be copied (`copyMessage` / `copyMessages`), and `can_send_other_messages` now also covers widgets.

```json
{
  "chat_id": 123456789,
  "html": "<h3>Order #1042</h3><p>2 × Margherita, 1 × Lemonade</p><p><strong>Total: $23.50</strong></p>",
  "caption": "Order #1042: $23.50"
}
```

**⚠️ Production status (verified Dec 1, 2026):** In the official 10.4 changelog widgets were production-only in private chats with protected content. On Nov 13, 2026 Telegram blocked general bots from sending them even in private chats — `400 Bad Request: INPUT_MEDIA_WIDGET_NOT_ALLOWED` (confirmed by Bot API contributor levlam: "currently, general bots aren't allowed to use widgets even in private chats"). Bot API 10.5 (Nov 22) did **not** restore them, and no restoration date has been announced. Old widgets already delivered still render; only *new* sends are blocked. Verified live with KlaussX_bot on Dec 1, 2026, including a minimal `<h3>hi</h3>` payload. Build widget HTML now for test-server use and future re-enablement only; always ship a Rich Message fallback first. See `scripts/converter.py --widget` for size validation. Clients that do not support widgets show the message as unsupported media with its caption — so write the caption as a usable fallback.

#### `sendWidget` — full parameter table

Returns the sent `Message`.

| Parameter | Type | Required | Description |
| :--- | :--- | :---: | :--- |
| `chat_id` | Integer \| String | Yes | Target chat (private chats in production) |
| `message_thread_id` | Integer | No | Topic ID |
| `html` | String | Yes | 1–32,768 bytes raw, ≤4,096 bytes after zlib level-9 compression |
| `width` | Integer | No | Widget width; omitted = full message-bubble width |
| `height` | Integer | No | 50–600; omitted = fit content |
| `public_data` | String | No | Shared state, 0–1,024 bytes |
| `chat_data` | String | No | Per-message state, 0–1,024 bytes |
| `caption` | String | No | 0–1,024 characters |
| `parse_mode` | String | No | `HTML`, `Markdown`, or `MarkdownV2` (for `caption`) |
| `caption_entities` | Array | No | Entities for `caption` |
| `show_caption_above_media` | Boolean | No | Show caption above the widget |
| `allow_queries` | Boolean | No | Allow the widget to send queries to the bot |
| `is_shared` | Boolean | No | Send as a shared widget |
| `disable_notification` | Boolean | No | Silent send |
| `protect_content` | Boolean | No | Protect from forwarding/saving (widgets are protected by default in production) |
| `allow_paid_broadcast` | Boolean | No | Paid broadcast (see §3.1) |
| `message_effect_id` | String | No | Message effect ID (private chats only) |
| `reply_parameters` | `ReplyParameters` | No | Reply description (see §3.8) |
| `reply_markup` | InlineKeyboardMarkup | No | Inline keyboard |

#### Other widget methods

| Method | Key parameters | Rules |
| :--- | :--- | :--- |
| `sendSharedWidget` | `chat_id`, `widget_id` (+ caption / flags as in `sendWidget`) | Sends again a shared widget created by the bot |
| `answerWidgetQuery` | `widget_query_id` (required), `data` | Must be answered **within 15 seconds**. The answer goes only to the asking widget and **does not change widget state**. |
| `editMessageWidgetData` | `chat_id` + `message_id` **or** `inline_message_id`; new `chat_data` / `public_data` | Changes data of a widget in one message |
| `editSharedWidgetData` | `widget_id`, new `public_data` | Changes public data for **all** messages with the shared widget at once, **at most once per second** |

#### Widget state, queries and limits

- **State semantics:** `chat_data` is per-message state and is never carried by a forward. `public_data` is shared state: a forwarded widget gets a frozen copy of it, while a *shared* widget shares one live state. The HTML code itself is fixed at send time — **no method replaces it**; for a new layout, send a new widget (only the caption is editable).
- **Queries:** a widget request is 1–64 bytes; each user can send at most **5 queries per 5 seconds** from all widgets combined.
- **Shared-state refresh:** 30 s by default, 5–3,600 s via `cache_time`; an on-screen widget only receives new shared state after calling `TelegramWidget.watchPublicData()`.
- **Widget errors:** `INPUT_MEDIA_WIDGET_TOO_LARGE` (html >32,768 raw or >4,096 compressed), `INPUT_MEDIA_WIDGET_DATA_TOO_LARGE` (`chat_data`/`public_data` >1,024 bytes), `INPUT_MEDIA_WIDGET_HTML_INVALID` (invalid UTF-8 or NUL byte), `INPUT_MEDIA_WIDGET_NOT_ALLOWED` (general bots blocked since Nov 13, 2026).
- `Widget` object fields: `id` (shared widget only), `width`, `height`, `html`, `public_data`, `chat_data`. `InputWidgetMessageContent` / `InputSharedWidgetMessageContent` are for inline queries — test server only in production.

### 3.5. Bot API 10.5 — `setMySettings`, `BotFullInfo`, and Callback-Query Mode (Nov 22, 2026)

Source: core.telegram.org/bots/api — `setMySettings`, `BotFullInfo`, `User`, `CallbackQuery`, `getMe`. Verified 2026-12-02.

#### `setMySettings` — change bot settings from code instead of @BotFather

All **15** parameters are optional; settings that aren't specified remain unchanged. Returns `True` on success.

| Parameter | Type | What it does |
| :--- | :--- | :--- |
| `supports_inline_queries` | Boolean | `true` enables inline mode, `false` disables it |
| `inline_query_placeholder` | String | Placeholder shown in the input field after the bot's username. Pass an empty string to use the default placeholder |
| `needs_inline_query_location` | Boolean | `true` requests the user's location with every inline query, `false` stops requesting it |
| `inline_feedback_share_denominator` | Integer | The bot receives 1 out of N chosen inline results. Must be one of 1, 10, 100, or 1000. Pass 0 to stop receiving chosen inline results |
| `can_join_groups` | Boolean | `true` allows adding the bot to groups, `false` disallows it |
| `can_read_all_group_messages` | Boolean | `true` **disables privacy mode** (bot sees all group messages), `false` enables it |
| `can_connect_to_business` | Boolean | `true` allows connecting the bot to user accounts to manage them |
| `can_manage_bots` | Boolean | `true` allows creating other bots controlled by this bot |
| `supports_guest_queries` | Boolean | `true` allows guest queries from chats the bot isn't a member of |
| `supports_join_request_queries` | Boolean | `true` allows assigning the bot to process join-request queries |
| `has_topics_enabled` | Boolean | `true` enables forum topic mode in private chats with the bot |
| `allows_users_to_create_topics` | Boolean | `true` allows users to create and delete topics in private chats with the bot |
| `has_topic_sidebar` | Boolean | `true` shows topics in private chats with the bot in a sidebar |
| `can_communicate_with_bots` | Boolean | `true` allows the bot to communicate with other bots in groups, private chats, and through business accounts |
| `callback_query_mode` | String | `"default"` \| `"auto"` \| `"inline"` — see below |

**Validation / side-effects:**
- `inline_feedback_share_denominator` must be 1, 10, 100, 1000, or 0 (anything else is a 400).
- `callback_query_mode` must be `"default"`, `"auto"`, or `"inline"` (anything else is a 400).
- `has_topic_sidebar` only takes effect while `has_topics_enabled` is on.
- `can_read_all_group_messages: true` (privacy mode off) has no effect in groups where the bot already is — re-add the bot or make it an admin for the change to apply there.

```json
{ "supports_inline_queries": true, "inline_query_placeholder": "Search…", "callback_query_mode": "auto" }
```

#### `BotFullInfo` (BREAKING) — `getMe` now returns `BotFullInfo`, not `User`

`getMe` takes no parameters and returns a `BotFullInfo` object. Full field list (18 fields):

| Field | Type | Notes |
| :--- | :--- | :--- |
| `id` | Integer | Bot id (up to 52 significant bits — use 64-bit int) |
| `is_bot` | True | Always `true` |
| `first_name` | String | Bot's first name |
| `username` | String, optional | Bot's username |
| `active_usernames` | Array of String, optional | All active usernames of the bot (new in 10.5) |
| `can_join_groups` | Boolean | Bot can be added to groups |
| `can_read_all_group_messages` | Boolean | `true` if privacy mode is disabled |
| `supports_guest_queries` | Boolean | Guest queries from chats it isn't a member of |
| `supports_inline_queries` | Boolean | Inline queries supported |
| `inline_query_placeholder` | String, optional | Placeholder; omitted if the default is used (new in 10.5) |
| `needs_inline_query_location` | Boolean | Requests user location with every inline query (new in 10.5) |
| `can_connect_to_business` | Boolean | Can be connected to a user account to manage it |
| `has_main_web_app` | Boolean | Bot has a main Web App |
| `has_topics_enabled` | Boolean | Forum topic mode enabled in private chats |
| `allows_users_to_create_topics` | Boolean | Users may create/delete topics in private chats |
| `has_topic_sidebar` | Boolean | Topics in private chats are shown in a sidebar (new in 10.5) |
| `can_manage_bots` | Boolean | Other bots can be created to be controlled by this bot |
| `supports_join_request_queries` | Boolean | Bot supports join-request queries |

⚠️ **Do NOT read these from `BotFullInfo` — they are `setMySettings`-only, not `getMe` fields:** `inline_feedback_share_denominator` and `can_communicate_with_bots` and `callback_query_mode` are parameters you *send* to `setMySettings`; `getMe` never returns them. (An earlier version of this skill wrongly listed the first two as `BotFullInfo` fields — fixed 2026-12-02.)

`BotFullInfo` has **no** `last_name`, `language_code`, or `is_premium`. A plain `User` now holds only: `id`, `is_bot`, `first_name`, `last_name` (optional), `username` (optional), `language_code` (optional), `is_premium` (optional), `added_to_attachment_menu` (optional). Code that types `getMe` as `User` or reads getMe-only fields (`can_join_groups`, `supports_inline_queries`, …) from other `User` objects will break.

#### `CallbackQuery` — what arrives when a user presses a button (10.5)

| Field | Type | Notes |
| :--- | :--- | :--- |
| `id` | String | Unique identifier for this query |
| `from` | User | Sender |
| `message` | MaybeInaccessibleMessage, optional | Message sent by the bot with the callback button — present unless `inline_message_id` is used instead (see `callback_query_mode`) |
| `inline_message_id` | String, optional | Identifier of the message sent via the bot in inline mode. Can also be present for messages sent by the bot, depending on `callback_query_mode` |
| `chat_instance` | String | Global identifier of the chat the message was sent to (useful for high scores in games) |
| `data` | String, optional | Data associated with the callback button |
| `game_short_name` | String, optional | Short name of a Game |

Rules: exactly one of `data` or `game_short_name` is present. `message` is a `MaybeInaccessibleMessage` (`Message` | `InaccessibleMessage`) — it can be an inaccessible message, not a full one. **You must still call `answerCallbackQuery`** even if no notification is needed: clients show a progress bar until you do.

**`callback_query_mode` — `default` vs. `auto` vs. `inline`:**
- `"default"`: `message` is always used and contains an `InaccessibleMessage` if the message is inaccessible to the bot.
- `"auto"`: `inline_message_id` is used instead of `message` if the message is inaccessible to the bot; `message` can still contain an inaccessible message if the message has just been deleted.
- `"inline"`: `inline_message_id` is always used instead of `message`.
Handlers must accept a missing `message` whenever the mode is not `default` — and must also accept `message` being an `InaccessibleMessage` (only `chat` + `message_id` + `date` are present) in `default`/`auto`.

```python
# Safe callback handler pattern (works in all three modes)
def on_callback(query):
    answer_callback_query(query["id"])  # always answer first
    if "inline_message_id" in query:
        edit_message_by_inline_id(query["inline_message_id"], ...)
    elif query.get("message") and query["message"].get("text") is not None:
        edit_message(query["message"]["chat"]["id"], query["message"]["message_id"], ...)
    # else: message is inaccessible (deleted) — nothing to edit
```

- **Bot invite links:** Owners can invite up to 10 users at once via `https://t.me/botinvite/<bot_username>`; `WriteAccessAllowed` gained `inviter`.

### 3.6. Other 10.4 Additions Relevant to Rich Messages

- **Quote rich messages:** `TextQuote.rich_texts` and `ReplyParameters.quote_rich_texts` — quote a part of a Rich Message.
- **Ephemeral callback-only replies:** See Hard Rule 13 — `ephemeral_message_parameters: {"callback_query_id": "<id>"}` alone, no `chat_id` / `receiver_user_id` needed (except channel direct-message chats).
- **New entity types:** `RichTextTonAddress` / `MessageEntity` type `ton_address` (a TON blockchain address, represented as a `RichText` entity in a Rich Message) and `ton_wallet_card` on `ChatFullInfo`, plus `MessageEntity` type `bank_card_number`. `bank_card_number` is an auto-detected entity, alongside URLs, email addresses, mentions, hashtags, cashtags, bot commands, and phone numbers (see §4 `skip_entity_detection`). To suppress auto-detection, set `skip_entity_detection: true`.
- **Other 10.4:** `getChatShareThemeBackdrops` / `ChatShareTheme`, `getUniqueGift`, `deleteBusinessAccountGift`, `verifyUser` / `verifyChat` gained `custom_description_parse_mode` / `custom_description_entities`, `PaidMessagesWaived` service message, secondary bot usernames ending in `agent` / `ai` / `app` / `game` / `gay` for Premium owners, and topic links in private chats (`https://t.me/<bot_username>/<message_thread_id>`).

---

## 4. `InputRichMessage` Data Model

```typescript
interface InputRichMessage {
  // Exactly ONE of the following 3 fields must be provided:
  html?: string;
  markdown?: string;
  blocks?: InputRichBlock[];

  // Optional attributes:
  media?: InputRichMessageMedia[];
  is_rtl?: boolean;
  skip_entity_detection?: boolean;
}
```

- `html`: Document markup using supported Telegram Rich Message HTML tags.
- `markdown`: Document markup using Telegram Rich Markdown extended syntax.
- `blocks`: Direct block-tree array without parsing strings.
- `media`: Array of `InputRichMessageMedia` objects for media specified in the `html`/`markdown` fields using `tg://photo?id=`, `tg://video?id=`, `tg://document?id=`, or `tg://audio?id=` links. Each entry: `id` (1–64 chars, only `A-Z`, `a-z`, `0-9`, `_`, `-`) and `media` (`InputMediaAnimation` | `InputMediaAudio` | `InputMediaDocument` | `InputMediaPhoto` | `InputMediaVideo` | `InputMediaVoiceNote`). Everything except the media itself and its properties is ignored.
- `InputRichMessageContent`: the inline-query / Web App counterpart of `InputRichMessage` — the type to return a rich message from an inline query or a Web App. It is not a send-method parameter; see the official inline-mode docs for its fields.
- `is_rtl`: Boolean flag to enforce full Right-to-Left document layout.
- `skip_entity_detection`: If `true`, disables automatic detection of entities: URLs, email addresses, username mentions, hashtags, cashtags, bot commands, phone numbers, and bank card numbers. (IBANs are **not** in the official auto-detection list — do not list them as auto-detected.) Clients also show an "Open this link?" alert with the full URL before opening an inline link.

---

## 5. Native HTML Tag & Attribute Catalog (Bot API 10.1–10.5)

Telegram Rich Messages support a focused subset of semantic HTML tags optimized for messaging interfaces:

| Tag | Purpose | Supported Attributes |
| :--- | :--- | :--- |
| `<h1>` – `<h6>` | Document headings with hierarchical scale | None |
| `<p>` | Standard text paragraph (can contain inline `<tg-button>`) | None |
| `<footer>` | Muted footer text for metadata/copyright | None |
| `<hr/>` | Visual horizontal divider line | None (self-closing) |
| `<table>` | Native structured data table (max 20 columns) | `bordered`, `striped`, `compact` |
| `<caption>` | Header title or caption above the table | None |
| `<tr>` | Table row | None |
| `<th>`, `<td>` | Header cell / data cell | `colspan`, `rowspan`, `align="left\|center\|right"`, `valign="top\|middle\|bottom"` |
| `<details>` | Collapsible accordion / expandable drawer | `open` (expands by default) |
| `<summary>` | Always-visible header toggle for `<details>` | None |
| `<ul>` | Unordered bulleted list | None |
| `<ol>` | Ordered numbered list | `start="N"`, `type="a\|i"`, `reversed` |
| `<li>` | List item | `value="N"`, `type="a\|i"` (also on `<li>`, e.g. `<li value="7" type="i">`) |
| `<b>`, `<strong>` | Bold text | None |
| `<i>`, `<em>` | Italic text | None |
| `<u>`, `<ins>` | Underlined text | None |
| `<s>`, `<strike>`, `<del>` | Strikethrough text | None |
| `<code>` | Inline fixed-width code | None (language cannot be specified on standalone `<code>`) |
| `<pre>` | Preformatted fixed-width code block | Use nested `<pre><code class="language-python">…</code></pre>` to set the programming language; a language cannot be specified on a standalone `<code>` tag |
| `<mark>` | Marked (highlighted) text | None |
| `<sub>` | Subscript text | None |
| `<sup>` | Superscript text | None |
| `<br>` | Line break (inside `<blockquote>` and other text) | None (self-closing) |
| `<input type="checkbox">` | Interactive checklist box | `checked` (or `- [x]` / `- [ ]` in Markdown) |
| `<blockquote>` | Blockquote container | `expandable` (for collapsed toggle; in `blocks` mode since 10.5 use `blocks`, not `text`, inside `RichBlockExpandableBlockQuotation`) |
| `<aside>` | Magazine-style prominent pull quote | Works with `<cite>` |
| `<cite>` | Author, photographer, or citation source | None |
| `<tg-button-row>` | Horizontal flex container for in-text buttons | `align="left\|center\|right"` |
| `<tg-button>` | In-text interactive button (in `<tg-button-row>` or `<p>`) | `type`, `style="primary\|success\|danger\|link"`, `url`, `data`, `text`, `query` (for `switch_inline_query*`), `forward-text` and `request-write-access` (for `login_url`), `allow-user-chats`, `allow-bot-chats`, `allow-group-chats`, `allow-channel-chats` (for `switch_inline_query_chosen_chat`) |
| `<tg-collage>` | Multi-media mosaic grid | Works with `<figcaption>` and `<cite>` |
| `<tg-slideshow>` | Touch-swipeable carousel slideshow | Works with `<figcaption>` and `<cite>` |
| `<tg-document>` | Embedded file/document block (Added in Bot API 10.3) | `src` (HTTPS or `tg://document?id=...`) |
| `<tg-map>` | Native interactive map preview | `lat`, `long`, `zoom="0-24"`, `width`, `height` (self-closing). **Official (verified 2026-12-02, `InputRichBlockMap` on core.telegram.org/bots/api): zoom 0–24** — the 13–20 figure found in some mirrors is wrong. Width/height 0–10000 each, width+height must not exceed 10000 in total, width:height ratio at most 20. Map also supports a caption (`RichBlockCaption`) in blocks mode. |
| `<tg-math>` | Inline LaTeX mathematical equation | None (or `$formula$` in Markdown) |
| `<tg-math-block>` | Display block LaTeX equation in HTML mode | None (or `$$...$$` in Markdown) |
| `<tg-time>` | Adaptive locale-aware time formatter | `unix="1710000000"`, `format="wDT"` (regex: `r\|w?[dD]?[tT]?`). Markdown form: `![text](tg://time?unix=…&format=…)` |
| `<tg-emoji>` | Custom Telegram Premium animated emoji | `emoji-id="5368324170671202286"`. Only for bots whose owner has Telegram Premium or that purchased usernames on Fragment. **Always provide a standard Unicode fallback emoji** inside the tag for clients/notifications that do not render custom animations. |
| `<tg-thinking>` | Animated AI reasoning state (**Drafts only**) | None |
| `<tg-spoiler>` | Concealed tap-to-reveal content | None (or `\|\|text\|\|` in Markdown) |
| `<tg-reference>` | Footnote or anchor destination | `name="note-1"` |
| `<a>` | Hyperlink, anchor jump, mention, or action | `href`, `name` |
| `<img>`, `<video>`, `<audio>` | Media blocks | `src`, `tg-spoiler` |
| `<figure>`, `<figcaption>` | Media container with caption and credit | None |

### 5.1. `RichText*` Entity Catalog (blocks mode)

In `blocks` mode every inline span is a `RichText` value (a plain string, or a single-element object). This is the complete list (10.1, plus `Button` in 10.3 and `TonAddress` in 10.4):

| `RichText` type | Meaning | HTML / Markdown mapping |
| :--- | :--- | :--- |
| `RichTextBold` | Bold | `<b>` / `<strong>`, `**…**` |
| `RichTextItalic` | Italic | `<i>` / `<em>`, `*…*` / `_…_` |
| `RichTextUnderline` | Underline | `<u>` / `<ins>` |
| `RichTextStrikethrough` | Strikethrough | `<s>` / `<strike>` / `<del>`, `~~…~~` |
| `RichTextSpoiler` | Spoiler | `<tg-spoiler>`, `\|\|…\|\|` |
| `RichTextDateTime` | Date/time | `<tg-time>`, `tg://time?unix=…` |
| `RichTextTextMention` | Mention of a user by ID | `<a href="tg://user?id=…">` |
| `RichTextSubscript` | Subscript | `<sub>` |
| `RichTextSuperscript` | Superscript | `<sup>` |
| `RichTextMarked` | Marked / highlighted | `<mark>`, `==…==` |
| `RichTextCode` | Inline code | `<code>`, `` `…` `` |
| `RichTextCustomEmoji` | Custom emoji | `<tg-emoji>`, `tg://emoji?id=…` |
| `RichTextMathematicalExpression` | Inline LaTeX | `<tg-math>`, `$…$` |
| `RichTextUrl` | URL | `<a href="https://…">`, `[…](https://…)` |
| `RichTextEmailAddress` | Email address | `<a href="mailto:…">` |
| `RichTextPhoneNumber` | Phone number | `<a href="tel:…">` |
| `RichTextBankCardNumber` | Bank card number (auto-detected) | Plain text `4242 4242 4242 4242` |
| `RichTextMention` | `@username` mention | Plain text `@username` |
| `RichTextHashtag` | Hashtag | Plain text `#hashtag` |
| `RichTextCashtag` | Cashtag | Plain text `$USD` |
| `RichTextBotCommand` | Bot command | Plain text `/command` |
| `RichTextAnchor` | Anchor target | `<a name="…"></a>` |
| `RichTextAnchorLink` | Link to an anchor | `<a href="#…">` |
| `RichTextReference` | Referenced (footnote) text | `<tg-reference name="…">` |
| `RichTextReferenceLink` | Link to referenced text | `<a href="#note-1">` |
| `RichTextButton` | Button inside text (10.3) | `<tg-button>` inside `<p>` |
| `RichTextTonAddress` | TON blockchain address (10.4) | Plain TON address text |

### 5.2. `InputRichBlock*` Field Tables (blocks mode)

```typescript
// Ordered lists: a list is sent as ORDERED when any of its items carries
// `value` or `type`; there is no separate `ordered` flag on the list itself.
interface InputRichBlockListItem {
  blocks: InputRichBlock[];   // item content
  has_checkbox?: boolean;     // task-list item
  is_checked?: boolean;       // checked task-list item
  value?: number;             // explicit number; makes the list ordered
  type?: "a" | "i" | number;  // label type: "a" = letters, "i" = roman, number = decimals
}
interface RichBlockTableCell {
  text?: RichText;            // OMITTED = invisible cell
  is_header?: boolean;
  colspan?: number;
  rowspan?: number;
  align?: "left" | "center" | "right";   // required in blocks mode
  valign?: "top" | "middle" | "bottom";  // required in blocks mode
}
interface InputRichBlockTable {
  cells: RichBlockTableCell[][];  // rows of cells
  is_bordered?: boolean; is_striped?: boolean; is_compact?: boolean;  // 10.3: is_compact
  caption?: RichText;
}
interface InputRichBlockSectionHeading { text: RichText; size: number; }  // size 1–6 = <h1>–<h6>
interface InputRichBlockDetails { summary: RichText; blocks: InputRichBlock[]; is_open?: boolean; }
interface InputRichBlockBlockQuotation { blocks: InputRichBlock[]; credit?: RichText; }
interface InputRichBlockExpandableBlockQuotation { blocks: InputRichBlock[]; credit?: RichText; }  // 10.5: blocks, NOT text
interface InputRichBlockPullQuotation { blocks: InputRichBlock[]; credit?: RichText; }
interface InputRichBlockMap { location: { latitude: number; longitude: number }; zoom?: number; // 0-24, official (InputRichBlockMap, verified 2026-12-02) width?: number; // 0-10000, width+height <= 10000, ratio <= 20 height?: number; caption?: RichBlockCaption; }
interface InputRichBlockCollage { blocks: InputRichBlock[]; caption?: RichBlockCaption; }
interface InputRichBlockSlideshow { blocks: InputRichBlock[]; caption?: RichBlockCaption; }
interface RichBlockCaption { text: RichText; credit?: RichText; }
interface InputRichBlockPreformatted { text: RichText; language?: string; }
interface InputRichBlockParagraph { text: RichText; }
interface InputRichBlockThinking { text: RichText; }  // drafts only
```

### 5.3. Markdown Syntax Catalog

| Syntax | Meaning | Notes |
| :--- | :--- | :--- |
| `**…**`, `__…__` | Bold | — |
| `*…*`, `_…_` | Italic | — |
| `~~…~~` | Strikethrough | — |
| `` `…` `` | Inline code | Language cannot be set on standalone code; use ` ```lang ` blocks |
| `==…==` | Marked / highlighted | — |
| `\|\|…\|\|` | Spoiler | — |
| `[text](https://…)`, `[text](mailto:…)`, `[text](tel:…)`, `[text](tg://user?id=…)` | Links, email, phone, user mention | — |
| `![👍](tg://emoji?id=…)` | Custom emoji | Unicode fallback in brackets |
| `![text](tg://time?unix=…&format=…)` | Date/time | See §8 / `api_reference.md` §8 |
| `#`–`######` | Headings 1–6 | — |
| ` ``` ` / ` ```python ` | Preformatted code block (with language) | — |
| ` ```math ` | Display LaTeX block | — |
| `$…$`, `$$…$$` | Inline / display LaTeX | — |
| `---` | Horizontal divider (`<hr/>`) | — |
| `> …` | Block quotation | — |
| `[^id]` / `[^id]: …` | Footnotes | — |
| `- [ ]`, `- [x]` | Task list (unchecked / checked) | — |
| `-`, `*`, `+` / `1.` | Unordered / ordered list | — |
| `![](url "caption")` | Media: photo / video / audio / voice note / animation / document | Caption in quotes; `.ogg` = voice note, `.gif` = animation |
| GFM tables `| … |` | Native tables | — |

**Inline-HTML escape hatch:** inside Markdown mode you may also use inline HTML for things Markdown cannot express: `<u>`, `<sub>`, `<sup>`, `<a name="…">`, `<aside>`, `<tg-map>`, `<tg-button>`, and other inline tags from §5. Media files can be specified only as separate media blocks, and media blocks support only HTTP and HTTPS URLs.


---

## 6. Button Types & Styling Matrix

> ⚠️ **Disambiguation Notice (Bot API 10.1+):** Official Telegram docs use the umbrella phrase *"In-text buttons"* for all `<tg-button>` tags. Do not confuse this title with layout positioning! Rich Messages support two distinct structural button behaviors:
> 1. **Behavior A: Bottom Action Bar (`<tg-button-row align="center">`)** — Placed at the very bottom of the message as a dedicated action grid (payments, confirmations, status changes). **Rule:** Never append trailing paragraphs, footers, or text below the bottom Action Bar. Do NOT claim `reply_markup` is monochrome: since Bot API 9.4 `InlineKeyboardButton`/`KeyboardButton` take `style="primary" | "success" | "danger"` — see §6.1. Choose the Rich Action Bar when the message itself needs Rich canvas (tables, drawers, etc.); choose styled `reply_markup` when the user wants coloured buttons below a plain message.
> 2. **Behavior B: True Inline Buttons (`<p>...<tg-button>...</tg-button>...</p>`)** — Embedded directly inside running body text as action chips (e.g. tap-to-copy promo codes, contextual callbacks).

Buttons support 4 distinct visual styles and 9 action types. **Button text restriction:** `RichMessageButton.text` may contain only plain text, `RichTextCustomEmoji`, and `RichTextDateTime` entities — no bold, links, or other formatting inside a button.

### Visual Styles (`style`)
- `primary`: Default Telegram accent blue button.
- `success`: Green button for payments, confirmations, and approvals.
- `danger`: Red button for cancellations, deletions, and critical alerts.
- `link`: Borderless inline hyperlink button (**ONLY valid with `type="callback_data"`**).

### Action Types (`type`)
- `url`: Direct link to an HTTPS URL or Telegram deep link (`url="https://..."` or `url="tg://..."`).
- `callback_data`: Sends 1–64 bytes of payload back to the bot (`data="action_key"`).
- `copy_text`: Copies a specific text string directly to the user's clipboard (`text="PROMO2026"`).
- `web_app`: Opens a Telegram Mini App (**1-on-1 private chat only**).
- `login_url`: Telegram OAuth login redirection (attributes `forward-text` and `request-write-access`; HTML attribute is `url`, not `href`). **Not supported for ephemeral messages**, and requires a domain set up via @BotFather.
- `switch_inline_query`: Prompts user to select a chat and inserts inline query.
- `switch_inline_query_current_chat`: Inserts query into the current chat input field.
- `switch_inline_query_chosen_chat`: Prompts chat selection filtered by criteria — attributes: `allow-user-chats`, `allow-bot-chats`, `allow-group-chats`, `allow-channel-chats`.
- `disabled`: Renders a non-interactive, disabled button state (supports `style="primary|danger|..."`).

### 6.1 Coloured buttons WITHOUT Rich Messages — Bot API 9.4 (Feb 9, 2026)

**Correction, Dec 4, 2026:** earlier versions of this skill claimed inline/reply keyboards are monochrome and that colour requires a Rich Message Action Bar. That was wrong. Bot API 9.4 added `style` and `icon_custom_emoji_id` to **both** `InlineKeyboardButton` and `KeyboardButton` (official docs: `core.telegram.org/bots/api#inlinekeyboardbutton` — "`style` | String | *Optional*. Style of the button. Must be one of \"danger\" (red), \"success\" (green) or \"primary\" (blue). If omitted, then an app-specific style is used."). Exactly one field other than `text`, `icon_custom_emoji_id`, and `style` must specify the button type, so `style` works with `callback_data` **and** with `url`.

```json
{
  "text": "کانال‌ها 📺",
  "reply_markup": {
    "inline_keyboard": [
      [
        {"text": "📝 خلاصه tg_ir", "callback_data": "summary:tg_ir", "style": "primary"},
        {"text": "🔗 باز کردن کانال", "url": "https://t.me/tg_ir", "style": "success"}
      ],
      [{"text": "🗑️ حذف کانال", "callback_data": "removechannel:tg_ir", "style": "danger"}],
      [{"text": "➕ اضافه کردن کانال", "callback_data": "addchannel_help", "style": "primary"}]
    ]
  }
}
```

| `style` | Colour | Use for |
| :--- | :--- | :--- |
| `primary` | blue | main / default action |
| `success` | green | positive / confirm action |
| `danger` | red | destructive action |

**Caveats:** `style` renders only on Telegram clients released after Feb 9, 2026; older clients show the button unstyled, so never rely on colour alone — the label must make sense without it. There is no HEX/RGB/CSS colour in the Bot API. `icon_custom_emoji_id` is a separate, independent field; it requires a bot that purchased additional usernames on Fragment, or a Premium bot owner (private/group/supergroup chats only). **Verified live Dec 4, 2026:** KlaussX_bot's `/channels` hub sent a plain `sendMessage` with a styled `inline_keyboard` (`summary` primary, open `success`, remove `danger`) and Telegram accepted it with no 400 — the `style` fields reached the client.

**When to use which:** coloured buttons below a *plain* message → styled `reply_markup` (this section). Coloured buttons at the bottom of a *Rich* message (tables, drawers, LaTeX, carousels) → Rich Action Bar, Behavior A above. Colour alone never forces a Rich Message.

---

## 7. Native Tables, LaTeX, Media & Accordions

### 7.1. Native Tables
Native tables eliminate the need for monospaced ASCII tables. They adapt to device screen width and preserve column alignment:
```html
<table bordered striped compact>
  <caption>24-Hour Spot Prices & Volume</caption>
  <tr>
    <th align="center">Asset</th>
    <th align="center">Price (USD)</th>
    <th align="center">24h Change</th>
  </tr>
  <tr>
    <td>💵 USDT</td>
    <td align="right">1.000</td>
    <td align="center">🟢 +0.02%</td>
  </tr>
  <tr>
    <td>💎 TON</td>
    <td align="right">5.620</td>
    <td align="center">🔴 -1.15%</td>
  </tr>
  <tr>
    <td colspan="2" align="left"><b>Total Volume:</b></td>
    <td align="right"><b>$14.2M</b></td>
  </tr>
</table>
```
- Attributes: `bordered` (outer and inner grid borders), `striped` (alternating row shading), `compact` (reduced cell padding for data density).
- Max 20 columns per table.
- Supports `colspan`, `rowspan`, `align="left|center|right"`, `valign="top|middle|bottom"`.
- In Markdown mode, standard GitHub Flavored Markdown (GFM) tables convert into native Telegram tables.

### 7.2. LaTeX Mathematical Expressions
Telegram natively renders LaTeX equations into vector math:
- **Inline LaTeX:** Use `<tg-math>E = mc^2</tg-math>` or `$E = mc^2$` in Markdown.
- **Display Block LaTeX:** Use `$$...$$` in Markdown:
```markdown
$$
\text{Attention}(Q, K, V) = \operatorname{softmax}\left(\frac{Q K^T}{\sqrt{d_k}} + M\right) V
$$
```
- **Matrices & Greek Letters:** Supports `\begin{bmatrix} ... \end{bmatrix}`, `\frac{a}{b}`, `\sqrt{x}`, `\sum`, `\int`, `\mathbb{R}`, `\mathcal{O}`.
- **RTL Note:** Keep Latin math variables inside `$...$` delimiters to avoid bidirectional character reordering.

### 7.3. Swipeable Carousels & Collages

**Media rules (official):** media files can be specified only as separate media blocks, and media blocks support only HTTP and HTTPS URLs. In blocks mode a collage/slideshow contains media *blocks*, not just `<img>` tags. Video fields include `duration`, `width`, `height`, `thumbnail`, `supports_streaming`, `has_spoiler`; a `.gif` via `<video>` is an animation, a `.ogg` via `<audio>` is a voice note.
Embed touch-swipeable galleries or image mosaics directly in messages:
```html
<tg-slideshow>
  <img src="https://images.unsplash.com/photo-1517336714731-489689fd1ca8?w=800"/>
  <figcaption>Front angle view of aluminum chassis</figcaption>
  <cite>Pro Design Studio</cite>
</tg-slideshow>
```
- `<tg-slideshow>`: Horizontal touch-swipeable carousel with dot pagination.
- `<tg-collage>`: Multi-image automatic grid mosaic.

### 7.4. Collapsible Drawers (`<details>` & `<summary>`)
Drawer accordions prevent chat clutter and keep messages under the 8,000-character safe reading threshold:
```html
<details>
  <summary>🔍 Technical Diagnostic Logs</summary>
  <p>Server response: 200 OK</p>
  <pre>latency_ms: 42, cache_hit: true</pre>
</details>
```
Add the `open` attribute (`<details open>`) if the drawer should be expanded by default.

### 7.5. Embedded Documents & Files (`<tg-document>`)
Bot API 10.3 adds native document embedding directly inside the canvas without creating a separate message:
```html
<figure>
  <tg-document src="https://example.com/quarterly_report.pdf"></tg-document>
  <figcaption>Q3 Audited Financial Statement</figcaption>
</figure>
```
In Markdown mode:
```markdown
![](https://example.com/quarterly_report.pdf "Q3 Audited Financial Statement")
```
Or with existing Telegram file IDs: `tg://document?id=<id>`.

---

## 8. Low-Friction Agent UX & Decision Strategy

Conversational AI agents interacting with Telegram users must minimize typing friction by providing buttons, auto-copy blocks, and rich visual elements instead of demanding text responses.

### 8.1. The Friction Hierarchy
```
Level 0: Reaction (0 Taps)           → Instant acknowledgment (setMessageReaction)
Level 1: In-Text Button (1 Tap)      → Action trigger / binary choice (<tg-button>)
Level 2: Monospace Auto-Copy (1 Tap) → Data extraction via mobile Tap-to-Copy (<code>)
Level 3: Drawer Expansion (1 Tap)    → Progressive disclosure (<details>)
Level 4: Text Reply (Many Taps)      → High friction (only when open input is mandatory)
```

### 8.2. The "Auto-Copy" (Tap-to-Copy) Mobile Standard
On Telegram mobile (Android & iOS), tapping a monospaced element (`<code>...</code>` or `<pre>...</pre>`) **instantly copies its content to the user's clipboard** without needing selection.
- **Rule:** ALWAYS wrap order IDs (`#ORD-902`), transaction hashes (`0x71...`), API keys, coupon voucher codes, tracking numbers, and crypto addresses in `<code>` or `<pre>`.

### 8.3. Button Ergonomics & Touch Targets
- **1 Button per Row:** Use for primary Call-to-Action (CTA) items or long button text (>15 characters).
- **2 Buttons per Row:** Ideal for binary choices (`Approve` / `Reject`, `Yes` / `No`).
- **3 to 4 Buttons per Row:** Only for pagination (`⬅️`, `1/5`, `➡️`) or compact numbers.
- **Max Limits:** Maximum 8 buttons per `<tg-button-row>` (official); no official limit on rows per message — the skill recommends at most 10 rows for readability (see Hard Rule 4).

### 8.4. Plain Reply vs. Rich Canvas Decision Rule
- **Length ≤ 3 lines AND simple conversational text:** Send standard message or reaction.
- **Length > 3 lines OR contains:**
  * Tabular comparisons / Financial receipts / Dashboards
  * Interactive action buttons
  * Multi-section articles with collapsible drawers (`<details>`)
  * Mathematical equations (LaTeX)
  * Live AI reasoning status (`<tg-thinking>`)
  * Media galleries (`<tg-collage>` / `<tg-slideshow>`)
  → **ALWAYS** invoke Telegram Rich Message Canvas (`sendRichMessage` / `sendRichMessageDraft`).

---

## 9. Agent Operating Procedure (Step-by-Step Workflow)

When requested to compose, validate, format, or publish a Telegram Rich Message:

```
[1. Analyze Request] ──> [2. Select Mode & Layout] ──> [3. Enforce Hard Rules]
                                                               │
[5. Deliver or Publish] <── [4. Validate Payload] <────────────┘
```

### Step 1: Detect Content Intent & Select Best Layout
- **Financial Invoice / Billing Receipt:** HTML mode with `<table bordered striped compact>`, discount in `<tg-spoiler>`, action buttons in `<tg-button-row>`. Template: `scripts/templates/invoice_receipt.html`.
- **Live Rates / Market Dashboard:** Compact table, dynamic timestamp `<tg-time>`, buy/sell action buttons. Template: `scripts/templates/rates_dashboard.html`.
- **AI Streaming with Reasoning:** Ephemeral draft via `sendRichMessageDraft` with `<tg-thinking>`, finalized via `sendRichMessage` without thinking tag. Template: `scripts/templates/ai_streaming_draft.html`.
- **Voucher / Promo Coupon Card:** Specification table, pull quote with `<aside><cite>`, clipboard button `copy_text`. Template: `scripts/templates/coupon_card.html`.
- **Long-Form Article / Channel Post:** Markdown mode with hierarchical headings, GFM tables, collapsible drawers `<details>`. Template: `scripts/templates/article_fa.md`.
- **Scientific / Mathematical Paper:** Display equations `$$...$$`, inline formulas `<tg-math>`, and matrices. Template: `scripts/templates/scientific_paper.md`.
- **E-Commerce Showcase:** Product carousel (`<tg-slideshow>`), specification table, and checkout CTA buttons. Template: `scripts/templates/ecommerce_product.html`.

### Step 2: Enforce Hard Constraints
- Enforce single-mode input (`html` OR `markdown`).
- Never use web `<button>` tags — use `<tg-button>` inside `<tg-button-row>`.
- Use boolean HTML table attributes: `<table bordered striped compact>`.
- Never put `<tg-thinking>` in permanent `sendRichMessage` calls.
- Enforce `style="link"` ONLY on `type="callback_data"`.

### Step 3: Handle Right-to-Left (RTL) Languages
- If the content contains Persian, Arabic, Hebrew, or Urdu text, **always specify `"is_rtl": true`**.

### Step 4: Validate Content
- Pre-flight validate using the CLI tool:
  ```bash
  python skills/telegram-skills-bot/scripts/converter.py <file_path> [--draft]
  ```
- Ensure character count is under 32,768 (ideally <8,000 with `<details>` for secondary sections).

### Step 5: Deliver Clean Output or Publish
- Provide clean, copy-pasteable HTML or Markdown code to the user.
- If bot credentials and destination chat are available, execute publishing via `scripts/publish.py`.

---

## 10. Production Code Templates & Worked Examples

### 10.1. Official Invoice & Order Receipt (HTML Mode)
```html
<h1>🧾 Official Invoice #INV-2026-904</h1>
<p>Dear customer, your order has been registered and verified successfully.</p>

<table bordered striped compact>
  <caption>Order Summary & Breakdown</caption>
  <tr>
    <th align="center">#</th>
    <th align="center">Item Description</th>
    <th align="center">Qty</th>
    <th align="center">Amount</th>
  </tr>
  <tr>
    <td align="center">1</td>
    <td>Telegram Premium 12 Months 👑</td>
    <td align="center">1</td>
    <td align="right">$28.99</td>
  </tr>
  <tr>
    <td align="center">2</td>
    <td>Cloud Storage Add-on (100GB)</td>
    <td align="center">1</td>
    <td align="right">$4.50</td>
  </tr>
  <tr>
    <td colspan="3" align="left"><b>Applied Promotion:</b></td>
    <td align="right"><tg-spoiler>-$5.00</tg-spoiler></td>
  </tr>
  <tr>
    <td colspan="3" align="left"><b>Total Charged:</b></td>
    <td align="right"><b>$28.49</b></td>
  </tr>
</table>

<details>
  <summary>ℹ️ Delivery & Activation Instructions</summary>
  <ul>
    <li>The subscription is provisioned automatically to your Telegram ID.</li>
    <li>No phone number or account password is ever required.</li>
    <li>Our 24/7 support desk is available for immediate assistance.</li>
  </ul>
</details>

<hr/>

<tg-button-row align="center">
  <tg-button type="url" style="success" url="https://t.me/Shop_Bot?start=order_904">📦 Track My Order</tg-button>
  <tg-button type="url" style="primary" url="tg://user?id=123456789">💬 Contact Support</tg-button>
</tg-button-row>

<footer>Enterprise Digital Services — Instant Cloud Delivery</footer>
```

---

### 10.2. Live Rates & Cryptocurrency Dashboard (HTML Mode)
```html
<h2>⚡️ Live Market Exchange Rates</h2>
<p>Last synced: <tg-time unix="1796083200" format="wDT">12:00 UTC</tg-time></p>

<table bordered compact striped>
  <caption>24-Hour Spot Prices & Price Action</caption>
  <tr>
    <th align="center">Asset</th>
    <th align="center">Price (USD)</th>
    <th align="center">24h Change</th>
  </tr>
  <tr>
    <td>💵 USDT</td>
    <td align="right">1.000</td>
    <td align="center">🟢 +0.02%</td>
  </tr>
  <tr>
    <td>💎 TON</td>
    <td align="right">5.620</td>
    <td align="center">🔴 -1.15%</td>
  </tr>
  <tr>
    <td>🪙 Bitcoin</td>
    <td align="right">64,280.00</td>
    <td align="center">🟢 +2.40%</td>
  </tr>
</table>

<tg-button-row align="center">
  <tg-button type="url" style="success" url="https://t.me/Exchange_Bot">⚡️ Instant Swap & Trade</tg-button>
</tg-button-row>

<footer>Automated Market Feed — Real-Time Liquidity Pool</footer>
```

---

### 10.3. AI Live Streaming Draft with Reasoning (Python)
```python
import os
from scripts.publish import send_telegram_rich_draft, send_telegram_rich_message

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
USER_ID = 123456789
DRAFT_ID = 48201

# Step 1: Stream ephemeral draft showing live thinking state
send_telegram_rich_draft(
    bot_token=TOKEN,
    chat_id=USER_ID,
    draft_id=DRAFT_ID,
    content="<tg-thinking>Analyzing user prompt and fetching market indices...</tg-thinking>",
    content_type="html",
    can_stop=True,
    keep_on_stop=True
)

# Step 2: Finalize permanent message via sendRichMessage (WITHOUT tg-thinking)
final_html = """
<h1>✨ Market Analysis Complete</h1>
<p>Indices closed positive following macroeconomic announcements.</p>
<table bordered compact striped>
  <tr><th>Index</th><th>Close</th><th>Delta</th></tr>
  <tr><td>S&amp;P 500</td><td>5,750</td><td>+0.8%</td></tr>
</table>
<tg-button-row align="center">
  <tg-button type="copy_text" style="primary" text="INDEX-SUMMARY-2026">📋 Copy Report ID</tg-button>
</tg-button-row>
"""

send_telegram_rich_message(
    bot_token=TOKEN,
    chat_id=USER_ID,
    content=final_html,
    content_type="html"
)
```

---

### 10.4. Promotional Discount Card & Voucher (HTML Mode)
```html
<h2>🎟 Exclusive Coupon: <code>SAVE20NOW</code></h2>
<blockquote>Manage status, discount tier, remaining uses, and redemption criteria</blockquote>

<table bordered compact striped>
  <caption>Coupon Specification & Limits</caption>
  <tr><th align="center">Parameter</th><th align="center">Value</th></tr>
  <tr><td align="center">🎟 Voucher Code</td><td align="center"><code>SAVE20NOW</code></td></tr>
  <tr><td align="center">📊 Status</td><td align="center">🟢 Active &amp; Redeemable</td></tr>
  <tr><td align="center">📉 Discount</td><td align="center"><b>20% OFF</b></td></tr>
  <tr><td align="center">👥 Redemptions</td><td align="center"><b>14</b> / 100 claimed</td></tr>
  <tr><td align="center">⏱ Valid Until</td><td align="center">6 days, 18 hours</td></tr>
</table>

<aside>🔗 <b>Direct Claim Link:</b>
<code>https://t.me/Shop_Bot?start=c_SAVE20NOW</code><cite>Promo Engine</cite></aside>

<tg-button-row align="center">
  <tg-button type="copy_text" style="primary" text="https://t.me/Shop_Bot?start=c_SAVE20NOW">📋 Copy Promo Link</tg-button>
  <tg-button type="callback_data" style="danger" data="revoke_SAVE20NOW">Revoke Coupon</tg-button>
</tg-button-row>

<footer>Tap buttons above to manage coupon allocation.</footer>
```

---

## 11. Execution Toolkit (Zero External Dependencies)

All utility scripts in `scripts/` utilize standard Python libraries (`urllib.request`) and run out-of-the-box on Windows, Linux, and macOS without installing third-party packages.

### A) Validate File Before Sending:
```bash
python skills/telegram-skills-bot/scripts/converter.py skills/telegram-skills-bot/scripts/templates/invoice_receipt.html
python skills/telegram-skills-bot/scripts/converter.py skills/telegram-skills-bot/scripts/templates/ai_streaming_draft.html --draft
```

### B) Send Final Rich Message:
```bash
python skills/telegram-skills-bot/scripts/publish.py -t "BOT_TOKEN" -c "@channel_username" -f skills/telegram-skills-bot/scripts/templates/invoice_receipt.html
```

### C) Stream 30-Second Ephemeral Draft:
```bash
python skills/telegram-skills-bot/scripts/publish.py -t "BOT_TOKEN" -c "123456789" -f skills/telegram-skills-bot/scripts/templates/ai_streaming_draft.html --draft --draft-id 101
```

### D) Edit an Existing Message:
```bash
python skills/telegram-skills-bot/scripts/publish.py -t "BOT_TOKEN" -c "123456789" -f skills/telegram-skills-bot/scripts/templates/rates_dashboard.html --edit 98765
```

### E) Send Zero-Friction Reaction (Instant Acknowledgment):
```bash
python skills/telegram-skills-bot/scripts/publish.py -t "BOT_TOKEN" -c "123456789" -m 98765 --react "👍"
```

### F) Bot Settings (Bot API 10.5):
```bash
# Read the bot's current settings (getMe → BotFullInfo)
python skills/telegram-skills-bot/scripts/publish.py -t "BOT_TOKEN" --get-me
# Change settings from code — e.g. receive callbacks via inline_message_id when inaccessible
python skills/telegram-skills-bot/scripts/publish.py -t "BOT_TOKEN" --settings '{"callback_query_mode": "auto"}'
```

---

## 12. Bot Backend Hosting & Serverless Companion

Telegram Rich Messages generate standard `InputRichMessage` payloads that are independent of your hosting runtime. They can be dispatched from any backend architecture:
- Python scripts or scheduled CI/CD pipelines
- Webhook servers running on Express, FastAPI, or Django
- Serverless event handlers

> **Companion Skill Notice:**  
> For deploying bot backends and webhook handlers directly onto Telegram infrastructure without a VPS, see the companion skill `telegram-serverless`.

---

## 13. Local References & Deep Documentation

For in-depth protocol details, client troubleshooting, API catalogs, and decision guides:
- **[Official Telegram Documentation](references/official/README.md):** Complete local mirror of Telegram Bot API 10.1–10.5 official documentation, types, methods, and changelogs.
- **[Decision Matrix & Agent UX](references/decision_matrix.md):** The Friction Hierarchy (Levels 0–4), Mobile Tap-to-Copy, Button ergonomics, Plain text vs Rich Message decision rule.
- **[Technical API Reference](references/api_reference.md):** Exhaustive specification of all 26+ HTML tags, TypeScript interfaces, and method signatures.
- **[Troubleshooting & Client Quirks](references/troubleshooting.md):** Solutions for silent truncation, Rate Limit (429) backoffs, and client fallback behavior.
- **Interactive Live Demo Bot:** Test live rendering on device with **[@RichTextDemoBot](https://t.me/richtextdemobot)**.
