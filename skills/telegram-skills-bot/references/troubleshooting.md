# Telegram Rich Messages — Troubleshooting & Best Practices (Bot API 10.1–10.5)

> Authoritative engineering troubleshooting guide, Telegram API error diagnostics, client quirk mitigations, and production pre-flight checklist. Updated for Bot API 10.4 (Nov 9, 2026) and 10.5 (Nov 22, 2026).

---

## 1. Hard Limits & Operational Constraints Matrix

| Parameter | Telegram Hard Ceiling | API Failure / Consequence | Recommended Engineering Practice |
| :--- | :--- | :--- | :--- |
| **Message Character Length** | 32,768 UTF-8 characters | `400: message is too long` | Pre-flight character count. Keep body under **8,000 characters** safe threshold (unofficial heuristic — see §3.1); wrap secondary content in `<details>`. |
| **Total Block Count** | Max 500 structural blocks | Document validation rejection | Consolidate consecutive paragraphs; paginate long lists. |
| **Nesting Depth** | Max 16 levels | Hierarchy validation error | Maintain shallow nesting structures; avoid deep nested lists/quotes. |
| **Media Attachments** | Max 50 items per message | Validation rejection | Group media in albums or link externally. |
| **Table Columns** | Max 20 columns | Message rejection | Design mobile-friendly compact tables with 2–5 columns. |
| **Buttons Per Row** | Max 8 buttons per row | Button row validation error | Distribute buttons across multiple `<tg-button-row>` rows. |
| **Map Dimensions (`tg-map`)** | `width + height <= 10,000` | Map render rejection | Ensure `width / height` or `height / width` <= 20 and dimension limits. |
| **Callback Data Size** | 1 to 64 bytes UTF-8 | `BUTTON_DATA_INVALID` | Store state in Redis/database; send short numeric ID or hashed token. |
| **Private Chat Throughput** | 1 message per second | `429: Too Many Requests` | Implement token bucket queue; respect `parameters.retry_after`. |
| **Group Chat Throughput** | 20 messages per minute | `429: Too Many Requests` | Batch notifications and throttle updates. |
| **Bot Broadcast Rate** | 30 messages per second (1,000/s with `allow_paid_broadcast`; only successfully delivered messages are charged) | Global 429 rate limit | Enable `allow_paid_broadcast: true` using Telegram Stars. |
| **Widget Caption / Data** | Caption ≤1,024 chars; `chat_data`/`public_data` 0–1,024 bytes each | `INPUT_MEDIA_WIDGET_TOO_LARGE` / `DATA_TOO_LARGE` | Keep widget HTML ≤32,768 raw / ≤4,096 compressed; state ≤1,024 bytes. |
| **Widget Query** | 1–64 bytes per request; ≤5 queries per 5 seconds per user | Queries dropped / throttled | Debounce widget queries client-side. |
| **Quote (`quote` / `quote_rich_texts`)** | Total ≤1,024 chars; at most 32 quoted texts | Send fails | Keep quotes short and exact (see SKILL.md §3.8). |
| **Edit Text Length** | `text` 1–4,096 chars in `editMessageText` / `editEphemeralMessageText` | `400 Bad Request` | Keep edited text within 1–4,096 chars. |
| **Edit Rate** | ~1 edit per second per chat | `429: Too Many Requests` | Throttle edits like sends; short bursts are tolerated, then 429s start. Flood limits are not raised in the test environment — they can be stricter there. |

---

## 2. Common API Errors & Root Causes

### 1. `400 Bad Request: can't parse input rich message`
- **Cause:** Specifying more than one input mode (e.g. providing both `html` and `markdown` in `InputRichMessage`).
- **Fix:** Provide **exactly one** field: `html`, `markdown`, or `blocks`.

### 2. `400 Bad Request: tg-thinking is not allowed here`
- **Cause:** Placing `<tg-thinking>` in permanent `sendRichMessage` calls.
- **Fix:** `<tg-thinking>` is permitted **only** in ephemeral draft streaming via `sendRichMessageDraft`. Remove it before calling `sendRichMessage`.

### 3. `400 Bad Request: invalid button style`
- **Cause:** Using `style="link"` on `type="url"` or `type="web_app"` buttons.
- **Fix:** `style="link"` (borderless hyperlink) is valid **strictly and only** for `type="callback_data"`.

### 4. `400 Bad Request: web_app buttons not supported in this chat`
- **Cause:** Attempting to send `type="web_app"` buttons to channels, groups, or business accounts.
- **Fix:** Restrict `type="web_app"` buttons to 1-on-1 private bot chats. Use `type="url"` for group/channel links.

### 5. `400 Bad Request: unsupported tag <button>`
- **Cause:** Using standard web `<button>` tag instead of Telegram's custom tag.
- **Fix:** Replace all `<button>` occurrences with `<tg-button>` enclosed in `<tg-button-row>`.

### 6. `400 Bad Request: INPUT_MEDIA_WIDGET_NOT_ALLOWED` (Bot API 10.4 widgets, since Nov 13, 2026)
- **Cause:** Telegram blocked general bots from sending HTML widgets even in private chats, 4 days after 10.4 launched them.
- **Fix:** Do not retry `sendWidget` in production — it is a server-side permission block, not a payload bug. Use a Rich Message fallback. Keep widget HTML only for the test server / future re-enablement. Verified live with KlaussX_bot Dec 1, 2026, including a minimal `<h3>hi</h3>` payload.

### 7. `400 Bad Request` on expandable block quotations in `blocks` mode (Bot API 10.5, breaking)
- **Cause:** `RichBlockExpandableBlockQuotation` / `InputRichBlockExpandableBlockQuotation` replaced `text` with `blocks` in 10.5.
- **Fix:** Send `blocks: [...]` (arbitrary nested blocks), not `text: "..."`. HTML mode `<blockquote expandable>` is unchanged.

### 8. `CallbackQuery` has no `message` field (Bot API 10.5, `callback_query_mode`)
- **Cause:** With `callback_query_mode: auto` or `inline` (via `setMySettings`), callbacks from buttons in messages the bot sent arrive with `inline_message_id` instead of `message`. The three modes: `"default"` always uses `message` (an `InaccessibleMessage` if the message is inaccessible); `"auto"` uses `inline_message_id` only when the message is inaccessible — but `message` can still contain an inaccessible message if it was just deleted; `"inline"` always uses `inline_message_id`.
- **Fix:** Handle a missing `message` AND a `message` that is an `InaccessibleMessage` (only `chat`, `message_id`, `date`); use `inline_message_id` to edit/answer that message. Keep `default` mode unless you need the new behaviour. Always call `answerCallbackQuery` — clients show a progress bar until you do.

### 9. `getMe` typed as `User` breaks (Bot API 10.5)
- **Cause:** `getMe` now returns `BotFullInfo`, and getMe-only fields (`can_join_groups`, `supports_inline_queries`, …) were removed from `User`.
- **Fix:** Type the `getMe` result as `BotFullInfo`; never read those fields from other `User` objects.

### 10. AI Hallucination: Conflating "In-Text" Docs Nomenclature with Mid-Document Placement
- **Cause:** Official Telegram documentation names all `<tg-button>` tags "In-text buttons", leading models to either (a) inject Action Bars in the middle of sentences with trailing footers below them, or (b) claim `reply_markup` is monochrome when the user asks for colored bottom buttons. It is not — since Bot API 9.4 `InlineKeyboardButton`/`KeyboardButton` take `style="primary" | "success" | "danger"`.
- **Fix:** 
  - For Action Bars ("دکمه شیشه‌ای انتهای پیام"): place `<tg-button-row>` strictly at the bottom with NO trailing text or `<footer>`.
  - For True Inline buttons ("دکمه درون‌متنی"): place `<tg-button>` directly inside `<p>` paragraphs.
  - For colored bottom buttons: EITHER a Rich Action Bar (no trailing text below it) OR a styled `inline_keyboard` (`style="primary" | "success" | "danger"`, Bot API 9.4) below a plain message — choose the latter when the user wants plain buttons below a plain message. Never claim `reply_markup` cannot be coloured.

### 11. Styled inline buttons render unstyled on old clients (Bot API 9.4)
- **Cause:** `InlineKeyboardButton.style` / `KeyboardButton.style` render only on Telegram clients released after Feb 9, 2026. Older clients ignore the field and show the default button.
- **Fix:** Never rely on colour alone — the label must make the action clear without it. Test on a current client. This is a client-version fallback, not a payload error: Telegram accepts the message with HTTP 200.

## 2A. Error Catalogue — Envelope and Common Errors

**Envelope shape:** every Bot API error is `{ok: false, error_code, description, parameters?}`. The `description` string is the stable identifier to match on (the numeric `error_code` is subject to change). `parameters` carries `retry_after` (on 429) and `migrate_to_chat_id` (when a group migrates to a supergroup).

| Error (`description`) | Meaning / Cause | Fix |
| :--- | :--- | :--- |
| `Bad Request: message is too long` | Rich message over 32,768 UTF-8 chars (or `text` over 4,096 in `editMessageText`) | Shorten, paginate, or wrap secondary sections in `<details>` |
| `Bad Request: message text is empty` | Empty `text` / empty rich message | Send non-empty content (an empty draft is only a placeholder) |
| `Bad Request: can't parse entities` | Malformed entities / parse-mode mismatch in `text` | Fix entity offsets or use `rich_message` instead |
| `Bad Request: chat not found` | Wrong `chat_id` / bot has no access to the chat | Verify the chat ID and that the bot is a member |
| `Bad Request: user not found` | Wrong user ID | Verify the user ID |
| `Bad Request: message not found` | Wrong `message_id`, or the message was deleted | Verify the ID; do not retry blindly |
| `Bad Request: message can't be edited` | Message type / age / business rules forbid editing | Check the 48-hour business-edit window and message type |
| `Bad Request: message is not modified` | Edit content is identical to the current message | Make edits idempotent-aware: skip the edit when nothing changed |
| `Bad Request: BUTTON_DATA_INVALID` | `callback_data` over 64 bytes or invalid UTF-8 | Shorten callback data to 1–64 bytes; store state server-side |
| `Bad Request: CHAT_WRITE_FORBIDDEN` / `have no rights to send a message` | Bot lacks send rights in the chat | Check bot permissions / admin rights |
| `Forbidden: bot was blocked by the user` | User blocked the bot | Stop sending; do not retry |
| `Forbidden: bot is not a member of the supergroup` | Bot was removed / never added | Re-add the bot |
| `401 Unauthorized` | Bad or revoked bot token | Re-check the token; reconnect via the secure credential flow |
| `404 Not Found` | Wrong method path or unknown bot token | Check the method name and token |
| `409 Conflict` | `getUpdates` and webhook are both active | Use either polling or webhook, not both |
| `429 Too Many Requests` | Rate limit; `parameters.retry_after` tells how long to wait | Back off for `retry_after` seconds; do not retry immediately |
| `502 Bad Gateway` / `504 Gateway Timeout` | Telegram server-side transient failure | Retry with backoff after a short delay |
| `INPUT_MEDIA_WIDGET_TOO_LARGE` | Widget HTML >32,768 raw or >4,096 compressed | Shrink the widget HTML |
| `INPUT_MEDIA_WIDGET_DATA_TOO_LARGE` | `chat_data` / `public_data` >1,024 bytes | Shrink widget state |
| `INPUT_MEDIA_WIDGET_HTML_INVALID` | Widget HTML has invalid UTF-8 or a NUL byte | Fix the HTML encoding |
| `INPUT_MEDIA_WIDGET_NOT_ALLOWED` | General bots blocked from widgets since Nov 13, 2026 | Do not retry in production; use a Rich Message fallback |


---

## 3. Known Client Quirks & Inconsistencies

### 1. Silent Truncation on Large Tables (>8,000 Characters)
- **Symptom:** Telegram API returns HTTP 200 `ok: true`, but desktop clients (Windows/macOS) and older mobile apps silently truncate the message, failing to display the bottom content.
- **Mitigation:** Adhere to the **8,000 character safe threshold**. Wrap long supplementary data in collapsible `<details><summary>View Details</summary>...</details>` blocks. This threshold is this skill's own heuristic, not an official Telegram limit.

### 2. Legacy Client Fallback (Pre-Mid-2026 Apps)
- **Symptom:** Users on outdated Telegram client versions see unstyled plain text fallback.
- **Mitigation:** Ensure semantic text ordering so that plain text fallback remains legible and informative even without rich rendering.

### 3. User Mention Notification Suppression
- **Symptom:** `tg://user?id=123456789` links inside Rich Messages do not trigger push mention alerts.
- **Mitigation:** If immediate user notification is critical, mention the user by public `@username` in the text.

### 4. RTL Ordered List Number Misalignment
- **Symptom:** On desktop clients with `"is_rtl": true`, standard numbered lists (`<ol>`) may render numbers on the left and RTL Persian/Arabic text on the right.
- **Mitigation:** Use Unicode circled numbers or emojis (`۱️⃣`, `۲️⃣`, `۳️⃣`) with unordered list items or line breaks instead of `<ol>`.

---

## 4. Production Pre-Flight Checklist

Before sending any Rich Message to Telegram in production, verify:

- [ ] **Exclusive Input Mode:** Exactly one of `html`, `markdown`, or `blocks` is defined in `InputRichMessage`.
- [ ] **Character Budget:** Below 32,768 hard limit (and ideally under 8,000 characters using `<details>` for secondary sections).
- [ ] **Valid Button Tags:** All buttons use `<tg-button>` inside `<tg-button-row>` (max 8 buttons per row).
- [ ] **Button Style Legality:** `style="link"` is applied **only** to `type="callback_data"`.
- [ ] **No Thinking Tag in Final:** `<tg-thinking>` appears only in `sendRichMessageDraft`, never in `sendRichMessage`.
- [ ] **Boolean Table Attributes:** Tables use HTML boolean attributes: `<table bordered striped compact>`.
- [ ] **Right-to-Left (RTL):** For Persian, Arabic, Hebrew, or Urdu content, `"is_rtl": true` is explicitly enabled.
- [ ] **LaTeX Formula Balancing:** Formula delimiters (`$`, `$$`) and curly braces are matched and not touching RTL letters.
- [ ] **Rate Limit Backoff:** The bot dispatcher handles HTTP 429 by inspecting and sleeping for `parameters.retry_after`.
- [ ] **Widgets:** Never promise `sendWidget` delivery in production for a general bot (blocked since Nov 13, 2026) — ship a Rich Message fallback.
- [ ] **Expandable quotations (10.5):** In `blocks` mode use `blocks`, not `text`.
- [ ] **Callback handlers (10.5):** Accept `inline_message_id` when `CallbackQuery.message` is missing.
- [ ] **Ephemeral callback replies (10.4):** `callback_query_id` alone is enough — no `receiver_user_id` / `chat_id` required.
