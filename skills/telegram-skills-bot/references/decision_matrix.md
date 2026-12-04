# Telegram UI & Agent Decision Matrix (Bot API 10.1–10.5)

> Strategic guide for conversational AI agents and bot developers to choose the optimal UI element, minimize user friction, and maximize readability and interactivity on Telegram.

---

## 1. The Friction Hierarchy (Lower is Better)

Typing on mobile keyboards is slow, cumbersome, and error-prone. Agents should always prioritize Rich UI elements to eliminate unnecessary text entry:

```
Level 0: Reaction (0 Taps)           → Instant acknowledgment / status signal
Level 1: In-Text Button (1 Tap)      → Binary choice, navigation, trigger action
Level 2: Monospace Auto-Copy (1 Tap) → Data extraction (IDs, tokens, addresses, hashes)
Level 3: Drawer Expansion (1 Tap)    → Progressive disclosure of secondary info
Level 4: Text Reply (Many Taps)      → High friction (only when open input is mandatory)
```

---

## 2. Comprehensive Scenario Decision Matrix

| Scenario / Goal | Recommended Telegram UI | Why / UX Advantage |
| :--- | :--- | :--- |
| **Instant Acknowledgment** | **Message Reaction** (`👍`, `⚡`, `✍️`, `👀`) | **0 friction.** Signals that the bot received the query and is processing without polluting chat history. |
| **Binary Choice** (Confirm/Cancel, Yes/No, Approve/Reject) | **2-Button Row** (`<tg-button-row>` with `primary`/`danger`) | **1 tap.** Clear visual contrast, prevents ambiguous text answers. |
| **Multi-Choice Navigation** (Menu, Categories, Actions) | **Vertical Button Stack** (1 button per `<tg-button-row>`) | Easy touch target on mobile screens, labels don't get truncated. |
| **Destructive Action Gate** (Delete, Clear, Reset) | **Confirm Button Row** (`danger` style + explicit Cancel) | Physical safety gate preventing accidental data loss. |
| **Extracting Sensitive / Key Data** (IDs, Tokens, Keys, Crypto, Tracking) | **Monospace Block** (`<code>` or `<pre>`) | **Tap-to-Copy:** Mobile Telegram allows users to tap once to copy the entire code block directly to clipboard. |
| **Multi-Metric / Financial / Product Data** | **Native HTML Table** (`<table bordered striped compact>`) | Responsive, native borders, aligned columns without monospace font distortion. |
| **Long Supplementary Information / Technical Logs** | **Collapsible Drawer** (`<details>` & `<summary>`) | Keeps chat clean and prevents mobile message scrolling fatigue while preserving full details. |
| **Real-Time Live AI Streaming** | **Ephemeral Draft** (`sendRichMessageDraft` with `<tg-thinking>`) | Smooth animated typing preview; native Stop button; zero spam in permanent history. |
| **Interactive In-Message App** | **HTML Widget** (`sendWidget`) | Small interactive HTML block inside the message. **Blocked for general bots in production since Nov 13, 2026** — use only on the test server; ship a Rich Message fallback. |
| **Private Reply to a Button Tap** | **Ephemeral Callback-Only Reply** (`sendRichMessage` with `ephemeral_message_parameters: {callback_query_id}` only) | Only the user who pressed the button sees it; no `chat_id` / `receiver_user_id` needed (Bot API 10.4). |
| **Quoting Part of a Rich Message** | **Reply with `quote_rich_texts`** (`ReplyParameters`) | Quote one or more rich texts, in order; max 32 texts, total ≤1,024 chars (Bot API 10.4). |
| **TON Address / Bank Card in Text** | **Plain text (auto-detected entity)** | `ton_address` and `bank_card_number` are auto-detected; suppress with `skip_entity_detection: true` if needed (Bot API 10.4). |
| **Final Verified Response** | **Persistent Message** (`sendRichMessage`) | Permanent record, supports native button grids and styled canvas elements. |
| **Progressive Task Lifecycle** | **In-Place Message Editing** (`editMessageText`) | Transforms state dynamically (e.g. `⏳ Processing...` → `✅ Order Confirmed`) without new message notifications. |
| **Visual Gallery / E-commerce Catalog** | **Carousel (`<tg-slideshow>`) or Grid (`<tg-collage>`)** | Swipeable media cards or compact photo grid embedded right into the article. |
| **Formulas / Scientific Derivations** | **Native LaTeX** (`<tg-math>`, `$...$`, `$$...$$`) | Crisp vector rendering of mathematical symbols and equations. |

---

## 3. The "Auto-Copy" (Tap-to-Copy) Mobile Pattern

On Telegram iOS and Android clients, tapping an inline monospace block (`<code>`) or preformatted block (`<pre>`) **instantly copies its content to the user's clipboard** without needing a long-press or selection handle.

### When to Apply:
- **Order IDs & Transaction Hashes:** `<code>#ORD-89214-X</code>`
- **Cryptocurrency Addresses:** `<code>0x71C...8976</code>`
- **API Keys & Authorization Tokens:** `<pre>sk-live-99824...</pre>`
- **Discount & Coupon Vouchers:** `<code>DISCOUNT2026</code>`
- **Postal Tracking Numbers & Phone Numbers:** `<code>TRK-987214-IR</code>`

### Best Practice Example:
```html
<p>سفارش شما با موفقیت ثبت شد. کد پیگیری (برای کپی لمس کنید):</p>
<p><code>TRK-99281-TEH</code></p>
```

---

## 4. Button Layout Ergonomics & Rules

### Mobile Touch Targets:
1. **1 Button per Row:** Use whenever button labels contain more than 15 characters, or for primary Call-to-Action (CTA) items:
   ```html
   <tg-button-row align="center">
     <tg-button type="callback_data" data="view_invoice" style="primary">💳 مشاهده فاکتور نهایی</tg-button>
   </tg-button-row>
   ```
2. **2 Buttons per Row:** Ideal for binary choices and balanced actions:
   ```html
   <tg-button-row align="center">
     <tg-button type="callback_data" data="approve" style="success">✅ تأیید</tg-button>
     <tg-button type="callback_data" data="reject" style="danger">❌ لغو</tg-button>
   </tg-button-row>
   ```
3. **3 to 4 Buttons per Row:** Only for compact numbers, pagination (`⬅️`, `1/5`, `➡️`), or short emojis.
4. **Maximum Limits:** Maximum **8 buttons per row** (official). No official limit on rows per message — the skill recommends at most 10 rows for readability (see SKILL.md Hard Rule 4).

### Button Style Guidelines:
- `primary`: Default bold/accent action (Submit, Pay, Continue).
- `success`: Positive confirmation (Approve, Complete, Pay).
- `danger`: Irreversible or negative actions (Delete, Cancel, Reject).
- `link`: Borderless text link — **strictly restricted to `type="callback_data"`**.

### 4.1. Action Bar (Bottom) vs. True Inline Button Decision Table

Telegram docs designate all `<tg-button>` tags as "In-text buttons", causing AI models to misplace action bars inside text paragraphs or wrongly assume `reply_markup` is monochrome. It is not — since Bot API 9.4 (Feb 9, 2026) `InlineKeyboardButton` and `KeyboardButton` take `style="primary" | "success" | "danger"` (see §4.2). Use this mapping:

| User Intent / Phrases | Recommended Layout | Tag & Placement Rule |
| :--- | :--- | :--- |
| **"دکمه شیشه‌ای"**, **"دکمه رنگی"**, **"دکمه‌ها پایین باشن"**, **"Action buttons"**, Confirmation/Cancel | **Behavior A: Action Bar (Bottom)** | Wrap inside `<tg-button-row align="center">` at the **very bottom of the message**. Zero trailing text, footers, or paragraphs below it. |
| **"دکمه داخل متن"**, **"کنار کلمه"**, **"Inline button"**, Contextual badge, Copy promo code in text | **Behavior B: True Inline Button** | Embed `<tg-button>` directly inside `<p>...</p>` alongside words. Keeps narrative flowing without row breaks. |
| **"دکمه رنگی"**, **"دکمه‌ها پایین باشن"**, coloured buttons below a *plain* message | **Behavior C: Styled `reply_markup`** | Plain `sendMessage` + `InlineKeyboardMarkup` with `style="primary" \| "success" \| "danger"` on each button (Bot API 9.4). Text on top, buttons detached below. No Rich canvas needed. |
| **Unstyled keyboard** for legacy clients (pre-Feb 2026) that ignore `style` | **Plain `reply_markup`** (no `style`) | Use only when the client is known to predate Bot API 9.4, or when colour is explicitly unwanted. |

---

### 4.2 Coloured Inline / Reply Keyboard buttons (Bot API 9.4, Feb 9, 2026)

**Correction, Dec 4, 2026:** earlier versions of this file called `reply_markup` "monochrome" / "legacy". Wrong. Official Bot API (`InlineKeyboardButton`): "`style` | String | *Optional*. Style of the button. Must be one of \"danger\" (red), \"success\" (green) or \"primary\" (blue)." The same field exists on `KeyboardButton`. Exactly one field other than `text`, `icon_custom_emoji_id`, and `style` must specify the button type, so `style` works with `callback_data` and with `url`.

```json
{"text": "📝 خلاصه tg_ir", "callback_data": "summary:tg_ir", "style": "primary"}
{"text": "🔗 باز کردن کانال", "url": "https://t.me/tg_ir", "style": "success"}
{"text": "🗑️ حذف کانال", "callback_data": "removechannel:tg_ir", "style": "danger"}
```

- **Renders only on clients released after Feb 9, 2026** — older clients show the button unstyled. Never rely on colour alone.
- **No HEX/RGB/CSS colour** in the Bot API — only the three named styles.
- **`icon_custom_emoji_id`** is independent of `style`; it needs Fragment-purchased usernames or a Premium bot owner.
- **Choose styled `reply_markup`** when the user wants coloured buttons below a plain message. **Choose the Rich Action Bar (§4.1, Behavior A)** when the message itself needs Rich canvas (tables, drawers, LaTeX, carousels). Colour alone never forces a Rich Message. Verified live Dec 4, 2026 with KlaussX_bot (`/channels` hub, plain `sendMessage` + styled `inline_keyboard`, accepted with no 400).

## 5. Decision Rule: Plain Message vs. Rich Message Canvas

When should an AI agent generate a standard message vs invoking the full Rich Message canvas?

```
Rule of Thumb:
- Length ≤ 3 lines AND no structured data:
  → Send standard text message or emoji reaction.
- Length > 3 lines OR contains:
  * Tables / Tabular comparisons
  * Financial receipts / Invoices / Dashboards
  * Interactive action buttons (only if the message ALSO needs tables/drawers/etc. — buttons alone → styled `reply_markup`, §4.2, no Rich canvas needed)
  * Multi-section articles with collapsible drawers (<details>)
  * Mathematical equations (LaTeX)
  * Live AI reasoning status (<tg-thinking>)
  → ALWAYS invoke Telegram Rich Message Canvas (sendRichMessage / sendRichMessageDraft).
```

---

## 6. Multilingual & RTL Considerations

### CJK (Chinese, Japanese, Korean) Alignment:
In traditional monospaced text, CJK characters and emojis are double-width (East Asian Wide), causing ASCII/Markdown tables to misalign.  
**Solution in Bot API 10.1+:** Use native HTML `<table bordered striped compact>` which completely eliminates monospace alignment issues across all scripts. If falling back to plain text, use bulleted lists instead.

### RTL (Persian, Arabic, Hebrew, Urdu):
- Always include `"is_rtl": true` in `InputRichMessage`.
- In RTL tables, column alignment defaults naturally to right. Use `align="center"` for numeric data and status tags.
- For mixed Persian/Latin text (e.g. IDs, English brand names), place English codes inside `<code>...</code>` to prevent directional text flips (BiDi glitches).
