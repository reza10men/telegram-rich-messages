// ============================================================================
// tgcloud/handlers/message.js — Incoming Message Handler
// ----------------------------------------------------------------------------
// Routing:
//   Telegram routes incoming updates to the matching handler in tgcloud/handlers/.
//   The default export is invoked with:
//     - arg1: The unwrapped payload (here, the Telegram Message object)
//     - arg2: The context object `ctx` (e.g. ctx.update.update_id)
//
// Hard constraints:
//   - Runtime has NO filesystem (no fs) and NO npm packages.
//   - Relative imports must include .js extension.
//   - Every db call is asynchronous — always use `await`.
// ============================================================================

import { api, db } from 'sdk';
import { sql } from 'sdk/db';
import { users } from '../schema.js';

export default async function (message, ctx) {
  const chatId = message.chat.id;
  const from = message.from;

  // Skip updates without sender info (e.g. channel posts routed to message)
  if (!from) return;

  // Upsert user profile in platform-managed SQLite
  await db.insert(users)
    .values({
      tgId: from.id,
      name: [from.first_name, from.last_name].filter(Boolean).join(' ') || 'Anonymous',
      lang: from.language_code || 'en',
    })
    .onConflictDoUpdate({
      target: users.tgId,
      set: {
        name: [from.first_name, from.last_name].filter(Boolean).join(' ') || 'Anonymous',
        updatedAt: sql`(unixepoch())`,
      },
    })
    .run();

  const text = (message.text || '').trim();

  // Command handling
  if (text === '/start') {
    await api.sendMessage({
      chat_id: chatId,
      text: `👋 Hello ${from.first_name || 'friend'}! Welcome to Telegram Serverless.\n\n` +
            `Your backend is executing inside a lightweight V8 isolate on Telegram's global infrastructure.`,
    });
    return;
  }

  if (text === '/me') {
    await api.sendMessage({
      chat_id: chatId,
      text: `👤 *User Info*\n` +
            `• ID: \`${from.id}\`\n` +
            `• Name: ${from.first_name}\n` +
            `• Language: ${from.language_code || 'n/a'}`,
      parse_mode: 'Markdown',
    });
    return;
  }

  // Echo reply
  await api.sendMessage({
    chat_id: chatId,
    text: `You said: "${text || '(non-text message)'}"\n(update ID: ${ctx.update?.update_id ?? 'n/a'})`,
  });
}
