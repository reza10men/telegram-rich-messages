#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Telegram Rich Messages Converter & Validator (Bot API 10.1-10.5)
-----------------------------------------------------------------
Comprehensive validation and payload preparation toolkit for Telegram Rich Messages,
verifying character budgets, tag legality, table bounds, and formatting rules.
Based on the official Telegram Bot API 10.1–10.5 specification.
"""

import re
import sys
import zlib
import json
from typing import Dict, Any, List, Optional

# Ensure UTF-8 output across Windows, Linux, and macOS consoles
if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

# Official Telegram Bot API 10.1–10.5 Hard Ceilings & Safety Thresholds
MAX_CHARACTERS = 32768
CLIENT_SAFE_THRESHOLD = 8000
MAX_BLOCKS = 500
MAX_NESTING_DEPTH = 16
MAX_MEDIA_ATTACHMENTS = 50
MAX_TABLE_COLUMNS = 20
MAX_BUTTONS_PER_ROW = 8
# Recommended (not official) cap on button rows per message: the official Bot API
# sets no per-message row limit (verified 2026-12-02, core.telegram.org/bots/api).
# Enforced as a WARNING in validate_rich_content, never as a rejection.
MAX_BUTTON_ROWS = 10
WIDGET_MAX_CHAT_DATA_BYTES = 1024
WIDGET_MAX_PUBLIC_DATA_BYTES = 1024
WIDGET_MAX_CAPTION_CHARS = 1024
WIDGET_MIN_HTML_BYTES = 1
MAX_MAP_DIMENSION_SUM = 10000
MAX_MAP_ASPECT_RATIO = 20

# Bot API 10.4 HTML Widgets (sendWidget) — size limits
WIDGET_MAX_HTML_BYTES = 32768
WIDGET_MAX_COMPRESSED_BYTES = 4096
# Bot API 10.4-10.5: widgets are BLOCKED for general bots in production since
# Nov 13, 2026 (400 INPUT_MEDIA_WIDGET_NOT_ALLOWED). Validation below checks
# size/sandbox rules only; it does NOT mean a general bot can send the widget.
WIDGET_BLOCKED_NOTE = (
    "HTML widgets are blocked for general bots in production since Nov 13, 2026 "
    "(400 INPUT_MEDIA_WIDGET_NOT_ALLOWED, Bot API 10.4; not restored in 10.5). "
    "This widget is valid for the test server / future re-enablement only — "
    "ship a Rich Message fallback in production."
)

# Supported HTML Tags in Telegram Rich Messages (Bot API 10.1–10.5)
VALID_HTML_TAGS = {
    'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
    'p', 'footer', 'hr', 'br',
    'table', 'caption', 'tr', 'th', 'td',
    'details', 'summary',
    'ul', 'ol', 'li',
    'input',
    'blockquote', 'aside', 'cite',
    'tg-button-row', 'tg-button',
    'tg-collage', 'tg-slideshow', 'figure', 'figcaption',
    'tg-map',
    'tg-math', 'tg-math-block', 'tg-time', 'tg-emoji', 'tg-thinking', 'tg-spoiler', 'tg-reference',
    'tg-document',
    'a', 'b', 'strong', 'i', 'em', 'u', 'ins', 's', 'strike', 'del', 'mark', 'code', 'pre', 'sub', 'sup',
    'img', 'video', 'audio'
}

VALID_BUTTON_TYPES = {
    'url', 'callback_data', 'copy_text', 'web_app', 'login_url',
    'switch_inline_query', 'switch_inline_query_current_chat',
    'switch_inline_query_chosen_chat', 'disabled'
}

VALID_BUTTON_STYLES = {'primary', 'success', 'danger', 'link'}  # official only; 'default' is not a Telegram style

# Known InputRichBlock types (Bot API 10.1-10.5, snake_case as in the API).
VALID_BLOCK_TYPES = {
    'paragraph', 'section_heading', 'preformatted', 'footer', 'divider',
    'mathematical_expression', 'anchor', 'list', 'list_item',
    'block_quotation', 'pull_quotation', 'collage', 'slideshow', 'table',
    'details', 'map', 'animation', 'audio', 'photo', 'video', 'voice_note',
    'thinking', 'buttons', 'document', 'expandable_block_quotation',
}

# HTML tags that count as one structural block each for the 500-block limit.
BLOCK_TAGS = {
    'h1','h2','h3','h4','h5','h6','p','footer','table','details','ul','ol',
    'blockquote','aside','tg-collage','tg-slideshow','tg-document','tg-map',
    'tg-math-block','figure','hr',
}


# Strictly supported named HTML entities in Telegram Bot API
VALID_NAMED_ENTITIES = {
    'lt', 'gt', 'amp', 'quot', 'apos', 'nbsp',
    'hellip', 'mdash', 'ndash', 'lsquo', 'rsquo', 'ldquo', 'rdquo'
}

# Date-Time format regex per official Telegram specification: r|w?[dD]?[tT]?
TG_TIME_FORMAT_REGEX = re.compile(r'^(?:r|w?[dD]?[tT]?)$')


def is_persian_arabic(text: str) -> bool:
    """True if ANY RTL character is present (threshold 1, not >10).

    Covers Hebrew U+0590-U+05FF, Arabic/Persian U+0600-U+06FF, U+0750-U+077F,
    U+08A0-U+08FF, U+FB50-U+FDFF and U+FE70-U+FEFF. A single '\u0633\u0644\u0627\u0645' is RTL.
    """
    return bool(re.search(r'[\u0590-\u05FF\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]', text or ""))


def validate_widget_data(data, name: str) -> List[str]:
    """Validate widget chat_data / public_data (Bot API 10.4): 0-1024 bytes each.

    Accepts str, bytes, or a JSON-serialisable dict/list. Returns issues.
    """
    issues: List[str] = []
    if data is None:
        return issues
    if isinstance(data, (dict, list)):
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
    elif isinstance(data, bytes):
        raw = data
    else:
        raw = str(data).encode("utf-8")
    if len(raw) > WIDGET_MAX_CHAT_DATA_BYTES:
        issues.append(f"Widget {name} is {len(raw)} bytes, over the 1024-byte limit.")
    return issues


def validate_widget_html(html: str, chat_data=None, public_data=None) -> Dict[str, Any]:
    """Validate an HTML widget (Bot API 10.4) for size and sandbox rules.

    Returns raw/compressed byte counts, issues and warnings. A valid result
    does NOT mean Telegram will accept it from a general bot — see
    WIDGET_BLOCKED_NOTE. Rejects <script>, on* event handlers, <iframe>,
    <link>, localStorage, and network calls (widgets are sandboxed, no
    network). Flags Telegram.WebApp usage (widgets use TelegramWidget, not
    the Mini App WebApp API).
    """
    raw = html.encode("utf-8")
    compressed = zlib.compress(raw, 9)
    issues: List[str] = []
    warnings: List[str] = [WIDGET_BLOCKED_NOTE]
    if len(raw) < WIDGET_MIN_HTML_BYTES:
        issues.append("Widget HTML must not be empty (minimum 1 byte).")
    if len(raw) > WIDGET_MAX_HTML_BYTES:
        issues.append(f"Widget HTML is {len(raw)} bytes, over the {WIDGET_MAX_HTML_BYTES}-byte limit.")
    if len(compressed) > WIDGET_MAX_COMPRESSED_BYTES:
        issues.append(f"Widget HTML is {len(compressed)} bytes after zlib-9 compression, over the {WIDGET_MAX_COMPRESSED_BYTES}-byte limit.")
    if re.search(r"\bfetch\s*\(|WebSocket|XMLHttpRequest", html):
        issues.append("Widgets run sandboxed with no network access — fetch / WebSocket / XHR will fail. Remove network calls.")
    # Inline <script> is legitimate in widgets (they are interactive HTML;
    # the countdown widget needs it). Only external scripts are rejected:
    # widgets have no network access, so <script src="http..."> can never load.
    if re.search(r"<script\b[^>]*\bsrc\s*=", html, re.IGNORECASE):
        issues.append("Widgets must not use <script src=...>: no network access, external scripts cannot load. Inline the script instead.")
    if re.search(r"\son\w+\s*=", html, re.IGNORECASE):
        issues.append("Widgets must not use on* event-handler attributes (e.g. onclick).")
    if re.search(r"<iframe\b", html, re.IGNORECASE):
        issues.append("Widgets must not contain <iframe> tags.")
    if re.search(r"<link\b", html, re.IGNORECASE):
        issues.append("Widgets must not contain <link> tags.")
    if re.search(r"localStorage|sessionStorage", html):
        issues.append("Widgets must not use localStorage / sessionStorage.")
    if re.search(r"Telegram\.WebApp", html):
        warnings.append("Telegram.WebApp is the Mini App API, not the widget API — widgets use TelegramWidget. WebApp calls will not work in a widget.")
    if re.search(r"https?://", html):
        warnings.append("Widgets have no network access; external URLs in the HTML will not load. Inline all assets.")
    issues.extend(validate_widget_data(chat_data, "chat_data"))
    issues.extend(validate_widget_data(public_data, "public_data"))
    return {"valid": len(issues) == 0, "raw_bytes": len(raw), "compressed_bytes": len(compressed),
            "issues": issues, "warnings": warnings}




def _normalise_block_type(raw) -> str:
    """Normalise a block type to snake_case: 'InputRichBlockParagraph' -> 'paragraph'."""
    s = str(raw or "")
    for prefix in ("InputRichBlock", "RichBlock", "InputRich", "Rich"):
        if s.startswith(prefix):
            s = s[len(prefix):]
            break
    s = re.sub(r"(?<!^)(?=[A-Z])", "_", s).lower()
    return s


def validate_rich_blocks(blocks) -> Dict[str, Any]:
    """Validate a blocks-mode payload (list, or dict with a 'blocks' key).

    Bot API 10.5: RichBlockExpandableBlockQuotation / InputRichBlockExpandableBlockQuotation
    replaced `text` with `blocks`. Unknown block types are rejected, an empty
    list is rejected, and the 500-block / 16-nesting limits are enforced.
    Returns {valid, issues, warnings, block_count, max_depth}.
    """
    issues: List[str] = []
    warnings: List[str] = []
    if isinstance(blocks, dict) and "blocks" in blocks:
        blocks = blocks["blocks"]
    if not isinstance(blocks, list):
        return {"valid": False, "issues": ["Blocks payload must be a JSON array of blocks."], "warnings": [], "block_count": 0, "max_depth": 0}
    if len(blocks) == 0:
        return {"valid": False, "issues": ["Blocks payload must not be empty."], "warnings": [], "block_count": 0, "max_depth": 0}
    count = [0]
    max_depth = [0]
    def walk(node, depth, path=""):
        max_depth[0] = max(max_depth[0], depth)
        if depth > MAX_NESTING_DEPTH:
            issues.append(f"{path or 'blocks'}: nesting depth exceeds {MAX_NESTING_DEPTH} levels.")
            return
        if isinstance(node, dict):
            if "type" in node:
                count[0] += 1
                btype = _normalise_block_type(node.get("type"))
                if btype not in VALID_BLOCK_TYPES:
                    issues.append(f"{path or 'block'}: unknown block type '{node.get('type')}'.")
                if "expandable_block_quotation" in btype:
                    if "text" in node:
                        issues.append(f"{path or 'expandable_block_quotation'}: Bot API 10.5 removed `text` — use `blocks` (arbitrary nested blocks) instead.")
                    if "blocks" not in node:
                        warnings.append(f"{path or 'expandable_block_quotation'}: no `blocks` field found; 10.5 requires `blocks`.")
            for k, v in node.items():
                walk(v, depth + 1, f"{path}.{k}" if path else str(k))
        elif isinstance(node, list):
            for i, v in enumerate(node):
                walk(v, depth, f"{path}[{i}]")
    walk(blocks, 1)
    if count[0] > MAX_BLOCKS:
        issues.append(f"Block count ({count[0]}) exceeds Telegram maximum ({MAX_BLOCKS} blocks).")
    return {"valid": len(issues) == 0, "issues": issues, "warnings": warnings,
            "block_count": count[0], "max_depth": max_depth[0]}


def _count_html_blocks(content: str) -> int:
    return len(re.findall(r"<(?:h[1-6]|p|footer|table|details|ul|ol|blockquote|aside|tg-collage|tg-slideshow|tg-document|tg-map|tg-math-block|figure|hr)(?:\s[^>]*)?>", content, re.IGNORECASE))


def _max_nesting_depth(content: str) -> int:
    void = {"img", "hr", "br", "input", "tg-map", "meta", "link"}
    depth = 0
    maxd = 0
    for m in re.finditer(r"</?([a-zA-Z0-9_\-]+)(?:\s[^>]*)?(/?)>", content):
        tag = m.group(1).lower()
        if tag in void or m.group(2) == "/":
            continue
        if m.group(0).startswith("</"):
            depth = max(0, depth - 1)
        else:
            depth += 1
            maxd = max(maxd, depth)
    return maxd


def _count_media(content: str, content_type: str) -> int:
    n = len(re.findall(r"<(?:img|video|audio|tg-document)(?:\s[^>]*)?>", content, re.IGNORECASE))
    if content_type == "markdown":
        n += len(re.findall(r"!\[[^\]]*\]\(", content))
    return n




def _count_markdown_blocks(content: str) -> int:
    # Paragraphs (blank-line separated) + headings + list items + table rows.
    n = 0
    for para in re.split(r"\n\s*\n", content.strip()):
        if not para.strip():
            continue
        n += max(1, len([ln for ln in para.splitlines() if ln.strip().startswith(("#", "-", "*", ">", "|"))]) or 1)
        # table rows inside a paragraph count as one block each
        n += len([ln for ln in para.splitlines() if ln.strip().startswith("|")]) - (1 if any(ln.strip().startswith("|") for ln in para.splitlines()) else 0)
    return n


def validate_rich_content(content: str, content_type: str = "markdown", is_draft: bool = False) -> Dict[str, Any]:
    """
    Validates Telegram Rich Message content against official Bot API 10.1-10.5 rules.

    :param content: Document markup in HTML or Markdown.
    :param content_type: 'html' or 'markdown'.
    :param is_draft: True if sent via sendRichMessageDraft, False for permanent sendRichMessage.
    :return: Dictionary containing validation status, character metrics, issues, and warnings.
    """
    issues: List[str] = []
    warnings: List[str] = []

    # Character budget: Telegram counts the rendered text, not raw markup.
    # Strip HTML tags (and Markdown image/link markup is left as-is, which is
    # close to rendered text) so a long-but-legal HTML document is not falsely
    # rejected for its tags. raw_char_count is kept for a separate warning.
    raw_char_count = len(content)
    rendered_text = re.sub(r"<[^>]+>", "", content) if content_type == "html" else content
    char_len = len(rendered_text)

    # 1. Character budget check (Hard Limit & Safe Threshold)
    if char_len > MAX_CHARACTERS:
        issues.append(f"Rendered character count ({char_len}) exceeds Telegram hard ceiling ({MAX_CHARACTERS} characters).")
    elif char_len > CLIENT_SAFE_THRESHOLD:
        warnings.append(
            f"Rendered character count ({char_len}) exceeds safe production threshold (8,000 characters). "
            "Consider wrapping secondary sections in <details> to avoid desktop client silent truncation."
        )
    if raw_char_count > MAX_CHARACTERS:
        warnings.append(f"Raw markup is very large ({raw_char_count} chars, over {MAX_CHARACTERS}); keep rendered text under {MAX_CHARACTERS}.")

    # 1a. Block / nesting / media limits (Bot API 10.1-10.5)
    if content_type in ("blocks", "json"):
        try:
            _parsed = json.loads(content)
            _br = validate_rich_blocks(_parsed)
            issues.extend(_br["issues"]); warnings.extend(_br["warnings"])
        except Exception:
            pass  # 1b below reports the JSON error
        block_count = _br.get("block_count", 0) if "_br" in locals() else 0
        nesting_depth = _br.get("max_depth", 0) if "_br" in locals() else 0
        media_count = 0
    else:
        block_count = _count_html_blocks(content) if content_type == "html" else len([ln for ln in content.splitlines() if ln.strip() and (ln.strip().startswith(("#", "-", "*", ">", "|")) or True)]) if False else _count_markdown_blocks(content)
        nesting_depth = _max_nesting_depth(content) if content_type == "html" else 0
        media_count = _count_media(content, content_type)
        if block_count > MAX_BLOCKS:
            issues.append(f"Block count ({block_count}) exceeds Telegram maximum ({MAX_BLOCKS} blocks).")
        if nesting_depth > MAX_NESTING_DEPTH:
            issues.append(f"Nesting depth ({nesting_depth}) exceeds Telegram maximum ({MAX_NESTING_DEPTH} levels).")
        if media_count > MAX_MEDIA_ATTACHMENTS:
            issues.append(f"Media attachments ({media_count}) exceed Telegram maximum ({MAX_MEDIA_ATTACHMENTS} items).")

    # 1b. Blocks-mode JSON check (Bot API 10.5 expandable quotations)
    if content_type in ("blocks", "json"):
        try:
            parsed = json.loads(content)
            blocks_report = validate_rich_blocks(parsed)
            issues.extend(blocks_report["issues"])
            warnings.extend(blocks_report["warnings"])
        except Exception:
            warnings.append("Content type is blocks/json but the content is not valid JSON; skipping blocks validation.")

    # 2. AI Reasoning Tag (<tg-thinking>) check
    has_thinking = bool(re.search(r'<tg-thinking(?:\s+[^>]*)?>', content, re.IGNORECASE))
    if has_thinking and not is_draft:
        issues.append(
            "The <tg-thinking> tag is strictly allowed only in sendRichMessageDraft (ephemeral draft streaming). "
            "It is prohibited in permanent sendRichMessage and will be rejected by Telegram."
        )

    # 3. Invalid web <button> tag check
    invalid_button_tags = re.findall(r'<button(?:\s+[^>]*)?>', content, re.IGNORECASE)
    if invalid_button_tags:
        issues.append(
            f"Found {len(invalid_button_tags)} occurrences of invalid web <button> tag. "
            "Telegram Rich Messages strictly requires <tg-button> inside <tg-button-row> or <p>."
        )

    # 4. Button rows and button attribute validation
    # NOTE (verified 2026-12-02 against core.telegram.org/bots/api): the official
    # Rich Message Limits list (32768 chars, 500 blocks, 16 nesting, 50 media,
    # 20 columns) contains NO per-message button-row limit, and "10 rows" appears
    # nowhere in the official docs. InputRichBlockButtons only limits each row to
    # 1-8 buttons. So >10 rows is a WARNING (design guideline for readability),
    # not a rejection — the validator must not block a message Telegram accepts.
    button_rows = re.findall(r'<tg-button-row(?:\s+[^>]*)?>(.*?)</tg-button-row>', content, re.DOTALL | re.IGNORECASE)
    if len(button_rows) > MAX_BUTTON_ROWS:
        warnings.append(f"Button rows ({len(button_rows)}) exceed the skill's recommended maximum ({MAX_BUTTON_ROWS} rows per message). This is a design guideline only — the official Bot API sets no per-message row limit (only 1-8 buttons per row).")
    # align must be left/center/right
    for _row_tag in re.finditer(r'<tg-button-row\s+([^>]+)>', content, re.IGNORECASE):
        _al = re.search(r'align=["\']([^"\']+)["\']', _row_tag.group(1), re.IGNORECASE)
        if _al and _al.group(1).lower() not in ("left", "center", "right"):
            issues.append(f"Invalid <tg-button-row> align='{_al.group(1)}'. Allowed: left, center, right.")
    # orphan <tg-button> outside <tg-button-row> or <p>
    _stripped = re.sub(r'<tg-button-row(?:\s+[^>]*)?>.*?</tg-button-row>', '', content, flags=re.DOTALL | re.IGNORECASE)
    _stripped = re.sub(r'<p(?:\s+[^>]*)?>.*?</p>', '', _stripped, flags=re.DOTALL | re.IGNORECASE)
    if re.search(r'<tg-button(?:\s|>)', _stripped, re.IGNORECASE):
        issues.append("Orphan <tg-button> found outside <tg-button-row> or <p>. Buttons must be inside a button row or a paragraph.")
    for idx, row_content in enumerate(button_rows):
        tg_buttons = re.findall(r'<tg-button(?:\s+[^>]*)?>.*?</tg-button>', row_content, re.DOTALL | re.IGNORECASE)
        if len(tg_buttons) > MAX_BUTTONS_PER_ROW:
            issues.append(f"Button row {idx+1} contains {len(tg_buttons)} buttons (max allowed: {MAX_BUTTONS_PER_ROW}).")

    tg_button_tags = re.findall(r'<tg-button\s+([^>]+)>', content, re.IGNORECASE)
    for btn_attr_str in tg_button_tags:
        type_match = re.search(r'type=["\']([^"\']+)["\']', btn_attr_str, re.IGNORECASE)
        btn_type = type_match.group(1).lower() if type_match else None

        style_match = re.search(r'style=["\']([^"\']+)["\']', btn_attr_str, re.IGNORECASE)
        btn_style = style_match.group(1).lower() if style_match else None

        if btn_type and btn_type not in VALID_BUTTON_TYPES:
            issues.append(f"Invalid button type: type='{btn_type}'. Allowed types: {', '.join(sorted(VALID_BUTTON_TYPES))}")

        if btn_style and btn_style not in VALID_BUTTON_STYLES:
            issues.append(f"Invalid button style: style='{btn_style}'. Allowed styles: {', '.join(sorted(VALID_BUTTON_STYLES))}")

        # Per-type required attributes
        _attrs = dict(re.findall(r'([a-zA-Z_\-]+)=["\']([^"\']*)["\']', btn_attr_str))
        if btn_type in ("url", "web_app", "login_url") and not _attrs.get("url"):
            issues.append(f"<tg-button type='{btn_type}' requires a 'url' attribute.")
        if btn_type == "callback_data":
            _data = _attrs.get("data", "")
            if not _data:
                issues.append("<tg-button type='callback_data' requires a 'data' attribute.")
            elif len(_data.encode("utf-8")) > 64:
                issues.append("callback_data exceeds 64 bytes (BUTTON_DATA_INVALID).")
        if btn_type == "copy_text" and not _attrs.get("text"):
            issues.append("<tg-button type='copy_text' requires a 'text' attribute.")

        # Golden Rule: style="link" is strictly restricted to callback_data
        if btn_style == 'link' and btn_type != 'callback_data':
            issues.append(
                f"The style 'link' (borderless text hyperlink) is strictly permitted ONLY for type='callback_data'. "
                f"It is invalid on type='{btn_type}'."
            )

    # 5. HTML Table validation
    table_blocks = re.findall(r'<table(?:\s+[^>]*)?>.*?</table>', content, re.DOTALL | re.IGNORECASE)
    for table_html in table_blocks:
        if re.search(r'is_(?:compact|striped|bordered)=["\']true["\']', table_html, re.IGNORECASE):
            warnings.append(
                "In HTML table tags, use standard boolean attributes such as <table bordered striped compact> "
                "instead of JSON object attributes (is_compact=\"true\")."
            )

        rows = re.findall(r'<tr(?:\s+[^>]*)?>.*?</tr>', table_html, re.DOTALL | re.IGNORECASE)
        for r_idx, row in enumerate(rows):
            cells = re.findall(r'<(?:th|td)(?:\s+[^>]*)?>', row, re.IGNORECASE)
            total_cols = 0
            for cell in cells:
                colspan_match = re.search(r'colspan=["\'](\d+)["\']', cell, re.IGNORECASE)
                total_cols += int(colspan_match.group(1)) if colspan_match else 1
            if total_cols > MAX_TABLE_COLUMNS:
                issues.append(f"Table row {r_idx+1} has {total_cols} columns (Telegram maximum: {MAX_TABLE_COLUMNS} columns).")

    # 6. GFM Markdown Table validation
    if content_type == "markdown" and "|" in content:
        lines = [line.strip() for line in content.split("\n") if line.strip().startswith("|") and line.strip().endswith("|")]
        if len(lines) >= 2:
            col_counts = [len([c for c in l.split("|")[1:-1]]) for l in lines]
            if any(c > MAX_TABLE_COLUMNS for c in col_counts):
                issues.append(f"Markdown GFM table exceeds {MAX_TABLE_COLUMNS} columns.")
            if len(set(col_counts)) > 1:
                warnings.append("Inconsistent column count in GFM table: rows have differing numbers of columns.")

    # 6b. <details> without <summary>, <input> non-checkbox
    for _d in re.finditer(r'<details(?:\s+[^>]*)?>(.*?)</details>', content, re.DOTALL | re.IGNORECASE):
        if not re.search(r'<summary(?:\s|>)', _d.group(1), re.IGNORECASE):
            warnings.append("<details> without a <summary> has no visible toggle header.")
    for _inp in re.finditer(r'<input\s+([^>]+)>', content, re.IGNORECASE):
        _tm = re.search(r'type=["\']([^"\']+)["\']', _inp.group(1), re.IGNORECASE)
        if not _tm or _tm.group(1).lower() != "checkbox":
            warnings.append("<input> in a Rich Message should be type='checkbox'; other input types are not supported.")

    # 7. Map dimensions validation (<tg-map>)
    map_tags = re.findall(r'<tg-map\s+([^>]+)>', content, re.IGNORECASE)
    for map_attr_str in map_tags:
        if not re.search(r'lat=["\'][^"\']+["\']', map_attr_str, re.IGNORECASE) or not re.search(r'long=["\'][^"\']+["\']', map_attr_str, re.IGNORECASE):
            issues.append("<tg-map> requires both 'lat' and 'long' attributes.")
        w_match = re.search(r'width=["\'](\d+)["\']', map_attr_str, re.IGNORECASE)
        h_match = re.search(r'height=["\'](\d+)["\']', map_attr_str, re.IGNORECASE)
        if w_match and h_match:
            w, h = int(w_match.group(1)), int(h_match.group(1))
            if w + h > MAX_MAP_DIMENSION_SUM:
                issues.append(f"Map dimensions sum ({w + h}) must not exceed {MAX_MAP_DIMENSION_SUM}.")
            if h > 0 and (w / h > MAX_MAP_ASPECT_RATIO or h / w > MAX_MAP_ASPECT_RATIO):
                issues.append(f"Map aspect ratio ({w}/{h}) must not exceed {MAX_MAP_ASPECT_RATIO}.")

    # 8. Date-Time (<tg-time>) format validation
    time_tags = re.findall(r'<tg-time\s+([^>]+)>', content, re.IGNORECASE)
    for time_attr_str in time_tags:
        if not re.search(r'unix=["\']\d+["\']', time_attr_str, re.IGNORECASE):
            issues.append("<tg-time> requires a 'unix' attribute.")
        fmt_match = re.search(r'format=["\']([^"\']+)["\']', time_attr_str, re.IGNORECASE)
        if fmt_match:
            fmt_val = fmt_match.group(1)
            if not TG_TIME_FORMAT_REGEX.match(fmt_val):
                issues.append(
                    f"Invalid <tg-time> format attribute '{fmt_val}'. "
                    "Telegram specification requires format to match regex 'r|w?[dD]?[tT]?' (e.g., 'wDT', 'r', 'd', 't')."
                )

    # 8b. <tg-emoji> emoji-id must be numeric
    for _em in re.finditer(r'<tg-emoji\s+([^>]+)>', content, re.IGNORECASE):
        _idm = re.search(r'emoji-id=["\']([^"\']+)["\']', _em.group(1), re.IGNORECASE)
        if not _idm:
            issues.append("<tg-emoji> requires an 'emoji-id' attribute.")
        elif not _idm.group(1).isdigit():
            issues.append(f"<tg-emoji> emoji-id '{_idm.group(1)}' must be numeric.")

    # 9. General document file (<tg-document>) validation
    doc_tags = re.findall(r'<tg-document\s+([^>]+)>', content, re.IGNORECASE)
    for doc_attr_str in doc_tags:
        if not re.search(r'src=["\']([^"\']+)["\']', doc_attr_str, re.IGNORECASE):
            issues.append("<tg-document> tag must specify a 'src' attribute (e.g. src='https://...' or src='tg://document?id=...').")

    # 10. Named HTML entity validation
    named_entities = re.findall(r'&([a-zA-Z]+);', content)
    for ent in set(named_entities):
        if ent.lower() not in VALID_NAMED_ENTITIES:
            warnings.append(
                f"Named entity '&{ent};' is not in Telegram's strictly supported list: "
                f"({', '.join(sorted(VALID_NAMED_ENTITIES))}). "
                "Telegram may reject this entity or fail to parse. Use numeric entity (e.g., &#...) or actual UTF-8 character instead."
            )

    # 11. HTML tag legality & balancing
    self_closing = {'img', 'hr', 'br', 'input', 'tg-map'}
    
    # Match opening tags (excluding explicitly self-closing with />)
    all_open_tag_matches = re.finditer(r'<([a-zA-Z0-9_\-]+)(?:\s+[^>]*?)?(\s*/?)>', content)
    open_tags: List[str] = []
    for match in all_open_tag_matches:
        tag_name = match.group(1).lower()
        is_slash_closing = match.group(2).endswith('/')
        if tag_name not in VALID_HTML_TAGS:
            issues.append(f"Unsupported HTML tag <{tag_name}> used. Refer to official Bot API 10.1-10.5 tag catalog.")
        if tag_name not in self_closing and not is_slash_closing:
            open_tags.append(tag_name)

    closing_tags = [t.lower() for t in re.findall(r'</([a-zA-Z0-9_\-]+)>', content)]

    for tag in set(open_tags):
        open_count = open_tags.count(tag)
        close_count = closing_tags.count(tag)
        if open_count != close_count:
            issues.append(f"Unbalanced HTML tag <{tag}>: {open_count} open vs {close_count} close.")

    # 12. LaTeX math delimiter balancing — only paired delimiters count.
    # A lone $ in a price ("$28.99", "$5") is NOT LaTeX and must not fail.
    _latex = content
    double_dollars = len(re.findall(r'\$\$', _latex))
    if double_dollars % 2 != 0:
        issues.append("Odd number of double dollar signs ($$); display block LaTeX formula is unclosed.")
    _latex = re.sub(r'\$\$.*?\$\$', '', _latex, flags=re.DOTALL)
    _latex = re.sub(r'(?<!\$)\$(?!\$)[^$\n]{1,500}?\$(?!\$)', '', _latex)
    # Remaining $: ignore price-like $ followed by a digit; flag others.
    for _m in re.finditer(r'\$', _latex):
        _after = _latex[_m.end():_m.end() + 1]
        if _after.isdigit():
            continue
        issues.append("Unclosed inline LaTeX formula: a '$' has no matching closing '$' (prices like $28.99 are ignored).")
        break

    # 13. Markdown syntax inside restricted HTML block tags
    if content_type == "html":
        restricted_tags = re.findall(r'<(p|h[1-6]|table|blockquote)(?:\s+[^>]*)?>(.*?)</\1>', content, re.DOTALL | re.IGNORECASE)
        for tag_name, inner_content in restricted_tags:
            if re.search(r'(?:\*\*[^*]+\*\*|~~[^~]+~~|==[^=]+==|#{1,6}\s)', inner_content):
                warnings.append(
                    f"Markdown formatting detected inside block tag <{tag_name}>. "
                    "Markdown does not parse inside HTML block tags, except for <details>, <tg-collage>, and <tg-slideshow>."
                )
                break

    # 14. Auto-Copy check (Monospace tap-to-copy recommendation)
    id_pattern = re.compile(r'(?:#?(?:INV|ORD|TRK|TXN|ID|REF)-\d{4,}|0x[a-fA-F0-9]{30,})', re.IGNORECASE)
    raw_ids = id_pattern.findall(re.sub(r'<code>.*?</code>|<pre>.*?</pre>|`[^`]+`', '', content, flags=re.DOTALL))
    if raw_ids:
        warnings.append(
            f"Found unformatted identifier(s) like '{raw_ids[0]}'. "
            "Consider wrapping IDs, tokens, hashes, and crypto addresses in <code>...</code> or `<pre>...</pre>` "
            "to enable Telegram mobile's native 1-tap Auto-Copy feature."
        )

    rtl_suggested = is_persian_arabic(content)

    return {
        "valid": len(issues) == 0,
        "char_count": char_len,
        "raw_char_count": raw_char_count,
        "block_count": block_count if "block_count" in locals() else 0,
        "nesting_depth": nesting_depth if "nesting_depth" in locals() else 0,
        "media_count": media_count if "media_count" in locals() else 0,
        "issues": issues,
        "warnings": warnings,
        "is_rtl_suggested": rtl_suggested,
        "is_draft": is_draft
    }


def prepare_rich_payload(content, is_rtl: Optional[bool] = None, content_type: str = "markdown", is_draft: bool = False) -> Dict[str, Any]:
    """
    Constructs a valid InputRichMessage payload adhering to single-mode input rules.
    content_type: 'markdown', 'html', or 'blocks' (a JSON string, or a list/dict
    of InputRichBlock objects). For blocks, the payload is {"blocks": [...]}.
    """
    if content_type in ("blocks", "json"):
        if isinstance(content, str):
            try:
                parsed = json.loads(content)
            except Exception as e:
                raise ValueError(f"Blocks content is not valid JSON: {e}")
        else:
            parsed = content
        if isinstance(parsed, dict) and "blocks" in parsed:
            parsed = parsed["blocks"]
        if not isinstance(parsed, list):
            raise ValueError("Blocks payload must be a JSON array of blocks.")
        _br = validate_rich_blocks(parsed)
        if not _br["valid"]:
            raise ValueError("Content validation failed:\n" + "\n".join(_br["issues"]))
        actual_rtl = is_persian_arabic(json.dumps(parsed, ensure_ascii=False)) if is_rtl is None else is_rtl
        return {"blocks": parsed, "is_rtl": bool(actual_rtl)}

    report = validate_rich_content(content, content_type=content_type, is_draft=is_draft)

    if not report["valid"]:
        raise ValueError("Content validation failed:\n" + "\n".join(report["issues"]))

    actual_rtl = report["is_rtl_suggested"] if is_rtl is None else is_rtl

    rich_dict: Dict[str, Any] = {
        "is_rtl": bool(actual_rtl)
    }

    if content_type == "markdown":
        rich_dict["markdown"] = content
    elif content_type == "html":
        rich_dict["html"] = content
    else:
        raise ValueError("content_type must be 'markdown', 'html', or 'blocks'.")

    return rich_dict


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python converter.py <file_path> [--draft] [--widget] [--blocks]")
        sys.exit(1)

    file_path = sys.argv[1]
    is_draft_mode = "--draft" in sys.argv

    if "--widget" in sys.argv:
        with open(file_path, "r", encoding="utf-8") as f:
            widget_html = f.read()
        res = validate_widget_html(widget_html)
        print("=" * 60)
        print(f"Widget Validation Report: {file_path}")
        print(f"Raw: {res['raw_bytes']} / {WIDGET_MAX_HTML_BYTES} bytes | Compressed (zlib-9): {res['compressed_bytes']} / {WIDGET_MAX_COMPRESSED_BYTES} bytes")
        print(f"Overall Status: {'✅ VALID (size/sandbox) — but BLOCKED for general bots in production' if res['valid'] else '❌ VALIDATION FAILED'}")
        for issue in res["issues"]:
            print(f"  - {issue}")
        for warning in res["warnings"]:
            print(f"  ⚠️ {warning}")
        print("=" * 60)
        sys.exit(0 if res["valid"] else 1)

    if "--blocks" in sys.argv:
        with open(file_path, "r", encoding="utf-8") as f:
            blocks_content = f.read()
        res = validate_rich_content(blocks_content, content_type="blocks", is_draft=is_draft_mode)
        print("=" * 60)
        print(f"Blocks Validation Report: {file_path}")
        print(f"Overall Status: {'✅ VALID' if res['valid'] else '❌ VALIDATION FAILED'}")
        for issue in res["issues"]:
            print(f"  - {issue}")
        for warning in res["warnings"]:
            print(f"  ⚠️ {warning}")
        print("=" * 60)
        sys.exit(0 if res["valid"] else 1)

    with open(file_path, "r", encoding="utf-8") as f:
        file_content = f.read()

    ext = "html" if file_path.endswith(".html") else "blocks" if file_path.endswith(".json") else "markdown"
    result = validate_rich_content(file_content, content_type=ext, is_draft=is_draft_mode)

    print("=" * 60)
    print(f"Validation Report: {file_path}")
    print(f"Content Type: {ext.upper()} | Mode: {'Ephemeral Draft (sendRichMessageDraft)' if is_draft_mode else 'Final Message (sendRichMessage)'}")
    print(f"Character Count: {result['char_count']} / {MAX_CHARACTERS}")
    print(f"Suggested Direction: {'Right-to-Left (RTL)' if result['is_rtl_suggested'] else 'Left-to-Right (LTR)'}")
    print(f"Overall Status: {'✅ VALID & STANDARD' if result['valid'] else '❌ VALIDATION FAILED'}")

    if result["issues"]:
        print("\n❌ Blocking Issues:")
        for issue in result["issues"]:
            print(f"  - {issue}")

    if result["warnings"]:
        print("\n⚠️ Warnings & Optimization Tips:")
        for warning in result["warnings"]:
            print(f"  - {warning}")
    print("=" * 60)

    if not result["valid"]:
        sys.exit(1)
