# Rich Blocks Catalog (Bot API 10.1–10.5)
> Source: https://core.telegram.org/bots/api/types/inputrichblock.md

This document catalogs every official Block type supported in Telegram Rich Messages.

---

## List of Block Classes & HTML/Markdown Mappings

| Block Class | HTML Tag / Syntax | Purpose & Key Properties |
| :--- | :--- | :--- |
| `InputRichBlockParagraph` | `<p>` | Standard text paragraph |
| `InputRichBlockSectionHeading` | `<h1>` – `<h6>` (or `#` – `######`) | 6 levels of hierarchical section headings |
| `InputRichBlockPreformatted` | `<pre><code>` (or ` ``` `) | Preformatted monowidth code block with optional `language` |
| `InputRichBlockFooter` | `<footer>` | Muted footer text block for timestamps and attribution |
| `InputRichBlockDivider` | `<hr/>` (or `---`) | Horizontal dividing line |
| `InputRichBlockMathematicalExpression` | `<tg-math-block>` (or `$$...$$`, ` ```math `) | Display block LaTeX mathematical equation |
| `InputRichBlockAnchor` | `<a name="..."></a>` | Target jump anchor for intra-document linking |
| `InputRichBlockList` | `<ul>`, `<ol>` | Bulleted or numbered lists with nested `<li>` items; a list is ORDERED when any item carries `value` or `type` |
| `InputRichBlockBlockQuotation` | `<blockquote>` (or `>`) | Blockquote block |
| `InputRichBlockExpandableBlockQuotation` | `<blockquote expandable>` | Collapsible/expandable quote block (Added in 10.3; in `blocks` mode since 10.5 use `blocks`, not `text`) |
| `InputRichBlockPullQuotation` | `<aside>` with `<cite>` | Magazine pull-quote with centered emphasis and citation |
| `InputRichBlockCollage` | `<tg-collage>` | Mosaic multi-image/video collage grid |
| `InputRichBlockSlideshow` | `<tg-slideshow>` | Touch-swipeable carousel gallery with pagination |
| `InputRichBlockTable` | `<table>` | Structured data table with `bordered`, `striped`, `compact` |
| `InputRichBlockDetails` | `<details>` & `<summary>` | Native accordion disclosure drawer (`open` attribute) |
| `InputRichBlockMap` | `<tg-map>` | Native vector interactive map preview (`lat`, `long`, `zoom`) |
| `InputRichBlockButtons` | `<tg-button-row>` | Horizontal row of 1 to 8 buttons (`align="left\|center\|right"`) |
| `InputRichBlockAnimation` | `<video>` (or `.gif` URL) | Looping animation/GIF block |
| `InputRichBlockAudio` | `<audio>` (or `.mp3` URL) | Audio/music player block |
| `InputRichBlockDocument` | `<tg-document>` (or `tg://document?id=`) | General document file block (Added in 10.3) |
| `InputRichBlockPhoto` | `<img>` (or `![](...)`) | Photo image block |
| `InputRichBlockVideo` | `<video>` (or `![](...)`) | Video player block |
| `InputRichBlockVoiceNote` | `<audio>` (or `.ogg` URL) | Voice message block |
| `InputRichBlockThinking` | `<tg-thinking>` | Animated AI reasoning status (**ONLY in sendRichMessageDraft**) |

---

## Detailed Block Specifications

### 1. `InputRichBlockTable`
- Attributes:
  - `is_bordered`: Boolean (`bordered` in HTML)
  - `is_striped`: Boolean (`striped` in HTML)
  - `is_compact`: Boolean (`compact` in HTML — added in 10.3)
  - `caption`: RichText caption title
  - Max 20 columns. Cells support `colspan`, `rowspan`, `align`, `valign`.

### 2. `InputRichBlockDocument`
- Added in Bot API 10.3.
- Embeds files (`.zip`, `.pdf`, `.tar.gz`, `.csv`) directly in the rich message.
- Syntax:
  - HTML: `<tg-document src="https://example.com/data.zip"></tg-document>`
  - Markdown: `![](https://example.com/data.zip "Dataset archive")`
  - Internal File ID: `tg://document?id=<id>`

### 3. `InputRichBlockExpandableBlockQuotation`
- Added in Bot API 10.3.
- Allows long quotes to collapse by default, expanding with a client-native toggle button.
- **Bot API 10.5 (BREAKING):** in `blocks` mode the `text` field was replaced by `blocks` — `InputRichBlockExpandableBlockQuotation` now takes `blocks: InputRichBlock[]` (arbitrary nested blocks) plus an optional `credit: RichText`. HTML mode is unchanged.
- Syntax:
  - HTML: `<blockquote expandable>Long text...<cite>Author</cite></blockquote>`
  - Blocks: `{"type": "expandable_block_quotation", "blocks": [...], "credit": {...}}`

### 5. `InputRichBlockListItem` and `RichBlockTableCell` (field reference)
- `InputRichBlockListItem`: `blocks`, `has_checkbox`, `is_checked`, `value`, `type` (`"a"` | `"i"` | number). A list is ordered when any item carries `value` or `type`.
- `RichBlockTableCell`: `text` (omitted = invisible cell), `is_header`, `colspan`, `rowspan`, `align` and `valign` (required in blocks mode).
- `InputRichBlockSectionHeading`: `text`, `size` (1–6 = `<h1>`–`<h6>`).
- `InputRichBlockDetails`: `summary`, `blocks`, `is_open`.
- `InputRichBlockBlockQuotation` / `InputRichBlockPullQuotation`: `blocks`, `credit`.
- `InputRichBlockCollage` / `InputRichBlockSlideshow` / `InputRichBlockMap`: optional `caption` (`RichBlockCaption`: `text` + `credit`).

### 4. `InputRichBlockMap`
- Embeds interactive map preview.
- Constraints: `width + height <= 10,000`, `width/height <= 20`.
- `zoom`: Integer, optional, **0–24** (official `InputRichBlockMap`, verified 2026-12-02 against core.telegram.org/bots/api; the 13–20 figure in some mirrors is wrong).
- Syntax: `<tg-map lat="35.6892" long="51.3890" zoom="15" width="600" height="400"/>`
