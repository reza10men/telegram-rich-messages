# Telegram Serverless — Backend Hosting Reference (CLI 0.2.0+, Oct 2026)

> Authoritative engineering reference for deploying bot backends, Rich Message pipelines, Mini App endpoints, and persistent databases directly onto Telegram's own infrastructure — no VPS, no containers, no webhook wiring.
> Source specification: <https://core.telegram.org/bots/serverless> (machine-readable copy: `/bots/serverless.md`).

---

## 1. What Telegram Serverless Is

Telegram Serverless runs your bot's backend **on Telegram's own infrastructure**. You write plain JavaScript ES modules, deploy them with one command, and Telegram executes them in a fast, isolated V8 sandbox sitting directly beside the Bot API and a built-in SQLite database. There is no machine to rent, patch, or monitor, and nothing to keep always-on.

| Property | Legacy Bot Hosting (VPS / cloud function / hosting panel) | Telegram Serverless |
| :--- | :--- | :--- |
| **Infrastructure** | You provision, patch, monitor, and scale a machine | None — code runs on demand and scales automatically |
| **Bot API access** | You manage the token and HTTP client yourself | Built in as `api`, credentials wired up for you |
| **Database** | You run and back up an external store | Per-bot SQLite, available as `db` out of the box |
| **Outbound HTTP** | You install a client library | Built in as `fetch` |
| **Webhook** | You host an HTTPS endpoint and call `setWebhook` | Platform-managed; kept in sync with your deployed handlers |
| **Deployment** | SSH, git pull, process manager, rolling restart | `npx tgcloud push` (atomic batch) |
| **Runtime dependencies** | `node_modules`, lockfiles, OS packages | None — one SDK, no npm packages at runtime |
| **Cold start** | Container / runtime bootstrap | Lightweight V8 isolate near Telegram's systems |

### The Mental Model

You work in exactly three places, and they map cleanly onto each other:

| Where | What lives there |
| :--- | :--- |
| **Your project folder** | JavaScript modules — schema, shared code, update handlers, Mini App endpoints — plus the Mini App front-end, if you have one |
| **The cloud** | The deployed copy of those modules, your bot's database, and the Mini App's hosted files |
| **The `tgcloud` CLI** | The bridge — it shows you differences and syncs them |

You never SSH into anything. You edit files locally, run `npx tgcloud push`, and the platform handles traffic. The database persists between invocations.

### Where the Rich Message Engine Lives Now

This is the operational consequence for this project: **the Python toolkit in `scripts/` was built for local/CI-driven publishing, where you own a long-running process and a Bot API token.** Telegram Serverless replaces that entire tier with a managed one. On Serverless:

- `scripts/publish.py` and `scripts/converter.py` still apply — as **authoring and pre-flight validation** tools, and for ad-hoc/CI sends against `api.telegram.org`.
- The **production send path becomes `api.sendRichMessage(...)` called from a handler or endpoint**, using the same `rich_message` payload this project's rules already define.
- The hard rules in `SKILL.md` §2 are unchanged — they are payload-level constraints, independent of who calls the API.

See §10 below for the Serverless-native equivalent of the Python publisher.

---

## 2. Prerequisites & Enabling Serverless

1. **Node.js 18 or newer** installed locally.
2. **A bot registered with @BotFather.**
3. **Serverless switched ON for that bot:** in @BotFather open your bot → **Serverless** → turn it on.

Step 3 is mandatory and non-obvious. It activates the feature for that specific bot and unlocks:

- the **CLI access token**,
- **Handlers**,
- **Library**,
- **Database**.

Without it, the CLI has nothing to attach to. The CLI token (`app<id>:<secret>`) is **a separate credential from the bot's Bot API token** — do not conflate them.

---

## 3. Project Anatomy

A Serverless project is an ordinary folder under version control. Everything the platform runs sits inside one `tgcloud/` directory; the rest of the project root is yours.

```
example_bot/
├─ tgcloud/                  # the deployed part — nothing else is
│  ├─ handlers/              # update handlers — FLAT, one level only
│  │  ├─ message.js
│  │  └─ callback_query.js
│  ├─ endpoints/             # functions your Mini App calls — FLAT, one level only
│  │  └─ getProfile.js
│  ├─ lib/                   # shared modules; subdirectories ALLOWED
│  │  ├─ reply.js
│  │  └─ internal/util.js
│  └─ schema.js              # database schema — ONE file
├─ .tgcloud/                 # CLI state, git-ignored
├─ docs/tgcloud-sdk.md       # SDK reference (scaffolded)
├─ AGENTS.md                 # orientation for AI coding assistants
├─ package.json
└─ tgcloud.jsonc             # project config (Mini App / static hosting)
```

### The Four Kinds of Code

| Path | Role | Rules |
| :--- | :--- | :--- |
| `schema.js` | Database tables, as named exports using the schema DSL | Exactly one file; deployed as a module but **deploying never changes the DB** — see §7 |
| `lib/` | Shared code imported from anywhere (helpers, data access, integrations) | The **only** directory that may contain subdirectories; never invoked directly by the platform |
| `handlers/` | Entry points — one file per Telegram update type | **Flat**, no subdirectories |
| `endpoints/` | The server side of your Mini App — called by name from the front-end | **Flat**, no subdirectories |

### Handler Routing

Telegram routes each incoming update to the matching handler file and calls its **default export**:

| File | Handles |
| :--- | :--- |
| `handlers/message.js` | New incoming messages |
| `handlers/inline_query.js` | New incoming inline queries |
| `handlers/callback_query.js` | New incoming callback queries |
| `…` | Any other Bot API update type |

**An update type is handled only if its handler file exists and is non-empty.** With no `handlers/<type>.js` — or an empty one — updates of that type are silently ignored and nothing runs. This is deliberate: leaving out handlers you don't need means Telegram never spins up your code for updates you'd discard anyway.

Scaffold one with `npx tgcloud add handlers/<type>`.

### What Gets Deployed

`npx tgcloud push` gathers **every `.js` file** under `schema.js`, `lib/`, `handlers/`, and `endpoints/` and sends that exact set as the project's module space — plus the Mini App's build folder if `tgcloud.jsonc` names one.

- Anything present in the cloud but absent from your project is **removed** — the deployed state mirrors your folder, deletions included.
- Nothing outside `tgcloud/` is deployed as code.
- A `.js` file inside `tgcloud/` that isn't in one of the four locations (`tgcloud/util.js`, `tgcloud/helpers/x.js`) is **flagged** so it doesn't silently go undeployed.
- Markdown, dotfiles, and `.tgcloud/` are never deployed as modules.

Module names are relative to `tgcloud/`: `tgcloud/handlers/message.js` is the module `handlers/message`.

> **Upgrading:** projects created before CLI 0.2.0 kept `schema.js`, `lib/`, and `handlers/` at the project root. Run `npx tgcloud upgrade` once to move them into `tgcloud/`.

---

## 4. The Module System

At runtime a module can see **exactly two things**: the platform SDK and the other modules in your project. That is the complete list.

```js
// tgcloud/handlers/message.js
import { users } from '../schema.js';              // the schema module
import { addItem } from '../lib/cart.js';          // a lib module
import { format } from '../lib/internal/fmt.js';   // nested lib module
import { db, api, fetch } from 'sdk';              // the platform SDK

// tgcloud/lib/cart.js
import { format } from './internal/fmt.js';        // a neighbour
import { users } from '../schema.js';
```

```js
import { users } from '../schema';       // ❌ add the .js extension
import config from '../../config.js';    // ❌ outside tgcloud/
import { z } from 'zod';                 // ❌ no npm packages
```

### Hard Constraints

| Constraint | Detail |
| :--- | :--- |
| **Relative imports must end in `.js`** | `from '../schema.js'`, never `from '../schema'` |
| **Imports cannot leave `tgcloud/`** | `'../../config.js'` will not resolve |
| **No npm packages** | Not `zod`, not `axios`, not `date-fns` — nothing |
| **No filesystem** | No `fs`, no reading files at runtime |
| **No network except `fetch`** | And `fetch` comes from the SDK, not the platform global |
| **Module-name imports also work** | `from 'lib/cart'` (no extension), but **prefer relative imports** — they're what your editor understands for jump-to-definition, autocomplete, and rename |

The SDK is available as `sdk` and its submodules `sdk/db`, `sdk/api`, `sdk/fetch`.

---

## 5. Handlers

A handler is a module in `handlers/` whose default export the platform invokes when a matching update arrives.

```js
// handlers/message.js
import { api } from 'sdk';

export default async function (message) {
  await api.sendMessage({
    chat_id: message.chat.id,
    text: `You said: ${message.text ?? '(no text)'}`,
  });
}
```

- **First argument — the unwrapped payload.** The platform unwraps the Telegram `Update` for you: `handlers/message.js` receives the `Message` (`update.message`), `handlers/callback_query.js` the `CallbackQuery`, and so on. This is a real convenience — you do not inspect `update.message` vs `update.callback_query` yourself.
- **Second argument — `ctx`.** A per-invocation context carrying the raw `Update` as `ctx.update`. Reach for it when you need something outside the payload, such as `update_id`.
- Handlers may be async (usually are) and may return a value.

### Testing Without Deploying

```bash
npx tgcloud run handlers/message '{ chat: { id: 1 }, text: "hi" }'
npx tgcloud run handlers/message '{ chat: { id: 1 }, text: "hi" }' --ctx '{ update: { update_id: 1 } }'
```

The argument is the payload your handler receives, in **JSON5** (so you can skip quoting keys). The command runs against your **local files** and prints `console.*` output, the return value, and elapsed time. This is the tightest iteration loop — no deploy, no waiting for a real message.

---

## 6. Endpoints (Mini App Backend)

An endpoint is a module in `endpoints/` that your Mini App calls. It is the place for anything the front-end can't do on its own: reading and writing the database, calling the Bot API, or talking to outside services with your secrets.

```js
// endpoints/getProfile.js
import { db, EndpointError } from 'sdk';
import { eq } from 'sdk/db';
import { profiles } from '../schema.js';

export default async function (input, ctx) {
  const user = ctx.initData.user;
  const profile = await db.select().from(profiles).where(eq(profiles.userId, user.id)).get();
  if (!profile) throw new EndpointError('Profile not found', { userId: user.id });
  return profile;
}
```

### Signature & Trust Model

- **First argument — `input`.** The JSON object the Mini App sent. Must be a plain object.
- **Second argument — `ctx.initData`.** The Mini App's init data (`user`, `chat`, `start_param`, `auth_date`, …), **already verified by the platform**. Same shape as `Telegram.WebApp.initDataUnsafe` on the client, but here you can trust it.

**A call without valid init data is rejected with 401 before your code runs**, so `ctx.initData.user` really is the person who opened your Mini App. Endpoints can only be called this way — from your bot's Mini App, by a Telegram user — so there is no public API to protect and no login to build.

- **Return value** is sent back as JSON.
- **Refusing a call:** `throw new EndpointError(description, parameters?)`. The Mini App receives the description and the `parameters` object verbatim — put a machine-readable code in there (`{ code: 'OUT_OF_STOCK' }`) if the front-end needs to branch.
- **Any other exception** is reported to the client as a generic internal error; the real message goes only to your logs, so internals never leak.

### Calling from the Mini App

The `Telegram.WebApp.Serverless.call` API is part of the official Mini Apps SDK, `telegram-web-app.js` — the script your Mini App already includes. It sends init data for you.

```js
Telegram.WebApp.Serverless.call('getProfile', { lang: 'en' }, function (err, profile) {
  if (err) {
    // err.message    — the description
    // err.parameters — what your EndpointError carried
    if (err.type === 'ENDPOINT_ERROR') showMessage(err.message);
    return;
  }
  render(profile);
});

// input is optional:
Telegram.WebApp.Serverless.call('getProfile', callback);
```

| `err.type` | Meaning |
| :--- | :--- |
| `'ENDPOINT_ERROR'` | Your endpoint threw an `EndpointError` |
| `'UNAUTHORIZED'` | Init data missing or invalid — the platform refused before your code ran |
| Other | The platform refused the call or your endpoint failed unexpectedly |

**Naming:** endpoint names are identifier-like — letters, digits and `_`, not starting with a digit (`getProfile`, `place_order`). Scaffold with `npx tgcloud add endpoints/<name>`.

**Local testing with a fabricated user:**

```bash
npx tgcloud run endpoints/getProfile '{}' --ctx '{ initData: { user: { id: 1, first_name: "Ann" } } }'
```

`run` does **not** verify `ctx` — you're testing your logic, not the platform's checks.

---

## 7. The Database

Every bot gets its own **SQLite-backed database** that persists between invocations and is available to every module through `db`.

> **If you know Drizzle ORM, you already know this API.** The column builders, `select().from().where()`, the operators, `onConflictDoUpdate`, `.returning()`, and the `sql` tag behave the way you expect. Only a few platform specifics differ — most notably **no foreign keys**.

### Declaring Tables

Tables are **named exports** in `schema.js`. Calling `table()` builds a description at load time — **it does not touch the database**. The platform discovers exported tables when you deploy `schema.js` and migrates to match.

```js
import { table, integer, text, boolean, json, index, sql } from 'sdk/db';

export const users = table('users', {
  id:      integer('id').primaryKey({ autoIncrement: true }),
  tgId:    integer('tg_id').unique(),
  name:    text('name').notNull(),
  lang:    text('lang').default('en'),
  isAdmin: boolean('is_admin').default(false),
  prefs:   json('prefs'),
  created: integer('created_at', { mode: 'timestamp' }).default(sql`(unixepoch())`),
}, (t) => ({
  createdIdx: index('idx_users_created').on(t.created),
}));
```

**`table(name, columns, extras?)`**
- `name` — the SQL table name.
- `columns` — a map of JS property → column definition.
- `extras` — optional callback `(t) => ({ … })` where `t` exposes the columns; declare indexes and table-level constraints here.

The column-name argument is optional — omit it and the JS key is used.

### Column Types

| Factory | SQLite type | Notes |
| :--- | :--- | :--- |
| `text()` | TEXT | |
| `integer()` | INTEGER | |
| `real()` | REAL | alias `float()` |
| `numeric()` | NUMERIC | |
| `blob()` | BLOB | reads/writes `Uint8Array` |
| `boolean()` | INTEGER | stored 0/1, read as `true`/`false` |
| `json()` | TEXT | auto `JSON.stringify` / `JSON.parse` |

### Modes — Encoding vs Storage

`mode` controls how values convert between SQLite and JavaScript, **independently of the column's storage type**.

| `mode` | Stored as | JS value |
| :--- | :--- | :--- |
| `boolean` | INTEGER 0/1 | boolean |
| `json` | TEXT (JSON) | any object/array |
| `timestamp` | INTEGER (unix seconds) | `Date` |
| `timestamp_ms` | INTEGER (unix ms) | `Date` |
| `bytes` | BLOB | `Uint8Array` |

`boolean()` and `json()` are shorthands for `integer(name, { mode: 'boolean' })` and `text(name, { mode: 'json' })`. A `blob()` reads and writes a `Uint8Array` — the runtime has **no Node `Buffer`** (and `Buffer` is a `Uint8Array` subclass, so this is the portable base type). Because mode governs encoding only, `blob('col', { mode: 'json' })` is the BLOB counterpart of `json()` — the same JSON encoding kept in a BLOB column rather than TEXT.

### Column Modifiers

```js
integer('id').primaryKey({ autoIncrement: true })
text('name').notNull()
text('tg').unique()
text('lang').default('en')
integer('created_at', { mode: 'timestamp' }).default(sql`(unixepoch())`)
text('slug').generatedAlwaysAs(sql`lower(name)`, { mode: 'stored' })  // or 'virtual'
text('email').deprecated('replaced by login')                          // marks for removal
```

`.default()` on a `json()` column encodes the value for you; a `` sql`…` `` default is passed through verbatim. `.deprecated()` is terminal — see Migrations.

### Indexes & Constraints

Declared in the extras callback, where the columns are in scope:

```js
table('t', { /* … */ }, (t) => ({
  uq:     unique('uq_email').on(t.email),
  chk:    check('chk_done', sql`${t.done} in (0, 1)`),
  idx:    index('idx_name').on(t.col),
  uidx:   uniqueIndex('uidx_email').on(t.email),
  lower:  index('idx_lower').on(sql`lower(${t.email})`),          // expression index
  active: index('idx_active').on(t.userId).where(sql`done = 0`),  // partial index
}));
```

Table-level modifiers chain after `table(...)`: `.strict()`, `.withoutRowid()`, `.deprecated('reason')`.

### No Foreign Keys — A Deliberate Constraint

The runtime runs with **`PRAGMA foreign_keys` off**. A declared foreign key would be silently inert — no cascades, no orphan protection — which is worse than having none at all. So the DSL makes it impossible: **`.references()` and table-level `foreignKey()` throw when declared, and a schema that uses them will not deploy.**

Model relationships with **plain columns** (`userId: integer('user_id')`) and enforce integrity in application code:

- Insert parents before children.
- Delete children before parents.
- Handle errors properly.
- Sweep orphans with `LEFT JOIN … WHERE parent.id IS NULL` when needed.

**Account for this early on when planning your bot** — retrofitting it later is painful.

### Querying

`db` is a fluent query builder. **Every query is asynchronous** — terminals return Promises, so always `await`.

```js
import { db } from 'sdk';
import { eq, and, desc, asc, count, sql } from 'sdk/db';
import { users, todos } from '../schema.js';

await db.select().from(todos).all();                          // all rows
await db.select().from(todos).where(eq(todos.id, 1)).get();   // first row or null
await db.select().from(todos).values();                       // rows as value arrays

await db.select().from(todos)
  .where(and(eq(todos.userId, uid), eq(todos.done, false)))
  .orderBy(desc(todos.priority), asc(todos.id))
  .limit(10).offset(20)
  .all();

// custom projection: { alias: columnRef | sqlExpr | aggregate }
await db.select({ id: todos.id, title: todos.text, n: count() })
  .from(todos).groupBy(todos.userId).having(sql`count(*) > ${1}`).all();

// row count — a helper, not a builder terminal:
await db.$count(todos);                        // all rows
await db.$count(todos, eq(todos.done, false)); // with a filter
```

| Kind | Methods |
| :--- | :--- |
| **Chainable** | `.where()`, `.orderBy()`, `.limit()`, `.offset()`, `.groupBy()`, `.having()`, `.distinct()` |
| **Terminals** | `.all()`, `.get()`, `.values()` |
| **Count** | `db.$count(table, where?)`, or `count()` in a projection |

### Insert / Update / Delete

```js
await db.insert(todos).values({ userId: 1, text: 'Buy milk' }).run();
await db.insert(todos).values([{ text: 'A' }, { text: 'B' }]).run();   // batch
await db.insert(todos).values({ text: 'X' }).returning().run();        // RETURNING *

await db.insert(users).values({ tgId: 42, name: 'Ann' })
  .onConflictDoUpdate({ target: users.tgId, set: { name: 'Ann' } }).run();

await db.update(todos).set({ done: true }).where(eq(todos.id, 1)).run();
await db.delete(todos).where(eq(todos.id, 1)).run();
```

> **Batch insert caution:** a batch insert is **one statement**, so it is capped by SQLite's variable limit (`rows × columns`). Go over it and the insert errors out — chunk it yourself.

### Operators (from `sdk/db`)

```js
import {
  eq, ne, gt, gte, lt, lte,
  like, notLike,
  isNull, isNotNull, and, or, not,
  between, notBetween, inArray, notInArray,
  count, sum, avg, min, max,
  asc, desc,
} from 'sdk/db';
```

`.where(a, b)` with multiple arguments is the same as `and(a, b)`. A comparison's second argument is a **value** by default, but may be another column or `` sql`…` `` — e.g. `eq(a.x, b.y)`. Aggregates (`count`/`sum`/`avg`/`min`/`max`) are sql fragments for a `.select({ … })` projection.

### Raw SQL

When the builder isn't enough, drop to raw SQL. **The mode is chosen by method:**

| Method | Use |
| :--- | :--- |
| `db.run` | Writes |
| `db.all` | Many rows |
| `db.get` | One row |
| `db.values` | Rows as positional arrays |

```js
await db.run('UPDATE todos SET done = 1 WHERE id = :id', { ':id': 5 });
// → { rowsAffected: 3, lastInsertRowid: 0, rows: [] }

await db.all(sql`SELECT * FROM todos WHERE done = ${false}`);
await db.get(sql`SELECT count(*) AS c FROM todos`);
await db.values(sql`SELECT id, text FROM todos`);   // → [[1, 'buy milk']]
```

A write resolves to a run result — `rowsAffected`, `lastInsertRowid`, and `rows`, which carry a `RETURNING` clause if the SQL had one.

> **Reach for `db.values` when a query projects two columns of the same name** (a join like `SELECT u.id, o.id`): `db.all` keys rows by column name, so the second `id` would overwrite the first.

The `` sql`…` `` tag turns `${value}` into a bound parameter, `${table.column}` into an identifier, and splices nested sql fragments. Use `sql.raw('…')` for a literal with no parameters.

> ⚠️ **Raw queries are not bound to a table, so their rows come back WITHOUT mode conversion** — a boolean is `0`/`1`, a JSON column is a string, a timestamp is a number. Only the table-bound builder converts values.

### Migrations

**Deploying never touches the database.** When you `push` a changed `schema.js`, the platform records the new schema and tells you what the database *would* change — but applies nothing. This means a routine code deploy can never trigger a data migration by accident.

```bash
npx tgcloud push       # deploy schema.js; reports pending DB changes
npx tgcloud migrate    # review and apply them
```

`migrate` computes the difference between your schema and the live database and walks you through it with a running `[N/M]` counter. **You are always asked before anything is applied.**

| Status | Meaning | How `migrate` treats it |
| :--- | :--- | :--- |
| **safe** | Additive and non-blocking — a new table, column, or index | Applied together in one step, on confirmation |
| **warning** | Potentially destructive or slow — dropping something, or an index on a huge table | Presented **one at a time**, each confirmed separately |
| **manual** | Can't be done automatically — e.g. changing a column's type | Shown with guidance; you perform it by hand |
| **undocumented** | Exists in the database but not in your schema | Shown for awareness; not applied |

Safe changes are quick and reversible in spirit, so they go through together. **Each warning is a deliberate, individual confirmation — there is no "apply all" for destructive changes.** `migrate` ends with a summary: how many changes were applied, skipped, awaiting a manual fix, or not in your schema.

| Flag | Effect |
| :--- | :--- |
| `--dry-run` | Print everything, apply nothing |
| `--safe` | Auto-apply safe changes, skip warnings |
| `--yes` | Auto-apply safe changes **and every warning**, skip manual — use with care |
| `--local` | Diff against your local `schema.js` instead of the deployed one |

Without a flag, `migrate` requires a terminal and errors in a non-interactive environment rather than guessing.

### Removing Things

**Deleting a table or column from `schema.js` does not drop it** — that would make an accidental deletion catastrophic. To remove something, mark it deprecated:

```js
// drop a column
text('email').deprecated('replaced by login')

// drop a whole table
export const oldSessions = table('old_sessions', { /* … */ }).deprecated('unused');
```

On the next `migrate` the deprecated object shows up as a **warning-status drop you confirm individually**. Once it's gone, remove the declaration.

### Changing a Column's Type

Type changes are **manual** — SQLite can't always do them in place, and coercing existing values is a judgment call. `migrate` shows the change and its reasoning; perform it yourself with raw SQL (`db.run(...)`), typically by creating a new column or table, copying data, and swapping.

---

## 8. The SDK

At runtime a module has **one library: `sdk`**. It bundles the three things a bot backend needs — a database, the Telegram Bot API, and outbound HTTP — with nothing to install and no credentials to configure.

```js
import { db, api, fetch, InputFile, BotApiError, EndpointError } from 'sdk';   // the whole surface
// or from submodules:
import { table, integer, text, eq, sql } from 'sdk/db';
import { api } from 'sdk/api';
import { fetch } from 'sdk/fetch';
```

| Import | What it is |
| :--- | :--- |
| `db` | Database — query builder and schema DSL |
| `api` | Telegram Bot API — `api.sendMessage(...)` |
| `fetch` | Outbound HTTP |
| `InputFile` | A file (bytes + name) to upload — works with both `api` and `fetch` |
| `EndpointError` | Refuse a Mini App's call with a message it can show |

Also exported: `BotApiError`, `FormData`.

### The Bot API

`api` gives you the **entire** Telegram Bot API. Call any method as `api.<method>(params)`. Every current — and future — Bot API method works with **no SDK update required**.

```js
import { api } from 'sdk';

const me = await api.getMe();                            // → the unwrapped result
await api.sendMessage({ chat_id: id, text: 'Hello!' });
await api.editMessageText({ chat_id, message_id, text: 'Updated' });
await api.answerCallbackQuery({ callback_query_id, text: 'Done' });
```

- **The response envelope is unwrapped.** The Bot API normally wraps results in `{ ok: true, result: … }`; `api` returns the result directly — `getMe()` resolves to the `BotFullInfo` object (Bot API 10.5; previously `User`), not a wrapper.
- **Parameters use the Bot API's own snake_case names** (`chat_id`, `message_id`, `reply_markup`, …).
- **Failures throw `BotApiError`.** When the Bot API returns `{ ok: false }`, the call throws instead of returning a falsy value, so you can't accidentally ignore it.

```js
import { api, BotApiError } from 'sdk';

try {
  await api.deleteMessage({ chat_id, message_id });
} catch (e) {
  if (e instanceof BotApiError && e.code === 400) {
    // 400 = the message is already gone; that's fine here.
  } else {
    throw e;
  }
}
```

`BotApiError` carries `.code` (the Bot API `error_code`), `.description` (human-readable), `.method` (which method failed), and `.parameters` (extra data such as `retry_after` on a 429, or `migrate_to_chat_id`).

### Files — Bytes, Not Just `file_id`s

**Upload** — wrap raw bytes in an `InputFile` (a plain holder: bytes, a filename, an optional MIME type) and pass it wherever a Bot API method expects a file:

```js
import { api, InputFile } from 'sdk';

const doc = new InputFile(bytes, 'report.pdf', { type: 'application/pdf' });
await api.sendDocument({ chat_id, document: doc });

// files nested inside params work too — e.g. an album:
await api.sendMediaGroup({ chat_id, media: [
  { type: 'photo', media: new InputFile(a, 'a.jpg', { type: 'image/jpeg' }) },
  { type: 'photo', media: new InputFile(b, 'b.jpg', { type: 'image/jpeg' }) },
]});
```

Bytes are streamed to Telegram as a real multipart upload — the file isn't buffered whole into a single call to the platform — but Telegram's Bot API limits still apply: **50 MB per file, 10 MB for a photo.**

**Download** — two helpers pull a file's bytes back. The platform resolves the `file_id` for you (it runs `getFile` and fetches the content behind the scenes), so you never touch the bot token or a download URL:

```js
const bytes = await api.getFileContent(file_id);          // → Uint8Array (the whole file)

const { file, body } = await api.getFileStream(file_id);  // stream it instead
file.file_unique_id;                                      // the getFile info
for await (const chunk of body) { /* Uint8Array */ }      // or buffer it: await stream.bytes()
```

> Telegram's Bot API caps `getFile` downloads at **20 MB** — that's the ceiling for both helpers.

### HTTP

`fetch` is a fetch-like client for calling the outside world — third-party APIs, webhooks, anything over HTTP.

```js
import { fetch } from 'sdk';

const res = await fetch('https://api.example.com/users', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ name: 'Pavel' }),
});
if (!res.ok) throw new Error(res.statusText);
const data = await res.json();
```

The response mirrors the web platform: `res.status`, `res.statusText`, `res.ok` (true for 200–299), `res.url`, `res.headers` (`.get()`, `.has()`, `.keys()`, `.entries()`), and body readers `await res.json()` / `await res.text()`.

You can also read the body **incrementally as a stream** — `for await (const chunk of res.body) { … }` — which is how you consume server-sent events or **token-by-token output from AI APIs**. This is directly relevant to the live-streaming draft workflow (§10.3).

Body helpers set the matching `Content-Type` for you:

```js
await fetch(url, { method: 'POST', body: fetch.body.json({ a: 1 }) }); // application/json
await fetch(url, { method: 'POST', body: fetch.body.form({ a: 1 }) }); // x-www-form-urlencoded
await fetch(url, { method: 'POST', body: fetch.body.text('hi') });     // text/plain
```

Request bodies can also carry files and raw bytes — pass a `Uint8Array`, an `InputFile`, or a `FormData` (for multipart) as body, and the bytes are streamed out:

```js
import { fetch, FormData, InputFile } from 'sdk';

const form = new FormData();
form.append('file', new InputFile(bytes, 'photo.jpg', { type: 'image/jpeg' }));
form.append('caption', 'from my bot');
const res = await fetch('https://api.example.com/upload', { method: 'POST', body: form });
```

**Two constraints:**
1. **The response is read as text** — `await res.json()` / `await res.text()`, or streamed chunk-by-chunk with `res.body`.
2. **The total response is capped at 30 MB.** Streaming with `res.body` lets you process a large body incrementally, **but it does not raise the limit**.

### Logging

The standard global `console` is available — nothing to import, just there as in any JavaScript. **Its output is captured and shown by `npx tgcloud run`**, which makes it your primary debugging tool during development.

```js
console.log('processing', { chatId: id });   // log / debug — plain
console.info('started');                     // info  — blue
console.warn('rate limited');                // warn  — yellow
console.error(err);                          // error — red, with a stack trace
```

Each line is tagged with the `[file:line]` it came from. `console.error` and `console.trace` append a full stack; `console.warn` does not. When you `run` a module, these lines print with a colored prefix per level, the time since the run started, and the origin.

---

## 9. Command-Line Interface

`tgcloud` is the bridge between your project folder and the cloud. It **needs Node.js 18 or newer**.

```bash
# Recommended — create a project with the CLI installed into it:
npm create @tgcloud/bot example_bot

# Or install the CLI globally and init an empty folder:
npm install -g @tgcloud/cli
tgcloud init
```

The npm package is `@tgcloud/cli`; the command it installs is `tgcloud`. **Every command works from any subfolder of your project.** By default the CLI installs into the project as a local dev-dependency, so you run it with `npx tgcloud <command>`, or through the npm shortcuts the scaffold adds (`npm run deploy`, `npm run status`).

### Command Map

| Command | Purpose |
| :--- | :--- |
| `init` | Scaffold a new project in the current folder |
| `add` | Scaffold a new module (handler, endpoint, or lib module) |
| `login` | Link the project to a bot (saves the token) |
| `status` | Show what changed locally vs. the cloud |
| `diff` | Show the line-by-line changes |
| `push` | Deploy changed modules and the Mini App's build to the cloud |
| `migrate` | Apply schema changes to the database |
| `run` | Execute a module on the platform **without deploying** |
| `fetch` | Check what is deployed, without changing local files |
| `pull` | Bring local files in line with the cloud |
| `reset` | Discard local changes; restore from the cloud state |
| `webhook` | Inspect and re-sync the platform-managed webhook |
| `completion` | Print a shell completion script (bash/zsh/fish) |
| `upgrade` | Move a pre-0.2.0 project layout into `tgcloud/` |

### Authentication

A project is tied to one bot by its token, which has the form `app<id>:<secret>`. The `app<id>` part is public and may be printed; **the secret never appears in logs or errors.**

The token is resolved in this order:

1. **`TGCLOUD_TOKEN` environment variable** — for CI; never written to disk.
2. **`.tgcloud/credentials`** — written by `npx tgcloud login`.
3. Neither → an error pointing you at `npx tgcloud login`.

**The CLI never prompts for a token mid-command.** Logging in is always the explicit `login` step. If a saved token becomes invalid, the CLI removes it and asks you to login again.

Returning the CLI token form: from @BotFather → your bot → **Serverless → CLI Access → Access token**. This is **a separate token from your bot's API token**.

### Command Details

#### `init`
```bash
npx tgcloud init
```
Scaffolds the `tgcloud/` folder with `schema.js`, `lib/`, `handlers/` and a starter handler, plus `tgcloud.jsonc`, `AGENTS.md`, `docs/`, and the `.tgcloud/` state folder. Run it in the root of an existing front-end project too — it adds the `tgcloud/` folder and docs and **never overwrites your files**. If it recognizes the front-end, it points `tgcloud.jsonc` at the build folder and adds a deploy script (build, then push) to `package.json` — only if you don't already have one.

> `init` **refuses to create a project inside another project.** Re-running it in a project's own root is fine and just adds anything missing.

#### `add`
```bash
npx tgcloud add handlers/callback_query   # a new update handler
npx tgcloud add endpoints/getProfile      # a new endpoint for the Mini App
npx tgcloud add lib/cart                  # a new shared module
```
Scaffolds a single new module, wired up and ready to edit. **Never overwrites an existing file.** A trailing `.js` is optional. For `handlers/`, the name **must be a valid Telegram update type** — the platform advertises the valid set, so an invalid name is rejected up front. `handlers/` and `endpoints/` are flat; `lib/` may be nested.

The module name is required — giving just the directory is an error, but a helpful one:

```
$ npx tgcloud add handlers
Error: Specify a name, e.g. "handlers/callback_query". Available handlers/ types: callback_query, inline_query, chat_member, …
```

The generated file has a **live `export default`**, so the handler is active as soon as you deploy — there's nothing to uncomment.

#### `login`
```bash
npx tgcloud login
```
Prompts for the CLI access token, validates it against the platform, and saves it to `.tgcloud/credentials`. **The only command that asks for a token, and it requires an interactive terminal.** In CI, set `TGCLOUD_TOKEN` instead.

#### `status` / `diff`
```bash
npx tgcloud status     # per file: modified, new, deleted, unchanged
npx tgcloud diff       # the actual line-by-line differences
```
Both are **fully offline**, comparing against the state of the cloud as of your last push, pull, or fetch. `status` also warns about stray `.js` files inside `tgcloud/` that won't be deployed, and — for a project with a Mini App — what changed in its build folder since the last deploy.

#### `push`
```bash
npx tgcloud push [files...]
npx tgcloud push --force
```
Deploys your project in **one atomic batch**.

- **No arguments:** deploys the whole project, and the deployed state is made to mirror your folder exactly — modules you deleted locally are removed in the cloud.
- **With file/directory arguments:** deploys only the changes in those files. **A targeted push never deletes other modules.** A target may be spelled as the file path (`tgcloud/handlers/message.js`), the path inside `tgcloud/` (`handlers/message.js`), or the module name (`handlers/message`).
- **`--force`:** skips the concurrency check and overwrites whatever is in the cloud. Only when you're sure — see *Staying in Sync*.
- If `tgcloud.jsonc` names a static folder, a full push deploys it **in the same batch** (only changed files are uploaded) and prints the site's address. `npx tgcloud push dist/` deploys the static files alone.
- **Build first — `push` never runs your build.** (`npm run deploy` does both.)
- After a deploy, if `schema.js` changed and the DB is out of sync, push prints a summary of pending changes and suggests `migrate`. **It never applies them itself.**

#### `migrate`
See §7 — Migrations for the full model and flags.

#### `run`
```bash
npx tgcloud run <module> [args] [--ctx <json5>]
```
Executes a handler or endpoint **on the platform without deploying**, using your current **local** files.

- `<module>` — a bare name (searched under `handlers/` and `endpoints/`) or a path like `handlers/message`. **A bare name that exists in both directories must be spelled with its directory.**
- `[args]` — the payload, in JSON5. Must be an **object** — not an array or a bare string.
- `--ctx <json5>` — the module's second argument. `run` **does not verify it**, since you're testing your logic, not the platform's checks.

```bash
npx tgcloud run handlers/message '{ chat: { id: 1 }, text: "hi" }'
npx tgcloud run handlers/message "$(cat message.json5)"   # big args from a file
```
Returns the return value, anything logged with `console.*`, and the elapsed time.

#### `fetch` / `pull` / `reset`
```bash
npx tgcloud fetch    # check what is deployed, without touching your working files
npx tgcloud pull     # update your working files to the deployed state
npx tgcloud reset    # discard local changes; restore modules from the last known cloud state
```
After a `fetch`, `status` and `diff` compare against the latest cloud state — useful to look at a conflict before deciding how to resolve it. **`pull` and `reset` never write your Mini App's build folder.**

#### `webhook`
```bash
npx tgcloud webhook
npx tgcloud webhook sync [--drop-pending]
```
Telegram delivers updates to your bot through a webhook that **the platform manages for you — you never point it anywhere by hand.** `webhook` shows its current state: the URL, the `allowed_updates` list, how many updates are pending, the last delivery error (if any), and whether it is in sync with your deployed handlers.

**"In sync" means the webhook points at the platform and its `allowed_updates` match the handlers you've deployed** — so Telegram delivers exactly the update types you handle, and nothing else. Deploying a new handler (or removing one) can leave the webhook out of sync until it's refreshed; `status` flags this too.

`npx tgcloud webhook sync` fixes it — re-points the webhook at the platform and rebuilds `allowed_updates` from your deployed handlers. Add `--drop-pending` to discard updates Telegram had already queued before the sync (otherwise they're delivered once the webhook is healthy again).

#### `completion`
```bash
tgcloud completion <bash|zsh|fish>
```
Prints a shell completion script to stdout. Enable once, then `<Tab>` completes commands, flags, module directories, handler update-types you don't have yet, and your local runnable modules.

```bash
# bash — needs the bash-completion package:
echo 'eval "$(tgcloud completion bash)"' >> ~/.bashrc

# zsh — ensure `autoload -U compinit && compinit` runs in your ~/.zshrc:
echo 'eval "$(tgcloud completion zsh)"' >> ~/.zshrc

# fish:
tgcloud completion fish > ~/.config/fish/completions/tgcloud.fish
```

> ⚠️ **Tab-completion works only when a bare `tgcloud` is on your PATH** — install it globally (`npm install -g @tgcloud/cli`) or otherwise put the binary on PATH. **It can't hook into `npx`.**

#### `upgrade`
```bash
npx tgcloud upgrade [--dry-run]
```
One-time migration for projects created before CLI 0.2.0, which kept `schema.js`, `lib/`, and `handlers/` at the project root. Moves them into `tgcloud/`. **Your link to the bot is kept and nothing needs to be redeployed.** `--dry-run` prints the planned moves without touching anything. Other commands don't run on the old layout until you upgrade.

### Staying in Sync

Every project has a monotonically increasing **revision** in the cloud, bumped on each deploy. The CLI remembers the revision it last synced with and sends it on each push. **If the cloud has moved ahead — because another machine or teammate deployed — the push is rejected instead of silently overwriting their work**, and the CLI offers three ways forward:

```bash
npx tgcloud fetch           # see what changed in the cloud, then re-check
npx tgcloud pull            # bring the latest into your working files
npx tgcloud push --force    # overwrite the cloud state (dangerous)
```

This optimistic-concurrency check is why you can share a bot across a team without a lockstep deploy process. **Commands exit non-zero on failure** — a rejected deploy, a failed migration, an authentication error, a module that threw during `run` — so they compose cleanly in scripts and CI pipelines.

---

## 10. Mini App Front-End Hosting

The project root is yours, and it's the natural place for your Mini App's front-end — built with React, Vue, Svelte or plain HTML, by Vite or any other bundler. Serverless **hosts its build output next to your bot**. One push deploys the code and the static files together, and the app is served at:

```
https://app<app_id>.tgcloud.ai/
```

`push` prints the exact address — use it as your Mini App's URL in @BotFather.

### Starting from a Front-End

```bash
npm create vite@latest example_app   # or create-vue, …
cd example_app
npm create @tgcloud/bot .
```

The project creator **never overwrites your files**. It adds the `tgcloud/` folder next to the front-end, recognizes the build folder, and adds an `npm run deploy` script that builds the app and deploys it together with the bot.

### `tgcloud.jsonc`

What gets hosted is set in `tgcloud.jsonc` at the project root:

```jsonc
{
  "$schema": "./node_modules/@tgcloud/cli/schema/tgcloud.json",
  "static": {
    "source": "dist",
    "spa": true,
    "immutable": ["/assets/*"],
    "headers":   [{ "path": "/*", "set": { "Referrer-Policy": "no-referrer" } }],
    "redirects": [{ "from": "/old", "to": "/new", "status": 301 }]
  }
}
```

**Only `"source"` is required** — it's the build folder, relative to the project root. The others configure how it's served.

| Front-end | `init` sets `"source"` to |
| :--- | :--- |
| Vite — React, Vue, Svelte, Solid, … | `dist` |
| Next.js, Nuxt, SvelteKit, React Router, TanStack Start, Angular | *(nothing)* — configure a static export first, then set `"source"` yourself |

**Serving options:**

| Key | Behavior |
| :--- | :--- |
| `spa` | Serve `index.html` for paths that don't exist and have no file extension, so a client-side router works on reload. Paths **with** an extension still get 404. |
| `immutable` | Patterns for **content-hashed** files (Vite's `/assets/*`) that browsers may cache for a year. ⚠️ Use it **only** for content-hashed files — anything else matched here stays stale in browsers for a year, **and there is no way to recall it.** |
| `headers` | Response headers for the paths a rule matches (an exact path, or a prefix ending in `/*`). A `null` value removes a header. |
| `redirects` | Redirect rules, first match wins. **An existing file always beats a rule.** `status` is 301 unless set. |
| `"static": "dist"` | Shorthand for `{ "source": "dist" }` when you need nothing else. |
| `"static": false` | Remove the deployed site on the next push. **Deleting the key instead just stops this project from managing static files** — whatever is deployed stays. |

**Notes:**
- The site is served from the **root of its own host**, so your bundler's default base (`/`) is correct.
- Telegram Web opens Mini Apps in an **iframe** — **do not add `X-Frame-Options` or a restrictive `frame-ancestors` policy.**
- The same host answers your endpoints under **`/api/`** — that's where `Telegram.WebApp.Serverless.call('getProfile', …)` goes. **Don't put files of your own under `/api/`** in the build folder.
- The file is JSON **with comments and trailing commas** allowed. If another tool must read it as plain JSON, name it `tgcloud.json` — then it must be strict JSON.
- Dot-prefixed files and folders in the build output are skipped when uploading.

### Serving vs. Locally Testing the Front-End

Because endpoints require verified init data, they only work when called from inside the Mini App on Telegram. Build fully static UI first, then wire endpoints.

---

## 11. Running Rich Messages on Serverless

This section maps this project's Rich Message engine onto the Serverless runtime. **The payload rules are identical** — what changes is *where* the `sendRichMessage` call is made.

### 11.1 The Mapping

| Concern | Legacy (local / VPS) | Serverless |
| :--- | :--- | :--- |
| **Send a Rich Message** | `python scripts/publish.py -f file.html` → `api.telegram.org` | `await api.sendRichMessage({ chat_id, rich_message })` inside a handler/endpoint |
| **Stream an AI draft** | `python scripts/publish.py --draft --draft-id 101` | `await api.sendRichMessageDraft({ chat_id, draft_id, rich_message })` |
| **Edit a message** | `python scripts/publish.py --edit 98765` | `await api.editMessageText({ chat_id, message_id, rich_message })` |
| **Reaction (Level 0)** | `python scripts/publish.py -m 98765 --react "👍"` | `await api.setMessageReaction({ chat_id, message_id, reaction: [...] })` |
| **HTML source of truth** | A `.html` file on disk | A `lib/` module exporting a template function (no filesystem at runtime) |
| **Payload validation** | `python scripts/converter.py file.html` (pre-flight) | Same, locally — run it in CI before `push` |
| **State** | `state.json` on disk / external DB | The built-in `db` (§7) |
| **Webhook** | Self-hosted endpoint + `setWebhook` | Platform-managed (§9, `webhook`) |

### 11.2 What Serverless Changes About This Project's Rules

| Rule (SKILL.md §2) | Still applies? | Note |
| :--- | :--- | :--- |
| Single-mode `InputRichMessage` | ✅ Unchanged | Payload-level; HTTP 400 either way |
| `<tg-thinking>` only in drafts | ✅ Unchanged | Two distinct API calls, two distinct handlers |
| <8,000 char safe threshold | ✅ Unchanged | Client-side truncation, not server-side |
| `<tg-button>` / `<tg-button-row>` | ✅ Unchanged | Payload-level |
| `style="link"` only on `callback_data` | ✅ Unchanged | Payload-level |
| RTL `is_rtl` | ✅ Unchanged | Payload-level — and **more critical** here, since a handler builds payloads programmatically with no human check |
| No filesystem at runtime | ❌ **NEW CONSTRAINT** | Templates must be `lib/` modules, not files read from disk |
| No npm packages | ❌ **NEW CONSTRAINT** | No `marked`, no template engine — template literals only |
| Every `db` call is async | ❌ **NEW CONSTRAINT** | Always `await`; terminals return Promises |

### 11.3 Composing Rich Messages in a Handler

The Serverless-native equivalent of the Python publisher — a `lib/` module that builds a validated `rich_message` payload, plus handlers that send and stream it.

```js
// tgcloud/lib/rich.js — helpers shared by handlers and endpoints
import { api } from 'sdk';

export const MAX_CHARS = 32768;
export const SAFE_CHARS = 8000;

// Persian/Arabic/Hebrew/Urdu → force RTL (SKILL.md §2, rule 10)
const RTL_RE = /[֐-׿؀-ۿݐ-ݿﭐ-﷿ﹰ-﻿]/;

export function needsRtl(text) {
  const hits = text.match(new RegExp(RTL_RE.source, 'g'));
  return (hits?.length ?? 0) > 10;
}

/** Build a validated InputRichMessage. Exactly ONE of html|markdown|blocks. */
export function rich(content, { type = 'html', isRtl, skipEntityDetection = false } = {}) {
  const chars = [...content].length;
  if (chars > MAX_CHARS) throw new Error(`Over hard limit: ${chars}/${MAX_CHARS}`);
  if (chars > SAFE_CHARS) console.warn(`[rich] ${chars} chars > safe ${SAFE_CHARS}; wrap extras in <details>`);

  if (/<tg-thinking>/.test(content)) throw new Error('<tg-thinking> is drafts-only (SKILL.md §2, rule 2)');
  if (/<button[\s>]/i.test(content)) throw new Error('Use <tg-button>, never <button> (rule 4)');
  if (type === 'html' && /<table/.test(content) && !/<table[^>]*\bbordered\b/.test(content))
    console.warn('[rich] <table> without `bordered` — check boolean attrs (rule 8)');

  const msg = { is_rtl: isRtl ?? needsRtl(content) };
  msg[type] = content;                                   // single-mode payload
  if (skipEntityDetection) msg.skip_entity_detection = true;
  return msg;
}

/** sendRichMessage — permanent. Throw here, not silently, so BotApiError surfaces. */
export async function sendRich(chatId, content, opts = {}) {
  return api.sendRichMessage({
    chat_id: chatId,
    rich_message: rich(content, opts),
    disable_notification: opts.silent ?? false,
    protect_content: opts.protect ?? false,
    ...(opts.threadId ? { message_thread_id: opts.threadId } : {}),
  });
}

/** sendRichMessageDraft — ephemeral 30s preview; <tg-thinking> allowed here. */
export async function sendDraft(chatId, draftId, content, opts = {}) {
  const richMessage = rich(content, { ...opts, type: opts.type ?? 'html' });
  return api.sendRichMessageDraft({
    chat_id: chatId,
    draft_id: draftId,
    rich_message: richMessage,
    can_stop: opts.canStop ?? true,
    keep_on_stop: opts.keepOnStop ?? true,
  });
}
```

```js
// tgcloud/handlers/message.js — streams a draft, then persists the final message
import { sendDraft, sendRich } from '../lib/rich.js';

export default async function (message) {
  const chatId = message.chat.id;
  if (!message.text) return;

  // 1) Ephemeral reasoning preview — <tg-thinking> is legal ONLY here.
  await sendDraft(chatId, 1, '<tg-thinking>Analyzing your request…</tg-thinking>');

  // 2) Generate content (e.g. stream an LLM via fetch — see §8, HTTP)
  const answer = await generate(message.text);   // your own lib/ module

  // 3) Persist the final message — NO <tg-thinking>.
  await sendRich(chatId, `
    <h1>✨ Answer</h1>
    <p>${answer.summary}</p>
    <details><summary>📄 Full breakdown</summary>${answer.body}</details>
    <footer>Generated in ${answer.ms} ms</footer>
  `);
}
```

> ⚠️ **Runtime limits you must respect inside a handler** (§13): a Bot API upload is capped at **50 MB per file / 10 MB per photo**; `getFile` downloads at **20 MB**; an outbound `fetch` response is capped at **30 MB**. A handler is not a streaming proxy for arbitrary large payloads.

### 11.4 AI Streaming: `fetch` + `sendRichMessageDraft`

This is the single most valuable Serverless pattern for this project, because it **eliminates the rate-limit risk** that plagued the `editMessageText` approach.

```js
// tgcloud/handlers/message.js — token-by-token streaming into an ephemeral draft
import { fetch } from 'sdk';
import { sendDraft, sendRich } from '../lib/rich.js';

export default async function (message) {
  const chatId = message.chat.id;
  const DRAFT_ID = 48201;

  const res = await fetch('https://api.anthropic.com/v1/messages', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'x-api-key': process.env.ANTHROPIC_KEY },
    body: fetch.body.json({
      model: 'claude-sonnet-5-5',
      max_tokens: 2048,
      stream: true,
      messages: [{ role: 'user', content: message.text }],
    }),
  });

  let html = '<tg-thinking>Thinking…</tg-thinking>';

  // res.body is an async iterable — process server-sent events incrementally.
  // NOTE: the total response is still capped at 30 MB (see §8, HTTP).
  for await (const chunk of res.body) {
    const text = new TextDecoder().decode(chunk);
    for (const line of text.split('\n')) {
      if (!line.startsWith('data: ')) continue;
      const evt = JSON.parse(line.slice(6));
      if (evt.type === 'content_block_delta') {
        html += evt.delta.text;
        // Same draft_id == smooth animation. Rate-limit yourself; don't flood.
        await sendDraft(chatId, DRAFT_ID, html).catch(() => {});
      }
    }
  }

  // Drafts are ephemeral — ALWAYS persist the final result (SKILL.md §2, rule 7).
  await sendRich(chatId, html.replace(/<tg-thinking>[\s\S]*?<\/tg-thinking>/, ''));
}
```

> ⚠️ **`process.env` is not part of the documented SDK surface.** The Serverless runtime advertises `sdk`, `sdk/db`, `sdk/api`, `sdk/fetch` as the complete runtime. **Do not assume a secret store exists.** For third-party API keys, either (a) keep the call on your own infrastructure and have the bot poll/fetch it, or (b) store the key in a `db` table you populate via an endpoint — but recognize that anything in a deployed module is readable by anyone who can `pull` the project.

### 11.5 Templating Without a Filesystem

`lib/` replaces `scripts/templates/`. A template is a function; there is no `fs` at runtime.

```js
// tgcloud/lib/templates/invoice.js
export const invoice = ({ id, items, total }) => `
<h1>🧾 Official Invoice #<code>${id}</code></h1>
<table bordered striped compact>
  <caption>Order Summary &amp; Breakdown</caption>
  <tr><th align="center">#</th><th align="center">Item</th><th align="right">Amount</th></tr>
  ${items.map((it, i) => `
  <tr>
    <td align="center">${i + 1}</td>
    <td>${it.title}</td>
    <td align="right">$${it.amount}</td>
  </tr>`).join('')}
  <tr><td colspan="2" align="left"><b>Total Charged:</b></td><td align="right"><b>$${total}</b></td></tr>
</table>
<tg-button-row align="center">
  <tg-button type="copy_text" style="primary" text="${id}">📋 Copy Invoice ID</tg-button>
</tg-button-row>
<footer>Enterprise Digital Services — Instant Cloud Delivery</footer>
`;
```

> 🔒 **Escape interpolated values.** Serverless has no template engine sandboxing your `<td>` content. A user-supplied string containing `<` or `&` will corrupt the document (or worse, inject markup — including `<tg-button>` with an attacker-chosen `url`). Write an `esc()` helper and use it on every interpolated value: `esc(s) => String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]))`.

### 11.6 Python Toolkit vs. Serverless — When to Use Which

| Task | Use |
| :--- | :--- |
| Authoring / iterating on a Rich Message document | **Python toolkit** — `converter.py` gives immediate structural validation |
| One-off send from a laptop or CI | **Python toolkit** — `publish.py` with `-t` / `-c` |
| Persistent bot that reacts to updates | **Serverless** — `handlers/` |
| Per-user state, leaderboards, conversation history | **Serverless** — `db` |
| Live AI streaming to a user | **Serverless** — `fetch` + `sendRichMessageDraft` |
| Mini App backend | **Serverless** — `endpoints/` |
| Pre-flight validation before a deploy | **Python toolkit** — run `converter.py` against your `lib/` template output in CI, then `push` |

**They are complementary, not alternatives.** Keep the Python scripts as the validation and authoring layer; use Serverless as the production runtime.

---

## 12. Platform Limits (Consolidated)

| Resource | Limit | Consequence / Handling |
| :--- | :--- | :--- |
| **Node.js (CLI)** | 18+ required | CLI won't run below this |
| **Runtime modules** | `sdk` + your own `tgcloud/` modules only | No npm packages resolve |
| **Filesystem** | None | No `fs`; templates must be `lib/` modules |
| **Network** | `fetch` only | No raw sockets |
| **Import extension** | Relative imports must end `.js` | Won't resolve otherwise |
| **Handlers / endpoints depth** | Flat, one level | Subdirectories only in `lib/` |
| **Bot API upload** | 50 MB per file | Streamed multipart, but the API cap still applies |
| **Photo upload** | 10 MB | Telegram Bot API limit |
| **`getFile` download** | 20 MB | Ceiling for `getFileContent` / `getFileStream` |
| **`fetch` response** | 30 MB total | `res.body` streams incrementally but does not raise it |
| **Batch insert** | SQLite variable limit (`rows × columns`) | One statement — chunk it yourself |
| **Foreign keys** | Off; DSL throws on `.references()` | Model with plain columns |
| **Mini App iframe** | Telegram Web renders in an iframe | No `X-Frame-Options`, no restrictive `frame-ancestors` |
| **Endpoint auth** | Verified `initData` required | Invalid → 401 before your code runs |
| **`EndpointError` params** | Sent verbatim to the client | Never put secrets in them |
| **Deploy concurrency** | Revision-based optimistic lock | Stale push rejected; `fetch` / `pull` / `push --force` |
| **Text — `editMessageText`** | Public channels, bots, ≥1 outgoing message | Only **this** method is restricted; `rich_message` edit is separate |

---

## 13. Troubleshooting Quick Reference

| Symptom | Likely Cause | Fix |
| :--- | :--- | :--- |
| `login` says the token is invalid | Using the **bot API token** instead of the **CLI access token** | @BotFather → bot → Serverless → CLI Access → Access token (`app<id>:<secret>`) |
| Nothing happens on any update | Serverless not enabled for the bot, **or** the handler file is missing/empty | Enable Serverless in @BotFather; confirm `handlers/<type>.js` exists and has a non-empty `export default` |
| Bot ignores a specific update type | No handler file for it | `npx tgcloud add handlers/<type>` then `push` |
| Bot stopped receiving a type after a deploy | Webhook `allowed_updates` out of sync with deployed handlers | `npx tgcloud webhook` to inspect, `npx tgcloud webhook sync` to fix |
| `Cannot find module 'zod'` (or any npm package) | npm packages are not available at runtime | Inline the logic, or use `fetch` against a service |
| Relative import fails to resolve | Missing `.js`, or the path leaves `tgcloud/` | Append `.js`; move the module inside `tgcloud/` |
| A `lib/` module never runs | `lib/` modules are only ever imported, never invoked | Import it from a handler or endpoint |
| `.js` file flagged as stray in `status` | It sits under `tgcloud/` but outside the four locations | Move it into `lib/` |
| `push` rejected | Cloud revision moved ahead (another machine/teammate) | `fetch` → `pull` → re-`push`; `--force` only if certain |
| Schema pushed but the table doesn't exist | `push` and `migrate` are deliberately separate | `npx tgcloud migrate` |
| Can't drop a table/column | Deletions require explicit deprecation | `.deprecated('reason')`, then `migrate` |
| Column type change won't apply | Type changes are `manual` by design | Perform by hand with `db.run(...)` |
| `.references()` throws at declaration | Foreign keys are disabled | Use a plain `integer('user_id')` column |
| Boolean comes back as `0`/`1` | Raw SQL queries skip mode conversion | Use the table-bound builder, or convert yourself |
| Join returns a wrong `id` | `db.all` keys rows by column name; duplicate names collide | Use `db.values` for positional arrays |
| Timestamp is a number, not a `Date` | Raw query — no mode conversion | Table-bound builder, or wrap manually |
| Mini App shows a CSP/frame error | `X-Frame-Options` or restrictive `frame-ancestors` | Remove both — Telegram Web uses an iframe |
| Endpoint always returns 401 | Called outside Telegram (or without init data) | Call via `Telegram.WebApp.Serverless.call` inside the Mini App |
| Endpoint returns a generic error | Any non-`EndpointError` exception | Expected refusals must `throw new EndpointError(...)`; the real message goes to logs |
| Mini App serves a stale build | `push` never runs your build | `npm run deploy`, or build before pushing |
| Assets stale in browsers for a year | A non-hashed file matched by `immutable` | Restrict `immutable` to genuinely content-hashed paths |
| Endpoint 404s behind the front-end | A file of yours sits under `/api/` in the build folder | Move it out of `/api/` |
| `completion` doesn't complete | `npx` can't hook into the shell | `npm install -g @tgcloud/cli` so a bare `tgcloud` is on PATH |

---

## 14. Official References

- **Telegram Serverless (source of truth):** <https://core.telegram.org/bots/serverless>
- **Machine-readable variant:** <https://core.telegram.org/bots/serverless.md>
- **Bot API:** <https://core.telegram.org/bots/api>
- **Mini Apps SDK (`telegram-web-app.js`):** <https://core.telegram.org/bots/webapps>
- **Recent changes tracked here:** **October 6, 2026** — Mini App hosting, endpoints, CLI 0.2.0, `tgcloud.jsonc`, relative `.js` imports, unified `tgcloud/` layout.
