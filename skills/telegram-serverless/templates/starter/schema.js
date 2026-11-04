// ============================================================================
// tgcloud/schema.js — Platform-managed SQLite Schema
// ----------------------------------------------------------------------------
// Rules:
// 1. Exactly ONE schema file at tgcloud/schema.js.
// 2. Tables are exported as named constants.
// 3. Deploying code (`tgcloud push`) NEVER modifies the live database schema.
//    Apply schema changes explicitly using `npx tgcloud migrate`.
// 4. NO FOREIGN KEYS: PRAGMA foreign_keys is OFF. .references() and foreignKey()
//    will throw at declaration time. Model relations via plain integer IDs.
// 5. Modes: 'boolean' (0/1), 'json' (JSON string), 'timestamp' (unix s -> Date).
// ============================================================================

import { table, integer, text, boolean, json, index, sql } from 'sdk/db';

/**
 * Users table storing bot interactions and user profile state.
 */
export const users = table('users', {
  id:        integer('id').primaryKey({ autoIncrement: true }),
  tgId:      integer('tg_id').unique(),
  name:      text('name').notNull(),
  lang:      text('lang').default('en'),
  isAdmin:   boolean('is_admin').default(false),
  prefs:     json('prefs'),
  createdAt: integer('created_at', { mode: 'timestamp' }).default(sql`(unixepoch())`),
  updatedAt: integer('updated_at', { mode: 'timestamp' }).default(sql`(unixepoch())`),
}, (t) => ({
  tgIdIdx:    index('idx_users_tg_id').on(t.tgId),
  createdIdx: index('idx_users_created').on(t.createdAt),
}));
