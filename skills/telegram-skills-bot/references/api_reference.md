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
2. **Safe Production Threshold (UNOFFICIAL HEURISTIC):** **<8,000 UTF-8 characters**. Desktop and older mobile clients can suffer from silent truncation when messages contain large tables exceeding ~8,000 characters. Secondary sections should be wrapped in `<details>`. This 8,000 figure is this skill's own heuristic, not an official Telegram limit.
3. **Max Structural Blocks:** At most **500 blocks** per Rich Message (counting nested elements, table rows, list items, quotes, and accordions).
4. **Max Nesting Depth:** At most **16 levels** of structural hierarchy.
5. **Max Media Attachments:** At most **50 media items** (photos, videos, audio, documents) per message.
6. **Max Table Columns:** At most **20 columns** per table.
7. **Map Dimensions (`<tg-map>`):** `width + height <= 10,000` and aspect ratio (`width / height` or `height / width`) `<= 20`.
8. **Callback Data Size:** 1 to 64 bytes UTF-8.
9. **Widget Caption:** Max 1,024 characters. **Widget Data:** `chat_data` / `public_data` 0–1,024 bytes each; widget query 1–64 bytes, at most 5 queries per 5 seconds per user.
10. **Quote Limits:** `quote` / `quote_rich_texts` total ≤1,024 characters, at most 32 quoted texts.
11. **Edit Text Length:** `editMessageText` / `editEphemeralMessageText` `text` is 1–4,096 characters.
12. **Edit Rate:** ~1 edit per second per chat (same order as the ~1 message/second per-chat guideline; short bursts are tolerated, then 429s start. Flood limits are not raised in the test environment — they can be stricter there).
13. **Paid Broadcast:** `allow_paid_broadcast` raises the broadcast ceiling to 1,000 messages/second; only successfully delivered messages are charged.

---

## 3. Strict Prohibitions & Protocol Rules (What CANNOT Be Done)

1. **Never Combine Input Modes in `InputRichMessage`:** Must contain **exactly one** of `html`, `markdown`, or `blocks`. Providing more than one returns an HTTP 400 Bad Request error.
2. **No Multipart/URL Uploads in Drafts and Inline Edits:** In `sendRichMessageDraft` you cannot upload new binary files via `multipart/form-data` or external URLs. For `editMessageText` the ban applies only **when an inline message is edited** — ordinary (chat) edits are not subject to it as a blanket rule. Otherwise reference existing Telegram file IDs (`tg://photo?id=...`, `tg://document?id=...`).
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
| `chat_id` | Integer \| String | Conditionally | Target chat ID or `@channel_username`. Required *unless* the message is sent as an ephemeral reply to a callback query (Bot API 10.4) |
| `rich_message` | `InputRichMessage` | Yes | The Rich Message structure object |
| `business_connection_id` | String | No | Business connection ID. A bot can send rich messages on behalf of a business account only if the corresponding user can send rich messages |
| `message_thread_id` | Integer | No | Topic ID — only for forum supergroups and private chats of bots with forum topic mode enabled |
| `direct_messages_topic_id` | Integer | No | Direct message topic identifier. **Required if the message is sent to a direct messages chat** |
| `ephemeral_message_parameters` | `EphemeralMessageParameters` | No | Parameters for ephemeral responses (Added in Bot API 10.3; callback-only form added in 10.4 — see §5) |
| `reply_parameters` | `ReplyParameters` | No | Description of the message to reply to; `quote_rich_texts` max 32 texts, total ≤1,024 chars (see §4.7) |
| `reply_markup` | InlineKeyboardMarkup \| ReplyKeyboardMarkup \| ReplyKeyboardRemove \| ForceReply | No | Additional interface options |
| `message_effect_id` | String | No | Unique identifier of the message effect (private chats only) |
| `suggested_post_parameters` | `SuggestedPostParameters` | No | Parameters for suggested posts to channel DM topics. If sent as a reply to another suggested post, that post is automatically declined |
| `disable_notification` | Boolean | No | Sends silently without user notification alert |
| `protect_content` | Boolean | No | Prohibits forwarding, saving, and screenshots |
| `allow_paid_broadcast` | Boolean | No | Up to 1,000 messages/second, ignoring broadcast limits, for 0.1 Telegram Stars per delivered message; must be enabled in @BotFather |

Returns the sent `Message` on success. If the message contains a block with a media element, the bot must have the right to send that media to the chat.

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

Returns `True` on success (not a `Message`). Direct upload of new files / upload by URL is not supported. `keep_on_stop` keeps the draft only briefly — it still disappears after a short time or if the bot sends a message; send it as a new message to preserve it fully. Drafts expire in ~30 seconds and are cleared when the permanent message is sent with `sendRichMessage`. An empty draft, or one containing only `<tg-thinking>`, renders an animated placeholder. Same non-zero `draft_id` = animated updates; a different ID replaces the draft without animation.

**Stop Generation Webhook Update:**  
When the user clicks the Stop button, Telegram delivers an `Update` containing `stopped_message_generation` with `chat`, `draft_id`, and `message_thread_id`. Cancel the generation loop on receiving it.

---

### 4.3. `editMessageText`
Updates an existing text or Rich Message into a new Rich Message. Returns the edited `Message`, or `True` if an inline message was edited.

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

| Parameter | Type | Required | Description |
| :--- | :--- | :---: | :--- |
| `business_connection_id` | String | No | Business connection identifier |
| `chat_id` | Integer \| String | Conditionally | Required if `inline_message_id` is not specified |
| `message_id` | Integer | Conditionally | Required if `inline_message_id` is not specified |
| `inline_message_id` | String | Conditionally | Identifier of the inline message; required if `chat_id` + `message_id` are not specified |
| `text` | String | Conditionally | 1–4,096 characters after entity parsing; required if `rich_message` is not specified |
| `parse_mode` | String | No | `HTML`, `Markdown`, or `MarkdownV2` (with `text`) |
| `entities` | Array of `MessageEntity` | No | Entities for `text` |
| `link_preview_options` | `LinkPreviewOptions` | No | Link preview options for `text` |
| `rich_message` | `InputRichMessage` | Conditionally | Required if `text` is not specified |
| `reply_markup` | `InlineKeyboardMarkup` | No | Inline keyboard only |

**Rules:** `text` and `rich_message` are either/or. Business messages not sent by the bot and without an inline keyboard can only be edited within **48 hours**. The new-file/URL upload ban applies only when an **inline** message is edited. Editing to identical content fails with `message is not modified`.

### 4.4. `sendWidget` — Bot API 10.4 (BLOCKED FOR GENERAL BOTS SINCE NOV 13, 2026)
Sends an HTML widget inside a message. Returns the sent `Message`. HTML: 1–32,768 bytes raw, ≤4,096 bytes after zlib-9, sandboxed, no network. `chat_data` per message, `public_data` shared. Production: private chats only, protected content. **Do not use in production for general bots — Telegram returns `400 INPUT_MEDIA_WIDGET_NOT_ALLOWED` since Nov 13, 2026; 10.5 did not restore it.** Clients that do not support widgets show the message as unsupported media with its caption.

| Parameter | Type | Required | Description |
| :--- | :--- | :---: | :--- |
| `chat_id` | Integer \| String | Yes | Target chat |
| `message_thread_id` | Integer | No | Topic ID |
| `html` | String | Yes | 1–32,768 bytes raw, ≤4,096 after zlib-9 |
| `width` | Integer | No | Omitted = full message-bubble width |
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
| `protect_content` | Boolean | No | Protect from forwarding/saving |
| `allow_paid_broadcast` | Boolean | No | Paid broadcast (see §4.1) |
| `message_effect_id` | String | No | Message effect ID (private chats only) |
| `reply_parameters` | `ReplyParameters` | No | Reply description (see §4.7) |
| `reply_markup` | `InlineKeyboardMarkup` | No | Inline keyboard |

**Other widget methods:** `sendSharedWidget` (`chat_id`, `widget_id` + caption/flags) — sends again a shared widget created by the bot. `answerWidgetQuery` (`widget_query_id` required, `data`) — must be answered **within 15 seconds**; the answer goes only to the asking widget and does **not** change widget state. `editMessageWidgetData` (`chat_id` + `message_id` or `inline_message_id`; new `chat_data`/`public_data`) — changes data of a widget in one message. `editSharedWidgetData` (`widget_id`, new `public_data`) — changes public data for all messages with the shared widget at once, **at most once per second**.

**State, queries, limits:** `chat_data` is per-message and never carried by a forward; `public_data` is shared — a forwarded widget gets a frozen copy, a *shared* widget shares one live state. HTML is fixed at send time — no method replaces it; for a new layout send a new widget (only the caption is editable). Widget requests are 1–64 bytes; each user can send at most **5 queries per 5 seconds** from all widgets. Shared-state refresh is 30 s by default, 5–3,600 s via `cache_time`; an on-screen widget only receives new shared state after `TelegramWidget.watchPublicData()`. `Widget` fields: `id` (shared only), `width`, `height`, `html`, `public_data`, `chat_data`. `InputWidgetMessageContent` / `InputSharedWidgetMessageContent` are for inline queries — test server only in production. **Widget errors:** `INPUT_MEDIA_WIDGET_TOO_LARGE`, `INPUT_MEDIA_WIDGET_DATA_TOO_LARGE`, `INPUT_MEDIA_WIDGET_HTML_INVALID`, `INPUT_MEDIA_WIDGET_NOT_ALLOWED`.

### 4.5. `setMySettings` / `getMe` → `BotFullInfo` — Bot API 10.5
`setMySettings` changes bot settings from code; **all 15 parameters** are optional, settings not specified remain unchanged, returns `True`. Full table with per-parameter semantics is in SKILL.md §3.5; summary: `supports_inline_queries`, `inline_query_placeholder` (empty string = default placeholder), `needs_inline_query_location`, `inline_feedback_share_denominator` (bot receives 1 out of N chosen results; 1, 10, 100, 1000, or 0 to stop), `can_join_groups`, `can_read_all_group_messages` (`true` = privacy mode OFF), `can_connect_to_business`, `can_manage_bots`, `supports_guest_queries`, `supports_join_request_queries`, `has_topics_enabled`, `allows_users_to_create_topics`, `has_topic_sidebar`, `can_communicate_with_bots`, `callback_query_mode` (`"default"` | `"auto"` | `"inline"`). Validation: `inline_feedback_share_denominator` must be 1, 10, 100, 1000, or 0; `callback_query_mode` must be one of the three values (400 otherwise); `has_topic_sidebar` only takes effect while `has_topics_enabled` is on; `can_read_all_group_messages: true` has no effect in groups where the bot already is — re-add it or make it an admin. `getMe` takes no parameters and returns `BotFullInfo`, not `User`; getMe-only fields were removed from `User`. **`callback_query_mode`:** `"default"` always uses `message` (an `InaccessibleMessage` if the message is inaccessible); `"auto"` uses `inline_message_id` instead only when the message is inaccessible — but `message` can still contain an inaccessible message if it was just deleted; `"inline"` always uses `inline_message_id`. **`CallbackQuery` fields:** `id`, `from`, `message` (MaybeInaccessibleMessage, optional), `inline_message_id` (optional), `chat_instance`, `data` (optional), `game_short_name` (optional); exactly one of `data`/`game_short_name` is present; always call `answerCallbackQuery`. **Corrected `BotFullInfo` fields (18):** `id`, `is_bot`, `first_name`, `username` (optional), `active_usernames` (optional), `can_join_groups`, `can_read_all_group_messages`, `supports_guest_queries`, `supports_inline_queries`, `inline_query_placeholder` (optional), `needs_inline_query_location`, `can_connect_to_business`, `has_main_web_app`, `has_topics_enabled`, `allows_users_to_create_topics`, `has_topic_sidebar`, `can_manage_bots`, `supports_join_request_queries`. `BotFullInfo` has no `last_name`, `language_code`, or `is_premium`, and does **not** contain `inline_feedback_share_denominator`, `can_communicate_with_bots`, or `callback_query_mode` — those are `setMySettings`-only parameters. A plain `User` holds only: `id`, `is_bot`, `first_name`, `last_name`, `username`, `language_code`, `is_premium`, `added_to_attachment_menu`.

### 4.6. Ephemeral Edit / Delete Methods
Ephemeral messages have `message_id` **0**; they are addressed by (`chat_id`, `receiver_user_id`, `ephemeral_message_id`). `editEphemeralMessageText` (same triple + `text` 1–4,096 or `rich_message`, `parse_mode`, `entities`, `link_preview_options`, `reply_markup`; returns `True`; delivery not guaranteed), `editEphemeralMessageMedia` (new-file upload since 10.3), `editEphemeralMessageCaption` (`show_caption_above_media` since 10.3), `editEphemeralMessageReplyMarkup`, `deleteEphemeralMessage` (same triple; returns `True`).

### 4.7. `ReplyParameters`
`message_id` (required unless `ephemeral_message_id` is given), `chat_id` (different chat; not supported for business-account, channel-DM or ephemeral messages), `ephemeral_message_id` (reply to an ephemeral message must itself be ephemeral, within 15 s), `allow_sending_without_reply`, `quote` (0–1,024 chars, exact substring including entities or the send fails), `quote_parse_mode`, `quote_entities`, `quote_position`, `quote_rich_texts` (one `RichText` per quoted text, in order; at most 32 texts, total ≤1,024 chars — see SKILL.md §3.8), `checklist_task_id`, `poll_option_id`.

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
  // RULE: exactly one of receiver_user_id / callback_query_id must be
  // present. If both are given, receiver_user_id must be the user who
  // pressed the button. receiver_user_id must be omitted for messages
  // sent in chats where the bot isn't a member, unless the message is
  // a reply to an ephemeral message.
  receiver_user_id?: number;
  callback_query_id?: string;
  // Must be false for callback queries from ephemeral messages.
  replace_callback_query_message?: boolean;
}

// Ephemeral delivery rules (Bot API 10.2–10.4):
// - Any bot may answer ephemerally only WITHIN 15 SECONDS of an eligible
//   action (a callback query, or an incoming ephemeral message).
// - A bot that is a chat administrator may send an ephemeral message to
//   any non-bot member at any time.
// - Delivery is NOT guaranteed, especially if the user is offline.
// - answerCallbackQuery must still be called.

// Bot API 10.4 — quoting rich messages (full interface in §4.7)
interface ReplyParameters {
  message_id?: number;
  chat_id?: number | string;
  ephemeral_message_id?: number;
  allow_sending_without_reply?: boolean;
  quote?: string;                 // 0-1024 chars, exact substring or send fails
  quote_parse_mode?: string;
  quote_entities?: MessageEntity[];
  quote_position?: number;
  quote_rich_texts?: RichText[];  // max 32 texts, total <=1024 chars
  checklist_task_id?: number;
  poll_option_id?: number;
}

// InputRichMessageMedia: id is 1-64 chars, only A-Z a-z 0-9 _ - ;
// media is InputMediaAnimation|Audio|Document|Photo|Video|VoiceNote.
// Everything except the media itself and its properties is ignored.
// Media is specified via tg://photo|video|document|audio?id= links.
// skip_entity_detection disables: URLs, email addresses, username
// mentions, hashtags, cashtags, bot commands, phone numbers, and
// bank card numbers. IBANs are NOT auto-detected.

// Bot API 10.5 — expandable block quotations (BREAKING)
// RichBlockExpandableBlockQuotation / InputRichBlockExpandableBlockQuotation:
//   text: string  // REMOVED in 10.5
//   blocks: InputRichBlock[]  // use this instead
```

---

## 6. Official HTML Tag Catalog (Bot API 10.1–10.5)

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
| `<ul>`, `<ol>` | Unordered / Ordered lists | `<ol start="N" type="a\|i" reversed>`, `<li value="N" type="a\|i">` |
| `<b>`, `<strong>` | Bold text | None |
| `<i>`, `<em>` | Italic text | None |
| `<u>`, `<ins>` | Underlined text | None |
| `<s>`, `<strike>`, `<del>` | Strikethrough text | None |
| `<code>` | Inline fixed-width code | None (language cannot be specified on standalone `<code>`) |
| `<pre>` | Preformatted fixed-width code block | Nested `<pre><code class="language-python">…</code></pre>` sets the language |
| `<mark>` | Marked (highlighted) text | None |
| `<sub>` | Subscript text | None |
| `<sup>` | Superscript text | None |
| `<br>` | Line break | None (self-closing) |
| `<input type="checkbox">` | Interactive checklist box | `checked` (or `- [x]` / `- [ ]` in Markdown) |
| `<blockquote>` | Blockquote container | `expandable` (Added in 10.3; in `blocks` mode since 10.5 use `blocks`, not `text`) |
| `<aside>` | Magazine-style prominent pull quote | Works with `<cite>` |
| `<cite>` | Author, photographer, or citation source | None |
| `<tg-button-row>` | Horizontal flex container for in-text buttons (1-8 buttons) | `align="left\|center\|right"` |
| `<tg-button>` | In-text interactive button (in `<tg-button-row>` or `<p>`) | `type`, `style="primary\|success\|danger\|link"`, `url`, `data`, `text`, `query` (for `switch_inline_query*`), `forward-text` and `request-write-access` (for `login_url`), `allow-user-chats`, `allow-bot-chats`, `allow-group-chats`, `allow-channel-chats` (for `switch_inline_query_chosen_chat`) |
| `<tg-collage>` | Multi-media mosaic grid | Works with `<figcaption>` and `<cite>` |
| `<tg-slideshow>` | Touch-swipeable carousel slideshow | Works with `<figcaption>` and `<cite>` |
| `<tg-document>` | Embedded file/document block (Added in 10.3) | `src="https://..."` or `src="tg://document?id=..."` |
| `<tg-map>` | Native interactive map preview | `lat`, `long`, `zoom="0-24"`, `width`, `height` (self-closing). **Official (verified 2026-12-02, `InputRichBlockMap`): zoom 0–24** — the 13–20 figure in some mirrors is wrong. Width/height 0–10000 each, total ≤10000, ratio ≤20. Map also supports a caption in blocks mode. |
| `<tg-math>` | Inline LaTeX mathematical equation | None (or `$formula$` in Markdown) |
| `<tg-math-block>` | Display block LaTeX equation in HTML mode | None (or `$$...$$` in Markdown) |
| `<tg-time>` | Adaptive locale-aware time formatter | `unix="1710000000"`, `format="wDT"` (regex: `r\|w?[dD]?[tT]?`). Markdown form: `![text](tg://time?unix=…&format=…)` |
| `<tg-emoji>` | Custom Telegram Premium animated emoji | `emoji-id="5368324170671202286"`. Only for bots whose owner has Telegram Premium or that purchased usernames on Fragment. **Always provide a standard Unicode fallback emoji** inside the tag. |
| `<tg-thinking>` | Animated AI reasoning state (**Drafts only**) | None |
| `<tg-spoiler>` | Concealed tap-to-reveal content | None (or `\|\|text\|\|` in Markdown) |
| `<tg-reference>` | Footnote or anchor destination | `name="note-1"` |
| `<a>` | Hyperlink, anchor jump, mention, or action | `href`, `name` |
| `<img>`, `<video>`, `<audio>` | Media elements | `src`, `tg-spoiler` |
| `<figure>`, `<figcaption>` | Media container with caption | None |

### 6.1. `RichText*` Entity Catalog (blocks mode)

See SKILL.md §5.1 for the full table — all 26 types: `Bold`, `Italic`, `Underline`, `Strikethrough`, `Spoiler`, `DateTime`, `TextMention`, `Subscript`, `Superscript`, `Marked`, `Code`, `CustomEmoji`, `MathematicalExpression`, `Url`, `EmailAddress`, `PhoneNumber`, `BankCardNumber`, `Mention`, `Hashtag`, `Cashtag`, `BotCommand`, `Anchor`, `AnchorLink`, `Reference`, `ReferenceLink`, `Button` (10.3), `TonAddress` (10.4). In blocks mode every inline span is a `RichText` value (a plain string or a single-element object).

### 6.2. `InputRichBlock*` Field Tables (blocks mode)

See SKILL.md §5.2 for the full field tables. Key points: `InputRichBlockListItem` has `blocks`, `has_checkbox`, `is_checked`, `value`, `type`; a list is ORDERED when any item carries `value` or `type` (no separate `ordered` flag). `RichBlockTableCell` has `text` (omitted = invisible cell), `is_header`, `colspan`, `rowspan`, `align` and `valign` (required in blocks mode). `InputRichBlockTable` has `cells`, `is_bordered`, `is_striped`, `is_compact` (10.3), `caption`. `SectionHeading.size` is 1–6; `Details.is_open`; `BlockQuotation`/`PullQuotation`/`ExpandableBlockQuotation` have `credit`; `ExpandableBlockQuotation` takes `blocks`, **not** `text`, since 10.5; `Collage`/`Slideshow`/`Map` take a `RichBlockCaption` (`text` + `credit`).

### 6.3. Markdown Syntax Catalog

See SKILL.md §5.3 for the full table: `**`/`__` bold, `*`/`_` italic, `~~` strikethrough, `` ` `` code, `==` marked, `||` spoiler, `[text](url|mailto:|tel:|tg://user?id=)`, `![emoji](tg://emoji?id=)`, `![time](tg://time?unix=&format=)`, `#`–`######` headings, ` ``` ` code blocks (with language), ` ```math `, `$`/`$$` LaTeX, `---`, `> ` quote, `[^id]` footnotes, `- [ ]`/`- [x]` task lists, `![](url "caption")` media, GFM tables. Inline HTML may be used inside Markdown mode for things Markdown cannot express (`<u>`, `<sub>`, `<sup>`, `<a name>`, `<aside>`, `<tg-map>`, `<tg-button>`). Media files can be specified only as separate media blocks, and media blocks support only HTTP and HTTPS URLs.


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
- **Button Limits:** Max 8 buttons per `<tg-button-row>` (official). No official limit on rows per message; the skill recommends at most 10 rows for readability.
- **Button Styles:**
  - `primary`: Telegram accent blue.
  - `success`: Positive action green.
  - `danger`: Alert/destructive red.
  - `link`: Borderless text hyperlink (**ONLY with `type="callback_data"`**).
- **Nested Entities in Buttons:** Buttons can contain `<tg-emoji>` and `<tg-time>` — and **only** those: `RichMessageButton.text` may contain only plain text, `RichTextCustomEmoji`, and `RichTextDateTime` entities.

### Coloured `InlineKeyboardButton` / `KeyboardButton` (Bot API 9.4, Feb 9, 2026)

**Correction, Dec 4, 2026:** `reply_markup` buttons are NOT monochrome. Both `InlineKeyboardButton` and `KeyboardButton` take an optional `style` field (official docs, `core.telegram.org/bots/api#inlinekeyboardbutton`): "`style` | String | *Optional*. Style of the button. Must be one of \"danger\" (red), \"success\" (green) or \"primary\" (blue). If omitted, then an app-specific style is used." Exactly one field other than `text`, `icon_custom_emoji_id`, and `style` must specify the button type, so `style` works with `callback_data` and with `url`.

```json
{
  "inline_keyboard": [
    [
      {"text": "📝 خلاصه tg_ir", "callback_data": "summary:tg_ir", "style": "primary"},
      {"text": "🔗 باز کردن کانال", "url": "https://t.me/tg_ir", "style": "success"}
    ],
    [{"text": "🗑️ حذف کانال", "callback_data": "removechannel:tg_ir", "style": "danger"}]
  ]
}
```

- `primary` = blue (main action), `success` = green (positive/confirm), `danger` = red (destructive). No HEX/RGB/CSS colour exists in the Bot API.
- Renders only on clients released after Feb 9, 2026; older clients show the button unstyled. Never rely on colour alone.
- `icon_custom_emoji_id` is independent of `style` and needs Fragment-purchased usernames or a Premium bot owner.
- Use styled `reply_markup` when coloured buttons must sit below a *plain* message; use the Rich Action Bar when the message itself needs Rich canvas. Verified live Dec 4, 2026 with KlaussX_bot.
- **`switch_inline_query_chosen_chat` attributes:** `allow-user-chats`, `allow-bot-chats`, `allow-group-chats`, `allow-channel-chats`.
- **`login_url`:** attributes `forward-text` and `request-write-access`; **not supported for ephemeral messages**; requires a domain set up via @BotFather.

---

## 8. Date-Time Formatting Reference (`<tg-time>`)

Format strings strictly follow `^r$|^w?[dD]?[tT]?$`:
- `r`: Relative ("2 hours ago", "in 5 minutes")
- `w`: Day of the week localized ("Monday", "دوشنبه")
- `d`: Short date ("17.03.26")
- `D`: Long date ("March 17, 2026")
- `t`: Short time ("22:45")
- `T`: Long time with seconds ("22:45:00")

Example: `<tg-time unix="1796083200" format="wDT">Dec 1, 2026, 12:00</tg-time>`

Markdown form: `![Dec 1, 2026](tg://time?unix=1796083200&format=wDT)`. Custom emoji: only for bots whose owner has Telegram Premium or that purchased usernames on Fragment — always provide a standard Unicode fallback emoji.

---

## 9. Interactive Demo Bot
Telegram provides a live interactive bot to test rich message rendering:
👉 **[@RichTextDemoBot](https://t.me/richtextdemobot)**
