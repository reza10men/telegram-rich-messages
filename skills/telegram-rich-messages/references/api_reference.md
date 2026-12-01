# Telegram Bot API 10.1–10.5 Rich Messages — Technical API Reference

> Authoritative technical specification, method signatures, data structures, and HTML/Markdown tag catalog for Telegram Rich Messages (Bot API 10.1, 10.2, 10.3, 10.4, and 10.5).  
> Mirror of official Telegram documentation from https://core.telegram.org/bots/api/rich-messages.md.

---

## 1. Architectural Overview: Legacy vs. Rich Messages

| Feature | Legacy Messages (Bot API <10.1) | Rich Messages (Bot API 10.1–10.5) |
| :--- | :--- | :--- |
| **Max Character Limit** | 4,096 UTF-8 characters | **32,768 UTF-8 characters (8x increase)** |
| **Data Tables** | Not supported (simulated with mono `code`) | **Native tables with borders (`bordered`), stripes (`striped`), compact density (`compact`), cell merging (`colspan`/`rowspan`), and cell alignment** |
| **Collapsible Drawers** | Not supported | **Native `<details>` & `<summary>` accordions toggled interactively inside chat** |
| **Button Placement** | Bottom only (Inline Keyboard) | **In-text interactive buttons within `<p>` paragraphs and dedicated rows (`<tg-button-row>`)** |
| **Inline Media** | Single photo/video or separate album | **Native collage grid (`<tg-collage>`), swipeable carousel (`<tg-slideshow>`), and documents (`<tg-document>`)** |
| **Interactive Checklists** | Manual text editing or static emojis | **Native checkboxes (`<input type="checkbox">` or `- [x]`)** |
| **Live AI Streaming** | Repeated `editMessageText` (high rate-limit risk) | **Native ephemeral draft streaming via `sendRichMessageDraft` with `<tg-thinking>`** |
| **Right-to-Left (RTL)** | Relies on first strong character or client locale | **Native parameter `"is_rtl": true` for Persian, Arabic, Hebrew, and Urdu** |
| **Mathematical Formulas** | Plain unicode | **Native LaTeX expressions inline (`<tg-math>`, `$...$`) and display block (`<tg-math-block>`, `$$...$$`)** |
| **General Files** | Separate document message | **Embedded documents inside the canvas via `<tg-document>` and `tg://document?id=`** |

---

## 2. Hard Limits & Operational Constraints

1. **Max Characters:** Hard limit of **32,768 UTF-8 characters** per message (including custom emoji text and formula source code).
2. **Safe Production Threshold:** **<8,000 UTF-8 characters**. Desktop and older mobile clients can suffer from silent truncation when messages contain large tables exceeding ~8,000 characters. Secondary sections should be wrapped in `<details>`.
3. **Max Structural Blocks:** At most **500 blocks** per Rich Message (counting nested elements, table rows, list items, quotes, and accordions).
4. **Max Nesting Depth:** At most **16 levels** of structural hierarchy.
5. **Max Media Attachments:** At most **50 media items** (photos, videos, audio, documents) per message.
6. **Max Table Columns:** At most **20 columns** per table.
7. **Map Dimensions (`<tg-map>`):** `width + height <= 10,000` and aspect ratio (`width / height` or `height / width`) `<= 20`.
8. **Callback Data Size:** 1 to 64 bytes UTF-8.

---

## 3. Strict Prohibitions & Protocol Rules (What CANNOT Be Done)

1. **Never Combine Input Modes in `InputRichMessage`:** Must contain **exactly one** of `html`, `markdown`, or `blocks`. Providing more than one returns an HTTP 400 Bad Request error.
2. **No Multipart/URL Uploads in Drafts and Edits:** In `sendRichMessageDraft` and `editMessageText`, you cannot upload new binary files via `multipart/form-data` or external URLs. You must reference existing Telegram file IDs (`tg://photo?id=...`, `tg://document?id=...`).
3. **`<tg-thinking>` Strictly Prohibited in Final Messages:** The animated AI reasoning block `<tg-thinking>` is valid **strictly and only** in `sendRichMessageDraft`. Placing it in `sendRichMessage` triggers immediate API rejection.
4. **Markdown Does Not Parse in HTML Block Tags:** Markdown syntax (`**bold**`, `## Heading`) is NOT parsed inside HTML block tags, with exactly **three exceptions**: `<details>`, `<tg-collage>`, and `<tg-slideshow>`.
5. **`style="link"` Only Allowed on `callback_data`:** The borderless text link style (`style="link"`) is valid **strictly for `type="callback_data"`**. It is forbidden on `url` or `web_app` buttons.
6. **`web_app` Buttons Limited to Private Chats:** `type="web_app"` buttons function **only in 1-on-1 private chats** between user and bot. They fail in groups, channels, and business accounts.
7. **Draft Ephemeral Lifetime (30 Seconds):** Drafts sent via `sendRichMessageDraft` auto-expire after 30 seconds. Permanent messages must be finalized with `sendRichMessage`.
8. **Never Use Web `<button>`:** Use `<tg-button>` inside `<tg-button-row>` or `<p>`.
9. **Strict Named HTML Entities:** Telegram supports ONLY numerical entities (`&#...;`) and 13 specific named entities: `&lt;`, `&gt;`, `&amp;`, `&quot;`, `&apos;`, `&nbsp;`, `&hellip;`, `&mdash;`, `&ndash;`, `&lsquo;`, `&rsquo;`, `&ldquo;`, `&rdquo;`. Other named entities (like `&copy;` or `&trade;`) cause parsing failures.

---

## 4. API Methods Specification

### 4.1. `sendRichMessage`
Sends a permanent, persistent Rich Message to a chat, supergroup, or channel.

| Parameter | Type | Required | Description |
| :--- | :--- | :---: | :--- |
| `chat_id` | Integer \| String | Yes | Target chat ID or `@channel_username` |
| `rich_message` | `InputRichMessage` | Yes | The Rich Message structure object |
| `business_connection_id` | String | No | Business connection ID when acting on behalf of a business account |
| `message_thread_id` | Integer | No | Topic ID in forum supergroups or private chats with topics |
| `direct_messages_topic_id` | Integer | No | Direct message topic identifier in channel DM directories |
| `ephemeral_message_parameters` | `EphemeralMessageParameters` | No | Parameters for ephemeral responses (Added in Bot API 10.3) |
| `message_effect_id` | String | No | Unique identifier of the message effect (private chats only) |
| `suggested_post_parameters` | `SuggestedPostParameters` | No | Parameters for suggested posts to channel DM topics |
| `disable_notification` | Boolean | No | Sends silently without user notification alert |
| `protect_content` | Boolean | No | Prohibits forwarding, saving, and taking screenshots |
| `allow_paid_broadcast` | Boolean | No | Bypasses broadcast limits with Telegram Stars (0.1 Stars/message) |

---

### 4.2. `sendRichMessageDraft`
Streams an ephemeral, dynamic preview (30s lifetime) with smooth animated transitions.

| Parameter | Type | Required | Description |
| :--- | :--- | :---: | :--- |
| `chat_id` | Integer | Yes | Unique numeric ID of the user's private chat |
| `draft_id` | Integer | Yes | Non-zero unique numeric draft identifier (same ID smoothly updates) |
| `rich_message` | `InputRichMessage` | Yes | Partial draft content (may include `<tg-thinking>`) |
| `message_thread_id` | Integer | No | Topic ID in private chats with forum mode |
| `can_stop` | Boolean | No | Displays a native "Stop Generation" button to the user |
| `keep_on_stop` | Boolean | No | Keeps the draft on screen if the user clicks Stop |

**Stop Generation Webhook Update:**  
When the user clicks the Stop button, Telegram delivers an `Update` containing `stopped_message_generation` with `chat`, `draft_id`, and `message_thread_id`.

---

### 4.3. `editMessageText`
Updates an existing text or Rich Message into a new Rich Message.

```json
{
  "chat_id": 123456789,
  "message_id": 98765,
  "rich_message": {
    "html": "<h1>Updated Title</h1><p>Content updated successfully.</p>",
    "is_rtl": false
  }
}
```

---

### 4.4. `sendWidget` — Bot API 10.4 (BLOCKED FOR GENERAL BOTS SINCE NOV 13, 2026)
Sends an HTML widget inside a message. HTML max 32,768 bytes raw / 4,096 bytes after zlib-9, sandboxed, no network. `chat_data` per message, `public_data` shared. Related: `sendSharedWidget`, `answerWidgetQuery`, `editMessageWidgetData`, `editSharedWidgetData`. Production: private chats only, protected content. **Do not use in production for general bots — Telegram returns `400 INPUT_MEDIA_WIDGET_NOT_ALLOWED` since Nov 13, 2026; 10.5 did not restore it.**

### 4.5. `setMySettings` / `getMe` → `BotFullInfo` — Bot API 10.5
`setMySettings` changes bot settings from code (inline mode, privacy, groups, topics, `callback_query_mode: default | auto | inline`). `getMe` now returns `BotFullInfo`, not `User`; getMe-only fields were removed from `User`. With `callback_query_mode: auto | inline`, a `CallbackQuery` from a `<tg-button>` may carry `inline_message_id` instead of `message`.

## 5. `InputRichMessage` & `EphemeralMessageParameters`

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

interface EphemeralMessageParameters {
  // Bot API 10.4: receiver_user_id is now OPTIONAL.
  // A callback-only ephemeral reply needs only callback_query_id,
  // and chat_id on the send method is optional in that case.
  receiver_user_id?: number;
  callback_query_id?: string;
  replace_callback_query_message?: boolean;
}

// Bot API 10.4 — quoting rich messages
interface ReplyParameters {
  quote_rich_texts?: RichText[]; // quote part of a RichMessage
}

// Bot API 10.5 — expandable block quotations (BREAKING)
// RichBlockExpandableBlockQuotation / InputRichBlockExpandableBlockQuotation:
//   text: string  // REMOVED in 10.5
//   blocks: InputRichBlock[]  // use this instead
```

---

## 6. Complete Official HTML Tag Catalog (Bot API 10.1–10.3+)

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
| `<ul>`, `<ol>` | Unordered / Ordered lists | `<ol start="N" type="a\|i" reversed>`, `<li value="N">` |
| `<input type="checkbox">` | Interactive checklist box | `checked` (or `- [x]` / `- [ ]` in Markdown) |
| `<blockquote>` | Blockquote container | `expandable` (Added in 10.3; in `blocks` mode since 10.5 use `blocks`, not `text`) |
| `<aside>` | Magazine-style prominent pull quote | Works with `<cite>` |
| `<cite>` | Author, photographer, or citation source | None |
| `<tg-button-row>` | Horizontal flex container for in-text buttons (1-8 buttons) | `align="left\|center\|right"` |
| `<tg-button>` | In-text interactive button (in `<tg-button-row>` or `<p>`) | `type`, `style="primary\|success\|danger\|link"`, `url`, `data`, `text` |
| `<tg-collage>` | Multi-media mosaic grid | Works with `<figcaption>` and `<cite>` |
| `<tg-slideshow>` | Touch-swipeable carousel slideshow | Works with `<figcaption>` and `<cite>` |
| `<tg-document>` | Embedded file/document block (Added in 10.3) | `src="https://..."` or `src="tg://document?id=..."` |
| `<tg-map>` | Native interactive map preview | `lat`, `long`, `zoom="0-24"`, `width`, `height` (self-closing) |
| `<tg-math>` | Inline LaTeX mathematical equation | None (or `$formula$` in Markdown) |
| `<tg-math-block>` | Display block LaTeX equation in HTML mode | None (or `$$...$$` in Markdown) |
| `<tg-time>` | Adaptive locale-aware time formatter | `unix="1710000000"`, `format="wDT"` (regex: `r\|w?[dD]?[tT]?`) |
| `<tg-emoji>` | Custom Telegram Premium animated emoji | `emoji-id="5368324170671202286"` |
| `<tg-thinking>` | Animated AI reasoning state (**Drafts only**) | None |
| `<tg-spoiler>` | Concealed tap-to-reveal content | None (or `\|\|text\|\|` in Markdown) |
| `<tg-reference>` | Footnote or anchor destination | `name="note-1"` |
| `<a>` | Hyperlink, anchor jump, mention, or action | `href`, `name` |
| `<img>`, `<video>`, `<audio>` | Media elements | `src`, `tg-spoiler` |
| `<figure>`, `<figcaption>` | Media container with caption | None |

---

## 7. Button Matrix & Specifications

```html
<p>
  Inline button in text:
  <tg-button type="url" style="primary" url="https://t.me">Visit</tg-button>
</p>

<tg-button-row align="center">
  <tg-button type="url" style="success" url="https://example.com/checkout">💳 Buy Now</tg-button>
  <tg-button type="copy_text" style="primary" text="SAVE20">📋 Copy Coupon</tg-button>
  <tg-button type="callback_data" style="danger" data="cancel_order">❌ Cancel</tg-button>
  <tg-button type="disabled" style="primary">Sold Out</tg-button>
</tg-button-row>
```

- **Row Alignment:** `align="left"`, `align="center"`, `align="right"`.
- **Button Limits:** Max 8 buttons per `<tg-button-row>`, max 10 rows per message.
- **Button Styles:**
  - `primary`: Telegram accent blue.
  - `success`: Positive action green.
  - `danger`: Alert/destructive red.
  - `link`: Borderless text hyperlink (**ONLY with `type="callback_data"`**).
- **Nested Entities in Buttons:** Buttons can contain `<tg-emoji>` and `<tg-time>`.

---

## 8. Date-Time Formatting Reference (`<tg-time>`)

Format strings strictly follow `^r$|^w?[dD]?[tT]?$`:
- `r`: Relative ("2 hours ago", "in 5 minutes")
- `w`: Day of the week localized ("Monday", "دوشنبه")
- `d`: Short date ("17.03.26")
- `D`: Long date ("March 17, 2026")
- `t`: Short time ("22:45")
- `T`: Long time with seconds ("22:45:00")

Example: `<tg-time unix="1727827200" format="wDT">Oct 1, 2026, 12:00</tg-time>`

---

## 9. Interactive Demo Bot
Telegram provides a live interactive bot to test rich message rendering:
👉 **[@RichTextDemoBot](https://t.me/richtextdemobot)**
