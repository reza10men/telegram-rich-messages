# Telegram Rich Messages — Troubleshooting & Best Practices (Bot API 10.1–10.3+)

> Authoritative engineering troubleshooting guide, Telegram API error diagnostics, client quirk mitigations, and production pre-flight checklist.

---

## 1. Hard Limits & Operational Constraints Matrix

| Parameter | Telegram Hard Ceiling | API Failure / Consequence | Recommended Engineering Practice |
| :--- | :--- | :--- | :--- |
| **Message Character Length** | 32,768 UTF-8 characters | `400: message is too long` | Pre-flight character count. Keep body under **8,000 characters** safe threshold; wrap secondary content in `<details>`. |
| **Total Block Count** | Max 500 structural blocks | Document validation rejection | Consolidate consecutive paragraphs; paginate long lists. |
| **Nesting Depth** | Max 16 levels | Hierarchy validation error | Maintain shallow nesting structures; avoid deep nested lists/quotes. |
| **Media Attachments** | Max 50 items per message | Validation rejection | Group media in albums or link externally. |
| **Table Columns** | Max 20 columns | Message rejection | Design mobile-friendly compact tables with 2–5 columns. |
| **Buttons Per Row** | Max 8 buttons per row | Button row validation error | Distribute buttons across multiple `<tg-button-row>` rows. |
| **Map Dimensions (`tg-map`)** | `width + height <= 10,000` | Map render rejection | Ensure `width / height` or `height / width` <= 20 and dimension limits. |
| **Callback Data Size** | 1 to 64 bytes UTF-8 | `BUTTON_DATA_INVALID` | Store state in Redis/database; send short numeric ID or hashed token. |
| **Private Chat Throughput** | 1 message per second | `429: Too Many Requests` | Implement token bucket queue; respect `parameters.retry_after`. |
| **Group Chat Throughput** | 20 messages per minute | `429: Too Many Requests` | Batch notifications and throttle updates. |
| **Bot Broadcast Rate** | 30 messages per second | Global 429 rate limit | Enable `allow_paid_broadcast: true` using Telegram Stars. |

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

### 6. AI Hallucination: Conflating "In-Text" Docs Nomenclature with Mid-Document Placement
- **Cause:** Official Telegram documentation names all `<tg-button>` tags "In-text buttons", leading models to either (a) inject Action Bars in the middle of sentences with trailing footers below them, or (b) downgrade to monochromatic `reply_markup` when the user asks for colored bottom buttons.
- **Fix:** 
  - For Action Bars ("دکمه شیشه‌ای انتهای پیام"): place `<tg-button-row>` strictly at the bottom with NO trailing text or `<footer>`.
  - For True Inline buttons ("دکمه درون‌متنی"): place `<tg-button>` directly inside `<p>` paragraphs. Never use legacy `reply_markup` unless explicitly required.

---

## 3. Known Client Quirks & Inconsistencies

### 1. Silent Truncation on Large Tables (>8,000 Characters)
- **Symptom:** Telegram API returns HTTP 200 `ok: true`, but desktop clients (Windows/macOS) and older mobile apps silently truncate the message, failing to display the bottom content.
- **Mitigation:** Adhere to the **8,000 character safe threshold**. Wrap long supplementary data in collapsible `<details><summary>View Details</summary>...</details>` blocks.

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
