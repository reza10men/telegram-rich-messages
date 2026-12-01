---
name: telegram-rich-messages
description: Authoritative engine, validator, and formatter for Telegram Rich Messages (Bot API 10.1-10.5), native canvas mini-documents, articles, native GFM data tables, LaTeX expressions, interactive button grids, collapsible drawers, swipeable carousels, live AI streaming, and HTML widgets (10.4, currently blocked for general bots).
platforms: [windows, linux, macos]
metadata:
  openclaw:
    requires:
      plugins: ["telegram"]
  hermes:
    tags: [telegram, rich-message, formatting, markdown, latex, gfm, articles, native-tables, ai-streaming, bot-api, widgets]
---

# Telegram Rich Messages & Articles Engine (Bot API 10.1–10.5)

> **Official Telegram Bot API:** 10.1+ (with incremental enhancements in 10.2, 10.3, 10.4 — Nov 9, 2026 — and 10.5 — Nov 22, 2026, current as of Dec 1, 2026)
> **Skill Purpose:** Authoritative engineering specification, validation rules, formatting patterns, API method signatures, and production toolkits for rendering native canvas mini-documents, articles, data tables, LaTeX formulas, interactive button rows, collapsible drawers, swipeable carousels, and live AI streaming within Telegram chats.
> **Compatibility:** Claude Code, OpenClaw (`openclaw skill install telegram-rich-messages`), Hermes Agent, and Cursor.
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
3. **Safe Character Threshold (<8,000 Chars):**  
   While Telegram's hard limit is 32,768 UTF-8 characters, desktop and legacy clients suffer from silent truncation when messages contain large tables exceeding ~8,000 characters. For long articles, wrap supplementary sections inside `<details><summary>...</summary>...</details>`.
4. **Button Tags & Grids:**  
   NEVER use standard HTML `<button>`. ALWAYS use `<tg-button>` enclosed in `<tg-button-row align="left|center|right">`. Maximum **8 buttons per row**, maximum **10 rows per message**.
5. **Button Style Constraints:**  
   `style="link"` (borderless text hyperlink) is valid **strictly and only** for `type="callback_data"`. It is forbidden on `url` or `web_app` buttons.
6. **Web App Button Scope:**  
   `type="web_app"` buttons inside Rich Messages function **only in 1-on-1 private chats** between user and bot. They are disabled in channels, groups, and business accounts.
7. **Ephemeral Draft Expiration (30s Lifetime):**  
   Drafts sent via `sendRichMessageDraft` are ephemeral and expire in 30 seconds. Upon streaming completion, always call `sendRichMessage` to persist the final message.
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
Publishes a permanent Rich Message to a chat, group, or channel.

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
- `chat_id` (Integer | String, Required): Target chat ID or `@channel_username`.
- `rich_message` (`InputRichMessage`, Required): The Rich Message payload.
- `business_connection_id` (String, Optional): Business connection identifier.
- `message_thread_id` (Integer, Optional): Topic ID in supergroups.
- `direct_messages_topic_id` (Integer, Optional): DM topic identifier.
- `ephemeral_message_parameters` (`EphemeralMessageParameters`, Optional): Private ephemeral view for `receiver_user_id`, or overlay replacement via `replace_callback_query_message: true`.
- `message_effect_id` (String, Optional): Visual animated message effect ID (private chats only).
- `disable_notification` (Boolean, Optional): Sends silently without alert sound.
- `protect_content` (Boolean, Optional): Prevents forwarding, saving, and screenshots.
- `allow_paid_broadcast` (Boolean, Optional): Bypasses broadcast limits using Telegram Stars (0.1 Stars/msg).

---

### 3.2. `sendRichMessageDraft` (Live AI Streaming Preview)
Streams dynamic output with real-time animated updates and 30-second ephemeral lifetime.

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
- `draft_id` (Integer, Required): Non-zero unique numeric draft ID (same ID provides smooth animation across incremental chunk updates).
- `rich_message` (`InputRichMessage`, Required): Partial draft payload (may include `<tg-thinking>`).
- `can_stop` (Boolean, Optional): Displays a native Stop Generation button.
- `keep_on_stop` (Boolean, Optional): Preserves the draft on screen if user clicks Stop.

**Webhook Event on Stop Generation:**  
When the user clicks the native Stop button, Telegram delivers an update containing `stopped_message_generation` with `chat`, `draft_id`, and `message_thread_id`.

---

### 3.3. `editMessageText` (Rich Message Update)
Transforms a legacy text message or an existing Rich Message into an updated Rich Message:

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

**⚠️ Production status (verified Dec 1, 2026):** In the official 10.4 changelog widgets were production-only in private chats with protected content. On Nov 13, 2026 Telegram blocked general bots from sending them even in private chats — `400 Bad Request: INPUT_MEDIA_WIDGET_NOT_ALLOWED` (confirmed by Bot API contributor levlam: "currently, general bots aren't allowed to use widgets even in private chats"). Bot API 10.5 (Nov 22) did **not** restore them, and no restoration date has been announced. Old widgets already delivered still render; only *new* sends are blocked. Verified live with KlaussX_bot on Dec 1, 2026, including a minimal `<h3>hi</h3>` payload. Build widget HTML now for test-server use and future re-enablement only; always ship a Rich Message fallback first. See `scripts/converter.py --widget` for size validation.

### 3.5. Bot API 10.5 — `setMySettings`, `BotFullInfo`, and Callback-Query Mode (Nov 22, 2026)

- **`setMySettings`:** Change bot settings from code instead of @BotFather — inline mode (`supports_inline_queries`, `inline_query_placeholder`, `needs_inline_query_location`, `inline_feedback_share_denominator`), privacy / groups (`can_join_groups`, `can_read_all_group_messages`), business / guest / join-request queries, bot-to-bot communication, and private-chat topics (`has_topics_enabled`, `allows_users_to_create_topics`, `has_topic_sidebar`). All parameters optional; returns `True`.
- **`BotFullInfo` (BREAKING):** `getMe` now returns `BotFullInfo`, not `User`. The getMe-only fields (`can_join_groups`, `can_read_all_group_messages`, `supports_inline_queries`, …) were removed from `User`. New fields: `active_usernames`, `inline_query_placeholder`, `needs_inline_query_location`, `has_topic_sidebar`. Code that types `getMe` as `User` or reads those fields from other `User` objects will break.
- **`callback_query_mode` (`default` | `auto` | `inline`):** With `auto` / `inline`, callback queries from `<tg-button>` buttons in messages the bot sent may arrive with `inline_message_id` instead of `message` in `CallbackQuery`. Handlers must accept a missing `message`.
- **Bot invite links:** Owners can invite up to 10 users at once via `https://t.me/botinvite/<bot_username>`; `WriteAccessAllowed` gained `inviter`.

### 3.6. Other 10.4 Additions Relevant to Rich Messages

- **Quote rich messages:** `TextQuote.rich_texts` and `ReplyParameters.quote_rich_texts` — quote a part of a Rich Message.
- **Ephemeral callback-only replies:** See Hard Rule 13 — `ephemeral_message_parameters: {"callback_query_id": "<id>"}` alone, no `chat_id` / `receiver_user_id` needed (except channel direct-message chats).
- **New entity types:** `RichTextTonAddress` / `MessageEntity` type `ton_address` (TON blockchain address) and `ton_wallet_card` on `ChatFullInfo`, plus `MessageEntity` type `bank_card_number`. These are auto-detected entities — do not wrap them in extra markup; keep them as plain text so detection works, or set `skip_entity_detection: true` to suppress it.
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
- `media`: Array of attached media objects (`tg://photo?id=...`).
- `is_rtl`: Boolean flag to enforce full Right-to-Left document layout.
- `skip_entity_detection`: If `true`, disables auto-linking of phone numbers, IBANs, and URLs.

---

## 5. Complete 26+ Native HTML Tag & Attribute Catalog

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
| `<li>` | List item | `value="N"` |
| `<input type="checkbox">` | Interactive checklist box | `checked` (or `- [x]` / `- [ ]` in Markdown) |
| `<blockquote>` | Blockquote container | `expandable` (for collapsed toggle; in `blocks` mode since 10.5 use `blocks`, not `text`, inside `RichBlockExpandableBlockQuotation`) |
| `<aside>` | Magazine-style prominent pull quote | Works with `<cite>` |
| `<cite>` | Author, photographer, or citation source | None |
| `<tg-button-row>` | Horizontal flex container for in-text buttons | `align="left\|center\|right"` |
| `<tg-button>` | In-text interactive button (in `<tg-button-row>` or `<p>`) | `type`, `style="primary\|success\|danger\|link"`, `url`, `data`, `text` |
| `<tg-collage>` | Multi-media mosaic grid | Works with `<figcaption>` and `<cite>` |
| `<tg-slideshow>` | Touch-swipeable carousel slideshow | Works with `<figcaption>` and `<cite>` |
| `<tg-document>` | Embedded file/document block (Added in Bot API 10.3) | `src` (HTTPS or `tg://document?id=...`) |
| `<tg-map>` | Native interactive map preview | `lat`, `long`, `zoom="0-24"`, `width`, `height` (self-closing) |
| `<tg-math>` | Inline LaTeX mathematical equation | None (or `$formula$` in Markdown) |
| `<tg-math-block>` | Display block LaTeX equation in HTML mode | None (or `$$...$$` in Markdown) |
| `<tg-time>` | Adaptive locale-aware time formatter | `unix="1710000000"`, `format="wDT"` (regex: `r\|w?[dD]?[tT]?`) |
| `<tg-emoji>` | Custom Telegram Premium animated emoji | `emoji-id="5368324170671202286"` |
| `<tg-thinking>` | Animated AI reasoning state (**Drafts only**) | None |
| `<tg-spoiler>` | Concealed tap-to-reveal content | None (or `\|\|text\|\|` in Markdown) |
| `<tg-reference>` | Footnote or anchor destination | `name="note-1"` |
| `<a>` | Hyperlink, anchor jump, mention, or action | `href`, `name` |
| `<img>`, `<video>`, `<audio>` | Media blocks | `src`, `tg-spoiler` |
| `<figure>`, `<figcaption>` | Media container with caption and credit | None |

---

## 6. Button Types & Styling Matrix

> ⚠️ **Disambiguation Notice (Bot API 10.1+):** Official Telegram docs use the umbrella phrase *"In-text buttons"* for all `<tg-button>` tags. Do not confuse this title with layout positioning! Rich Messages support two distinct structural button behaviors:
> 1. **Behavior A: Bottom Action Bar (`<tg-button-row align="center">`)** — Placed at the very bottom of the message as a dedicated action grid (payments, confirmations, status changes). **Rule:** Never append trailing paragraphs, footers, or text below the bottom Action Bar. Never fall back to monochromatic legacy `reply_markup` when styled buttons are requested.
> 2. **Behavior B: True Inline Buttons (`<p>...<tg-button>...</tg-button>...</p>`)** — Embedded directly inside running body text as action chips (e.g. tap-to-copy promo codes, contextual callbacks).

Buttons support 4 distinct visual styles and 9 action types:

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
- `login_url`: Telegram OAuth login redirection (supports `forward-text` and `request-write-access`).
- `switch_inline_query`: Prompts user to select a chat and inserts inline query.
- `switch_inline_query_current_chat`: Inserts query into the current chat input field.
- `switch_inline_query_chosen_chat`: Prompts chat selection filtered by criteria (`allow-user-chats`, `allow-group-chats`, etc.).
- `disabled`: Renders a non-interactive, disabled button state (supports `style="primary|danger|..."`).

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
- **Max Limits:** Maximum 8 buttons per `<tg-button-row>`, maximum 10 rows per message.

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
  python skills/telegram-rich-messages/scripts/converter.py <file_path> [--draft]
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
  <tg-button type="url" style="primary" url="tg://user?id=1617904234">💬 Contact Support</tg-button>
</tg-button-row>

<footer>Enterprise Digital Services — Instant Cloud Delivery</footer>
```

---

### 10.2. Live Rates & Cryptocurrency Dashboard (HTML Mode)
```html
<h2>⚡️ Live Market Exchange Rates</h2>
<p>Last synced: <tg-time unix="1727827200" format="wDT">12:00 UTC</tg-time></p>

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
python skills/telegram-rich-messages/scripts/converter.py skills/telegram-rich-messages/scripts/templates/invoice_receipt.html
python skills/telegram-rich-messages/scripts/converter.py skills/telegram-rich-messages/scripts/templates/ai_streaming_draft.html --draft
```

### B) Send Final Rich Message:
```bash
python skills/telegram-rich-messages/scripts/publish.py -t "BOT_TOKEN" -c "@channel_username" -f skills/telegram-rich-messages/scripts/templates/invoice_receipt.html
```

### C) Stream 30-Second Ephemeral Draft:
```bash
python skills/telegram-rich-messages/scripts/publish.py -t "BOT_TOKEN" -c "123456789" -f skills/telegram-rich-messages/scripts/templates/ai_streaming_draft.html --draft --draft-id 101
```

### D) Edit an Existing Message:
```bash
python skills/telegram-rich-messages/scripts/publish.py -t "BOT_TOKEN" -c "123456789" -f skills/telegram-rich-messages/scripts/templates/rates_dashboard.html --edit 98765
```

### E) Send Zero-Friction Reaction (Instant Acknowledgment):
```bash
python skills/telegram-rich-messages/scripts/publish.py -t "BOT_TOKEN" -c "123456789" -m 98765 --react "👍"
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
