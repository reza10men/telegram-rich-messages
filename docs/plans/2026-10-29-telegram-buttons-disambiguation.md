# Feature Implementation Plan: Telegram Buttons Disambiguation (Action Bar vs Inline)

> **File Path:** `docs/plans/2026-10-29-telegram-buttons-disambiguation.md`  
> **Status:** Approved & Completed
> **Correction 2026-12-04:** Gap 3 and the "monochrome `reply_markup`" claim in this plan are WRONG. Bot API 9.4 (Feb 9, 2026) added `style` (`primary` / `success` / `danger`) to `InlineKeyboardButton` and `KeyboardButton` (official docs, `core.telegram.org/bots/api#inlinekeyboardbutton`). `reply_markup` buttons CAN be coloured; the loss when falling back from Rich is the Rich canvas (tables, drawers, …), not colour. Fixed in `SKILL.md` §6.1, `references/decision_matrix.md` §4.2, `references/troubleshooting.md` §10–11, `references/api_reference.md`. This plan is kept as history — do not re-apply its monochrome claim.

> **Target Modules:** 
> - `skills/telegram-rich-messages/SKILL.md`
> - `skills/telegram-rich-messages/references/decision_matrix.md`
> - `skills/telegram-rich-messages/references/troubleshooting.md`
> - `skills/telegram-rich-messages/references/api_reference.md`
> - `docs/Rich Messages.md`
> - `CLAUDE.md` & mirrored files in `.claude/skills/`
> **Sensible Default Choice:** Formalize the dual architectural taxonomy of `<tg-button>` into official rules, agent prompt decision tables, and troubleshooting anti-patterns across skill documentation and specs without breaking existing converter validation logic.

---

## 1. Executive Summary & Intent
- **Goal:** Resolve the widespread AI model confusion stemming from Telegram's official naming ("In-text buttons" for all `<tg-button>` tags) by formalizing two strictly distinct behavioral modes:
  1. **Behavior A — Bottom Action Bar (دکمه‌های شیشه‌ای رنگی انتهای پیام):** `<tg-button-row>` placed strictly at the bottom of the canvas, functioning as a clean modern action bar with colored styles (`success`, `danger`, `primary`), with NO trailing text or footers.
  2. **Behavior B — True In-Text Buttons (دکمه‌های واقعاً درون‌متنی و چیپ):** `<tg-button>` embedded directly inside `<p>` paragraphs alongside text, acting as inline action badges or borderless links (`style="link"`).
- **Disambiguation with `reply_markup` — CORRECTED 2026-12-04:** The original plan said models must never downgrade to monochromatic `reply_markup`. That was wrong: since Bot API 9.4 `reply_markup` buttons CAN be coloured (`style="primary|success|danger"`). Document the real choice instead: Rich Action Bar when the message needs Rich canvas, styled `reply_markup` when the user wants coloured buttons below a plain message.
- **Out of Scope (Anti-Goals):**
  - Modifying the underlying Telegram Bot API specification or altering `converter.py` AST parser rules (the validator already supports both `<tg-button-row>` and `<p>`).
  - Introducing third-party CSS or non-native tags.

---

## 2. Code Reconnaissance & Audit Findings
- **Existing Files Inspected:**
  - `skills/telegram-rich-messages/SKILL.md` (Section 5 & 6)
  - `skills/telegram-rich-messages/references/decision_matrix.md` (Section 4)
  - `skills/telegram-rich-messages/references/troubleshooting.md` (Section 2 & 3)
  - `skills/telegram-rich-messages/references/api_reference.md` (Section 7)
  - `skills/telegram-rich-messages/scripts/converter.py` (lines 108–144)
  - `docs/Rich Messages.md` (Section 3.3 & Tag reference)
  - `CLAUDE.md` (Section: Strict Formatting Rules)
- **Reused Utilities & Parsers:**
  - `skills/telegram-rich-messages/scripts/converter.py` already permits `<tg-button>` in `<tg-button-row>` or `<p>`. No validator refactoring needed.
- **Identified Gaps & Confusions:**
  - **Gap 1 (Telegram Nomenclature Misleading):** Official Telegram API docs title section 5 as `In-text buttons` for all `<tg-button>`, misleading LLMs into thinking that putting buttons in `<tg-button-row>` makes them "inline within paragraphs".
  - **Gap 2 (Footer Pollution Anti-Pattern):** LLMs putting `<tg-button-row>` midway through the document and placing `<footer>` or summary `<p>` below it, ruining the card/action bar aesthetics.
  - **Gap 3 (Unintentional Fallback to `reply_markup`) — CORRECTED 2026-12-04:** When users request "دکمه جدا از متن" or "شیشه‌ای", LLMs frequently fall back to `reply_markup.inline_keyboard`. The original text claimed this loses color styles — that was wrong: since Bot API 9.4 `reply_markup` buttons CAN be coloured (`style="primary|success|danger"`). What is lost is the Rich canvas (tables, drawers, …), not colour.
  - **Gap 4 (Lack of Inline Flow Examples):** Missing concrete patterns for Behavior B (e.g. inline copy text button, inline contextual trigger).

---

## 3. Blast Radius & Downstream Dependencies
- **Files Importing / Calling This Module:**
  - Prompt engineers and AI agents referencing `telegram-rich-messages`.
  - Bot developers using templates in `scripts/templates/`.
  - Telegram Serverless handlers in `skills/telegram-serverless/`.
- **Breaking Change Risk:** **Zero / Completely Backward-Compatible**.
  - No existing tag syntax is deprecated or changed.
  - Clarifies semantic structure and guides LLM prompt generation without breaking Telegram Bot API payloads.
- **Mitigation Strategy:**
  - Keep `converter.py` validations unchanged.
  - Update all documentation symmetrically in both `skills/` and `.claude/skills/`.
  - Re-run `package.py` to regenerate distribution zip archives in `dist/`.

---

## 4. Sensible Defaults & Technical Approaches

| Approach | Pros | Cons | Decision |
| :--- | :--- | :--- | :--- |
| **A: Dual-Taxonomy Specification & Intent Table (Selected Default)** | Permanently fixes LLM confusion; establishes crystal-clear rules for both Action Bar and Inline; adds Persian & English prompt trigger mappings; zero code breakage. | Requires updates across 5 documentation & reference files. | **Selected (Sensible Default)** |
| **B: Enforce Single Pattern Only (Action Bar only)** | Simple rule. | Destroys Telegram Bot API 10.1+ native support for true inline paragraph buttons (`<p><tg-button></tg-button></p>`). | Rejected |
| **C: Only Update Persian `Rich Messages.md`** | Quickest to write. | LLM prompts reading English `SKILL.md` or `decision_matrix.md` remain prone to hallucinations. | Rejected |

---

## 5. UI Layout & ASCII Wireframes

### Layout A: Bottom Action Bar (دکمه‌های شیشه‌ای انتهای پیام)
*Used for:* Forms, confirmations, dashboards, invoices, shops, general bot actions.
```text
┌────────────────────────────────────────────────────────┐
│ 🧾 صورتحساب سفارش #98214                               │
├────────────────────────────────────────────────────────┤
│ نام کالا: اشتراک ۱ ماهه ویژه                           │
│ مبلغ قابل پرداخت: ۲۵۰,۰۰۰ تومان                        │
├────────────────────────────────────────────────────────┤
│ (پایین‌ترین نقطه پیام — بدون هیچ فوتر یا متن بعدی)       │
│                                                        │
│  [  ✅ پرداخت و فعال‌سازی  ] (style="success" - سبز)     │
│  [     ❌ انصراف از خرید   ] (style="danger"  - قرمز)    │
└────────────────────────────────────────────────────────┘
```

### Layout B: True In-Text Inline Button (دکمه‌های تعبیه‌شده درون متن)
*Used for:* Contextual actions, inline copy codes, micro-actions next to words.
```text
┌────────────────────────────────────────────────────────┐
│ برای فعال‌سازی هدیه، کد [ 📋 OFF50 ] را کپی کنید و در   │
│ بخش تنظیمات حساب وارد فرمایید. در صورت نیاز به راهنمایی│
│ می‌توانید [ 💬 تماس فوری ] با کارشناس را لمس کنید.    │
└────────────────────────────────────────────────────────┘
```

---

## 6. Structural & Intent Decision Matrix for Agents

| User Query / Intent (عبارت کاربر) | Selected Behavior | Structural Implementation | Style & Colors |
| :--- | :--- | :--- | :--- |
| «دکمه شیشه‌ای»، «دکمه رنگی»، «دکمه‌ها پایین باشن»، «جدا از متن»، «دکمه تایید/لغو» | **Behavior A: Action Bar (انتهای پیام)** | قرار دادن منحصراً در `<tg-button-row align="center">` در **پایین‌ترین نقطه پیام** بدون هیچ متن یا فوتری پس از آن | `success` (سبز), `primary` (آبی), `danger` (قرمز) |
| «دکمه داخل متن»، «کنار کلمه»، «وسط جمله»، «دکمه کپی کد در متن» | **Behavior B: Inline Button (درون‌متنی)** | قرار دادن مستقیم `<tg-button>` داخل تگ `<p>` یا چسبیده به کلمات | `style="link"` (فقط برای callback) یا کپسول‌های رنگی کوچک |
| «کیبورد شیشه‌ای معمولی»، «ریپلای مارک‌آپ»، «دکمه رنگی جدا زیر پیام ساده» | **Styled `reply_markup`** — درست وقتی دکمه رنگی جدا زیر پیام ساده می‌خواهیم | استفاده از `reply_markup: { inline_keyboard: [...] }` با `style` روی هر دکمه | رنگی با `style` (`primary` / `success` / `danger`، از Bot API 9.4؛ فقط کلاینت‌های بعد از ۹ فوریه ۲۰۲۶) |

---

## 7. File Changes Matrix

| Action | File Path | Scope of Change |
| :--- | :--- | :--- |
| **Modify** | `skills/telegram-rich-messages/SKILL.md` | Add dedicated Section 6.1 defining Behavior A (Action Bar) & Behavior B (True Inline) + Anti-Hallucination rule. |
| **Modify** | `skills/telegram-rich-messages/references/decision_matrix.md` | Add Section 4.1 "Action Bar vs. In-Text Button Ergonomics & User Intent Mapping". |
| **Modify** | `skills/telegram-rich-messages/references/troubleshooting.md` | Add troubleshooting item: "AI Hallucination: Conflating 'In-Text' Nomenclature with Mid-Document Placement". |
| **Modify** | `docs/Rich Messages.md` | Add comprehensive Persian documentation for Behavior A and Behavior B with exact examples and anti-patterns. |
| **Modify** | `CLAUDE.md` | Update "In-Text Buttons" guideline to explicitly document the dual behavior. |
| **Sync** | `.claude/skills/telegram-rich-messages/*` | Mirror updates to `.claude/` for Claude Code compatibility. |
| **Execute** | `package.py` | Rebuild distribution archives in `dist/`. |

---

## 8. Step-by-Step Execution Checklist

> **Note for `unlazy`:** Update `- [ ]` to `- [x]` directly in this file as each step completes.

### Task 1: Update Core Specification & Decision Matrix
- [x] **Step 1.1:** Edit `skills/telegram-rich-messages/SKILL.md` with Behavior A (Bottom Action Bar) and Behavior B (True Inline Button) definitions and golden placement rules.
- [x] **Step 1.2:** Edit `skills/telegram-rich-messages/references/decision_matrix.md` with the Intent Mapping Table (Persian & English triggers).
- [x] **Step 1.3:** Edit `skills/telegram-rich-messages/references/troubleshooting.md` adding diagnostic note for the Telegram official documentation naming quirk.

### Task 2: Update Persian Documentation & Root Guidelines
- [x] **Step 2.1:** Edit `docs/Rich Messages.md` with full Persian explanations, ASCII representations, and dual-mode code snippets.
- [x] **Step 2.2:** Update `CLAUDE.md` strict formatting bullet point for buttons.

### Task 3: Mirror & Package
- [x] **Step 3.1:** Mirror modified files into `.claude/skills/telegram-rich-messages/`.
- [x] **Step 3.2:** Run `converter.py` to validate templates and sample syntax.
- [x] **Step 3.3:** Run `python package.py` to rebuild `.zip` packages in `dist/`.
