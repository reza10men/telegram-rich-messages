// ============================================================================
// tgcloud/lib/rich.js — Telegram Rich Messages helpers for Telegram Serverless
// ----------------------------------------------------------------------------
// Drop this into a Serverless project's `lib/` folder and import it from your
// handlers and endpoints. It encodes the hard rules from SKILL.md §2 as code so
// a programmatically-built payload cannot silently violate them.
//
// Layout:
//   tgcloud/
//   ├─ lib/rich.js      ← this file
//   ├─ handlers/message.js
//   └─ schema.js
//
// Reminder: the runtime has NO filesystem and NO npm packages. Templates are
// functions in lib/, never files read from disk, and every db call is async.
// ============================================================================

import { api } from 'sdk';

// ── Limits (SKILL.md §2, rules 3 & 8) ───────────────────────────────────────
export const MAX_CHARS  = 32768;   // Telegram hard limit (UTF-8 chars)
export const SAFE_CHARS = 8000;    // beyond this, desktop clients truncate silently

// ── HTML escaping (SKILL.md §2 — inject only escaped values) ────────────────
// Serverless has no template engine guarding your markup. An un-escaped `<` in
// user data corrupts the document, and an injected `<tg-button url="...">` is a
// live phishing link inside your own message.
export const esc = (s) =>
  String(s ?? '').replace(/[&<>"]/g, (c) =>
    ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

// ── RTL detection (SKILL.md §2, rule 10) ────────────────────────────────────
// Persian, Arabic, Hebrew, Urdu. Mandatory for is_rtl — more critical here than
// in hand-authored content, because nothing human reviews a generated payload.
const RTL_CHARS = /[֐-׿؀-ۿ܀-ݏݐ-ݿﭐ-﷿ﹰ-﻿]/g;

export function needsRtl(text) {
  return (String(text).match(RTL_CHARS)?.length ?? 0) > 10;
}

// ── Payload validation (SKILL.md §2) ────────────────────────────────────────
/**
 * Validate content destined for a Rich Message.
 * @throws {Error} on a violation that would produce HTTP 400 or broken rendering.
 */
export function assertRichContent(content, { type = 'html', isDraft = false } = {}) {
  const chars = [...String(content)].length;          // code points, not UTF-16 units
  if (chars > MAX_CHARS) {
    throw new Error(`Rich content is ${chars} chars, over the ${MAX_CHARS} hard limit (rule 3)`);
  }
  if (chars > SAFE_CHARS) {
    console.warn(`[rich] ${chars} chars exceeds the ${SAFE_CHARS} safe threshold — wrap supplementary content in <details> to avoid desktop truncation (rule 3)`);
  }

  // Rule 2: <tg-thinking> is drafts-only.
  if (!isDraft && /<tg-thinking>/i.test(content)) {
    throw new Error('<tg-thinking> is permitted only in sendRichMessageDraft, never in sendRichMessage (rule 2)');
  }

  // Rule 4: never standard web <button>.
  if (/<button[\s>/]/i.test(content)) {
    throw new Error('Use <tg-button> inside <tg-button-row>, never a standard web <button> (rule 4)');
  }

  // Rule 6: style="link" is strictly restricted to type="callback_data".
  for (const [tag] of String(content).matchAll(/<tg-button\b[^>]*>/gi)) {
    const type  = tag.match(/\btype="([^"]*)"/)?.[1];
    const style = tag.match(/\bstyle="([^"]*)"/)?.[1];
    if (style === 'link' && type !== 'callback_data') {
      throw new Error(`style="link" is valid only on type="callback_data" — found type="${type}" (rule 6)`);
    }
  }

  // Rule 3 + 1: exactly ONE of html | markdown | blocks, so type is single-valued.
  if (!['html', 'markdown'].includes(type)) {
    throw new Error(`type must be "html" or "markdown"; for blocks, call api.sendRichMessage directly (rule 1)`);
  }

  // Rule 8: boolean table attributes only, and max 20 columns.
  if (type === 'html') {
    if (/<table(?![^>]*\bbordered\b)[^>]*>/i.test(content)) {
      console.warn('[rich] <table> without `bordered` — use boolean attributes: <table bordered striped compact> (rule 8)');
    }
    for (const [row] of String(content).matchAll(/<tr\b[\s\S]*?<\/tr>/gi)) {
      const cols = (row.match(/<(?:td|th)\b/gi) ?? []).length;
      if (cols > 20) console.warn(`[rich] table row has ${cols} columns, over the 20-column maximum (rule 8)`);
    }
  }
  return chars;
}

// ── InputRichMessage builder (SKILL.md §4) ──────────────────────────────────
export function rich(content, { type = 'html', isRtl, isDraft = false, skipEntityDetection = false } = {}) {
  assertRichContent(content, { type, isDraft });

  const msg = { is_rtl: isRtl ?? needsRtl(content) };
  msg[type] = content;                                   // single-mode payload (rule 1)
  if (skipEntityDetection) msg.skip_entity_detection = true;
  return msg;
}

// ── Senders ─────────────────────────────────────────────────────────────────

/** sendRichMessage — permanent message. Throws BotApiError on failure. */
export async function sendRich(chatId, content, opts = {}) {
  return api.sendRichMessage({
    chat_id: chatId,
    rich_message: rich(content, opts),
    disable_notification: opts.silent ?? false,
    protect_content: opts.protect ?? false,
    ...(opts.threadId ? { message_thread_id: opts.threadId } : {}),
  });
}

/** sendRichMessageDraft — ephemeral 30s preview. <tg-thinking> is legal here only. */
export async function sendDraft(chatId, draftId, content, opts = {}) {
  return api.sendRichMessageDraft({
    chat_id: chatId,
    draft_id: draftId,
    rich_message: rich(content, { ...opts, isDraft: true }),
    can_stop: opts.canStop ?? true,
    keep_on_stop: opts.keepOnStop ?? true,
  });
}

/**
 * Stream a sequence of partial documents into one animated draft, then persist.
 * Reusing a single draft_id is what produces the smooth animation.
 * Drafts are ephemeral (rule 7) — the final sendRichMessage is not optional.
 */
export async function streamRich(chatId, draftId, chunks, finalize = {}) {
  let latest = '';
  for await (const partial of chunks) {
    latest = partial;
    await sendDraft(chatId, draftId, latest, finalize).catch((e) =>
      console.warn('[rich] draft update dropped:', e.description ?? e.message));
  }
  // Strip thinking before persisting (rule 2).
  const finalHtml = latest.replace(/<tg-thinking>[\s\S]*?<\/tg-thinking>/gi, '');
  return sendRich(chatId, finalHtml, finalize);
}

// ── Level 0: reactions (references/decision_matrix.md) ──────────────────────
export async function react(chatId, messageId, emoji = '👍') {
  return api.setMessageReaction({
    chat_id: chatId,
    message_id: messageId,
    reaction: [{ type: 'emoji', emoji }],
  });
}

// ── Templates ───────────────────────────────────────────────────────────────
// lib/ replaces scripts/templates/ — a template is a function, not a file.

export const invoice = ({ id, items, total }) => `
<h1>🧾 Official Invoice #<code>${esc(id)}</code></h1>
<p>Dear customer, your order has been registered and verified successfully.</p>
<table bordered striped compact>
  <caption>Order Summary &amp; Breakdown</caption>
  <tr>
    <th align="center">#</th>
    <th align="left">Item Description</th>
    <th align="center">Qty</th>
    <th align="right">Amount</th>
  </tr>
  ${items.map((it, i) => `<tr>
    <td align="center">${i + 1}</td>
    <td>${esc(it.title)}</td>
    <td align="center">${esc(it.qty ?? 1)}</td>
    <td align="right">$${esc(it.amount)}</td>
  </tr>`).join('')}
  <tr>
    <td colspan="3" align="left"><b>Total Charged:</b></td>
    <td align="right"><b>$${esc(total)}</b></td>
  </tr>
</table>
<details>
  <summary>ℹ️ Delivery &amp; Activation Instructions</summary>
  <ul>
    <li>The subscription is provisioned automatically to your Telegram ID.</li>
    <li>No phone number or account password is ever required.</li>
  </ul>
</details>
<hr/>
<tg-button-row align="center">
  <tg-button type="url" style="success" url="https://t.me/Shop_Bot?start=order_${esc(id)}">📦 Track My Order</tg-button>
  <tg-button type="copy_text" style="primary" text="${esc(id)}">📋 Copy Invoice ID</tg-button>
</tg-button-row>
<footer>Enterprise Digital Services — Instant Cloud Delivery</footer>`;

export const rates = ({ syncedAt, rows }) => `
<h2>⚡️ Live Market Exchange Rates</h2>
<p>Last synced: <tg-time unix="${Math.floor(syncedAt.getTime() / 1000)}" format="wDT">just now</tg-time></p>
<table bordered compact striped>
  <caption>24-Hour Spot Prices &amp; Price Action</caption>
  <tr><th align="center">Asset</th><th align="right">Price (USD)</th><th align="center">24h Change</th></tr>
  ${rows.map((r) => `<tr>
    <td>${esc(r.asset)}</td>
    <td align="right">${esc(r.price)}</td>
    <td align="center">${r.change >= 0 ? '🟢 +' : '🔴 '}${esc(r.change)}%</td>
  </tr>`).join('')}
</table>
<footer>Automated Market Feed — Real-Time Liquidity Pool</footer>`;
