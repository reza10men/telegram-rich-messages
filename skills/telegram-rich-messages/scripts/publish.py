#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Telegram Rich Messages Production Publisher (Bot API 10.1-10.5)
-----------------------------------------------------------------
Zero-dependency publishing module for Telegram Rich Messages, supporting persistent
delivery (sendRichMessage), live AI streaming drafts (sendRichMessageDraft),
and message editing (editMessageText).
Based on the official Telegram Bot API 10.1–10.5 specification.
"""

import os
import sys
import time
import json
import argparse
from typing import Optional, Dict, Any, Union

# Ensure UTF-8 console output across Windows, Linux, and macOS
if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    import urllib.request
    import urllib.error
    HAS_REQUESTS = False

from converter import validate_rich_content, is_persian_arabic, prepare_rich_payload


def _http_post_json(url: str, payload: dict, timeout: int = 25) -> tuple[int, dict]:
    """Sends HTTP POST request supporting both requests and python standard urllib (Zero-Dependency)."""
    headers = {"Content-Type": "application/json"}
    if HAS_REQUESTS:
        res = requests.post(url, json=payload, headers=headers, timeout=timeout)
        try:
            return res.status_code, res.json()
        except Exception:
            return res.status_code, {"ok": False, "description": res.text}
    else:
        data_bytes = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(url, data=data_bytes, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as response:
                status_code = response.getcode()
                body = response.read().decode("utf-8")
                return status_code, json.loads(body)
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8")
            try:
                return e.code, json.loads(err_body)
            except Exception:
                return e.code, {"ok": False, "description": err_body}
        except Exception as e:
            return 500, {"ok": False, "description": str(e)}


def send_telegram_rich_message(
    bot_token: str,
    chat_id: Union[int, str],
    content: str,
    content_type: str = "markdown",
    is_rtl: Optional[bool] = None,
    disable_notification: bool = False,
    protect_content: bool = False,
    allow_paid_broadcast: bool = False,
    message_thread_id: Optional[int] = None,
    direct_messages_topic_id: Optional[int] = None,
    business_connection_id: Optional[str] = None,
    ephemeral_message_parameters: Optional[Dict[str, Any]] = None,
    message_effect_id: Optional[str] = None,
    skip_entity_detection: bool = False,
    base_url: str = "https://api.telegram.org",
    validate: bool = True,
    max_retries: int = 3
) -> Dict[str, Any]:
    """
    Sends a permanent and persistent Rich Message via the sendRichMessage API method.
    """
    if validate:
        report = validate_rich_content(content, content_type=content_type, is_draft=False)
        if not report["valid"]:
            raise ValueError("Content validation failed:\n" + "\n".join(report["issues"]))
        if is_rtl is None:
            is_rtl = report["is_rtl_suggested"]
    else:
        if is_rtl is None:
            is_rtl = is_persian_arabic(content)

    url = f"{base_url.rstrip('/')}/bot{bot_token}/sendRichMessage"

    rich_dict = prepare_rich_payload(content, is_rtl=is_rtl, content_type=content_type, is_draft=False)
    if skip_entity_detection:
        rich_dict["skip_entity_detection"] = True

    payload: Dict[str, Any] = {
        "chat_id": chat_id,
        "rich_message": rich_dict,
        "disable_notification": disable_notification,
        "protect_content": protect_content
    }

    if allow_paid_broadcast:
        payload["allow_paid_broadcast"] = True
    if message_thread_id is not None:
        payload["message_thread_id"] = message_thread_id
    if direct_messages_topic_id is not None:
        payload["direct_messages_topic_id"] = direct_messages_topic_id
    if business_connection_id:
        payload["business_connection_id"] = business_connection_id
    if ephemeral_message_parameters:
        payload["ephemeral_message_parameters"] = ephemeral_message_parameters
    if message_effect_id:
        payload["message_effect_id"] = message_effect_id

    for attempt in range(1, max_retries + 1):
        try:
            status_code, data = _http_post_json(url, payload, timeout=25)

            # Handle rate limit (HTTP 429)
            if status_code == 429:
                retry_after = data.get("parameters", {}).get("retry_after", 3)
                print(f"⚠️ Rate limited (HTTP 429). Retrying after {retry_after}s (attempt {attempt}/{max_retries})...")
                time.sleep(retry_after + 0.5)
                continue

            if not data.get("ok"):
                error_desc = data.get("description", "Unknown Telegram error")
                if attempt == max_retries:
                    return {"ok": False, "error": error_desc, "raw": data}
                print(f"⚠️ Telegram API error ({error_desc}), retrying {attempt}/{max_retries}...")
                time.sleep(1.5)
                continue

            return data

        except Exception as e:
            if attempt == max_retries:
                return {"ok": False, "error": str(e)}
            print(f"⚠️ Network error: {e}, retrying {attempt}/{max_retries}...")
            time.sleep(2)

    return {"ok": False, "error": "All sending attempts exhausted."}


def send_telegram_rich_draft(
    bot_token: str,
    chat_id: int,
    content: str,
    draft_id: int = 1,
    content_type: str = "markdown",
    is_rtl: Optional[bool] = None,
    can_stop: bool = True,
    keep_on_stop: bool = True,
    message_thread_id: Optional[int] = None,
    skip_entity_detection: bool = False,
    base_url: str = "https://api.telegram.org",
    validate: bool = True
) -> Dict[str, Any]:
    """
    Streams a 30-second ephemeral draft for live AI streaming (sendRichMessageDraft).
    May include the <tg-thinking> tag.
    """
    if validate:
        report = validate_rich_content(content, content_type=content_type, is_draft=True)
        if not report["valid"]:
            raise ValueError("Draft validation failed:\n" + "\n".join(report["issues"]))
        if is_rtl is None:
            is_rtl = report["is_rtl_suggested"]
    else:
        if is_rtl is None:
            is_rtl = is_persian_arabic(content)

    url = f"{base_url.rstrip('/')}/bot{bot_token}/sendRichMessageDraft"

    rich_dict = prepare_rich_payload(content, is_rtl=is_rtl, content_type=content_type, is_draft=True)
    if skip_entity_detection:
        rich_dict["skip_entity_detection"] = True

    payload: Dict[str, Any] = {
        "chat_id": chat_id,
        "draft_id": draft_id,
        "rich_message": rich_dict,
        "can_stop": can_stop,
        "keep_on_stop": keep_on_stop
    }

    if message_thread_id is not None:
        payload["message_thread_id"] = message_thread_id

    try:
        status_code, data = _http_post_json(url, payload, timeout=12)
        return data
    except Exception as e:
        return {"ok": False, "error": str(e)}


def edit_telegram_rich_message(
    bot_token: str,
    chat_id: Union[int, str],
    message_id: int,
    content: str,
    content_type: str = "markdown",
    is_rtl: Optional[bool] = None,
    business_connection_id: Optional[str] = None,
    base_url: str = "https://api.telegram.org",
    validate: bool = True
) -> Dict[str, Any]:
    """
    Edits an existing message with updated Rich Message content (editMessageText).
    """
    if validate:
        report = validate_rich_content(content, content_type=content_type, is_draft=False)
        if not report["valid"]:
            raise ValueError("Edit validation failed:\n" + "\n".join(report["issues"]))
        if is_rtl is None:
            is_rtl = report["is_rtl_suggested"]
    else:
        if is_rtl is None:
            is_rtl = is_persian_arabic(content)

    url = f"{base_url.rstrip('/')}/bot{bot_token}/editMessageText"

    rich_dict = prepare_rich_payload(content, is_rtl=is_rtl, content_type=content_type, is_draft=False)

    payload: Dict[str, Any] = {
        "chat_id": chat_id,
        "message_id": message_id,
        "rich_message": rich_dict
    }

    if business_connection_id:
        payload["business_connection_id"] = business_connection_id

    try:
        status_code, data = _http_post_json(url, payload, timeout=25)
        return data
    except Exception as e:
        return {"ok": False, "error": str(e)}


def send_telegram_reaction(
    bot_token: str,
    chat_id: Union[int, str],
    message_id: int,
    emoji: str = "👍",
    base_url: str = "https://api.telegram.org"
) -> Dict[str, Any]:
    """
    Sends a zero-friction emoji reaction to a message using setMessageReaction.
    Provides instant acknowledgment (Level 0 friction) before heavy processing.
    """
    url = f"{base_url.rstrip('/')}/bot{bot_token}/setMessageReaction"
    payload: Dict[str, Any] = {
        "chat_id": chat_id,
        "message_id": message_id,
        "reaction": [{"type": "emoji", "emoji": emoji}]
    }
    try:
        status_code, data = _http_post_json(url, payload, timeout=15)
        return data
    except Exception as e:
        return {"ok": False, "error": str(e)}


def send_telegram_widget(
    bot_token: str,
    chat_id: Union[int, str],
    html: str,
    caption: Optional[str] = None,
    base_url: str = "https://api.telegram.org",
) -> Dict[str, Any]:
    """Send an HTML widget via sendWidget (Bot API 10.4).

    NOTE: blocked for general bots in production since Nov 13, 2026
    (400 INPUT_MEDIA_WIDGET_NOT_ALLOWED; not restored in 10.5).
    This validates size first and returns Telegram's error unchanged —
    do not retry it in production. Use only on the test server.
    """
    from converter import validate_widget_html
    report = validate_widget_html(html)
    if not report["valid"]:
        return {"ok": False, "error": "Widget validation failed: " + "; ".join(report["issues"])}
    print(f"⚠️ Widget send attempted — general bots are blocked in production since Nov 13, 2026 (10.5 did not restore it). Raw {report['raw_bytes']} bytes, compressed {report['compressed_bytes']} bytes.")
    url = f"{base_url.rstrip('/')}/bot{bot_token}/sendWidget"
    payload: Dict[str, Any] = {"chat_id": chat_id, "html": html}
    if caption:
        payload["caption"] = caption
    try:
        _status, data = _http_post_json(url, payload, timeout=25)
        return data
    except Exception as e:
        return {"ok": False, "error": str(e)}


def main():
    parser = argparse.ArgumentParser(
        description="Telegram Rich Messages Publisher — Send, stream, and edit rich articles and messages in Telegram (Bot API 10.1-10.5)"
    )
    parser.add_argument("-t", "--token", help="Telegram Bot Token (or TELEGRAM_BOT_TOKEN env var)")
    parser.add_argument("-c", "--chat-id", help="Destination chat ID or channel @username (or TELEGRAM_CHAT_ID env var)")
    parser.add_argument("-f", "--file", help="Path to Markdown or HTML content file")
    parser.add_argument("--text", help="Direct Markdown message string")
    parser.add_argument("--html", help="Direct HTML message string")
    parser.add_argument("--rtl", action="store_true", help="Force Right-to-Left (RTL) document direction")
    parser.add_argument("--ltr", action="store_true", help="Force Left-to-Right (LTR) document direction")
    parser.add_argument("--draft", action="store_true", help="Stream as 30s ephemeral draft (sendRichMessageDraft)")
    parser.add_argument("--draft-id", type=int, default=1, help="Unique numeric draft ID (default: 1)")
    parser.add_argument("--can-stop", action="store_true", default=True, help="Display Stop button in draft mode")
    parser.add_argument("--keep-on-stop", action="store_true", default=True, help="Retain draft content on screen if user clicks Stop")
    parser.add_argument("--edit", type=int, help="Target message_id to edit using editMessageText")
    parser.add_argument("-m", "--message-id", type=int, help="Target message ID (required for --react, alternative to --edit)")
    parser.add_argument("--react", help="Send zero-friction emoji reaction (e.g. 👍, 🔥, ⚡, 👀) to target message via setMessageReaction")
    parser.add_argument("--silent", action="store_true", help="Send silently without notification alert")
    parser.add_argument("--protect", action="store_true", help="Protect content from saving and forwarding")
    parser.add_argument("--paid-broadcast", action="store_true", help="Bypass broadcast limits using Telegram Stars")
    parser.add_argument("--thread-id", type=int, help="Supergroup topic message_thread_id")
    parser.add_argument("--direct-topic-id", type=int, help="Channel direct messages topic ID")
    parser.add_argument("--effect-id", help="Telegram message effect ID (private chats only)")
    parser.add_argument("--ephemeral-user-id", type=int, help="Send as ephemeral message visible only to specified user ID")
    parser.add_argument("--ephemeral-callback-id", help="Callback query ID for ephemeral response")
    parser.add_argument("--replace-callback", action="store_true", help="Replace original message with ephemeral view")
    parser.add_argument("--skip-entity-detection", action="store_true", help="Skip automatic URL/mention detection")
    parser.add_argument("--widget-file", help="Send an HTML widget file via sendWidget (Bot API 10.4; blocked for general bots in production since Nov 13, 2026)")
    parser.add_argument("--base-url", default=os.getenv("TELEGRAM_API_BASE", "https://api.telegram.org"), help="Bot API server base URL")
    parser.add_argument("--no-validate", action="store_true", help="Disable pre-flight validation")

    args = parser.parse_args()

    token = args.token or os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = args.chat_id or os.getenv("TELEGRAM_CHAT_ID")

    if not token:
        print("❌ Error: Telegram bot token not provided. Use -t or TELEGRAM_BOT_TOKEN environment variable.")
        sys.exit(1)

    if not chat_id:
        print("❌ Error: Destination chat_id not provided. Use -c or TELEGRAM_CHAT_ID environment variable.")
        sys.exit(1)

    # Level 0 Friction: Instant emoji reaction
    if args.react:
        target_msg_id = args.message_id or args.edit
        if not target_msg_id:
            print("❌ Error: --react requires target message ID via -m / --message-id or --edit.")
            sys.exit(1)
        print(f"⚡ Sending reaction '{args.react}' to message {target_msg_id} in chat {chat_id}...")
        res = send_telegram_reaction(
            bot_token=token,
            chat_id=chat_id,
            message_id=target_msg_id,
            emoji=args.react,
            base_url=args.base_url
        )
        if res.get("ok"):
            print(f"✅ Reaction '{args.react}' sent successfully to message {target_msg_id}!")
            sys.exit(0)
        else:
            print(f"❌ Failed to send reaction: {res.get('description') or res.get('error')}")
            sys.exit(1)

    # Widget send (Bot API 10.4) — separate path, no rich-message content needed
    if args.widget_file:
        if not os.path.exists(args.widget_file):
            print(f"❌ Error: File '{args.widget_file}' not found.")
            sys.exit(1)
        with open(args.widget_file, "r", encoding="utf-8") as f:
            widget_html = f.read()
        print("🧩 Sending widget via sendWidget...")
        res = send_telegram_widget(bot_token=token, chat_id=chat_id, html=widget_html, base_url=args.base_url)
        if res.get("ok"):
            print("✅ Widget sent!")
            sys.exit(0)
        print(f"❌ Widget send failed: {res.get('description') or res.get('error')}")
        sys.exit(1)

    content = ""
    content_type = "markdown"

    if args.file:
        if not os.path.exists(args.file):
            print(f"❌ Error: File '{args.file}' not found.")
            sys.exit(1)
        with open(args.file, "r", encoding="utf-8") as f:
            content = f.read()
        content_type = "html" if args.file.endswith(".html") else "markdown"
    elif args.html:
        content = args.html
        content_type = "html"
    elif args.text:
        content = args.text
        content_type = "markdown"
    else:
        print("❌ Error: No content provided. Specify -f, --text, or --html.")
        sys.exit(1)

    is_rtl = None
    if args.rtl:
        is_rtl = True
    elif args.ltr:
        is_rtl = False

    # Ephemeral parameters payload (Bot API 10.4: callback-only reply needs
    # neither receiver_user_id nor chat_id)
    ephemeral_params = None
    if args.ephemeral_user_id or args.ephemeral_callback_id:
        ephemeral_params = {}
        if args.ephemeral_user_id:
            ephemeral_params["receiver_user_id"] = args.ephemeral_user_id
        if args.ephemeral_callback_id:
            ephemeral_params["callback_query_id"] = args.ephemeral_callback_id
        if args.replace_callback:
            ephemeral_params["replace_callback_query_message"] = True

    if args.draft:
        try:
            numeric_chat_id = int(chat_id)
        except ValueError:
            print("❌ Error: sendRichMessageDraft requires a numeric private chat ID.")
            sys.exit(1)

        print(f"📡 Streaming ephemeral draft (draft_id={args.draft_id}) to chat {numeric_chat_id}...")
        res = send_telegram_rich_draft(
            bot_token=token,
            chat_id=numeric_chat_id,
            content=content,
            draft_id=args.draft_id,
            content_type=content_type,
            is_rtl=is_rtl,
            can_stop=args.can_stop,
            keep_on_stop=args.keep_on_stop,
            message_thread_id=args.thread_id,
            skip_entity_detection=args.skip_entity_detection,
            base_url=args.base_url,
            validate=not args.no_validate
        )
    elif args.edit or args.message_id:
        target_id = args.edit or args.message_id
        print(f"✏️ Editing message {target_id} in chat {chat_id}...")
        res = edit_telegram_rich_message(
            bot_token=token,
            chat_id=chat_id,
            message_id=target_id,
            content=content,
            content_type=content_type,
            is_rtl=is_rtl,
            base_url=args.base_url,
            validate=not args.no_validate
        )
    else:
        print(f"🚀 Publishing rich message to destination {chat_id}...")
        res = send_telegram_rich_message(
            bot_token=token,
            chat_id=chat_id,
            content=content,
            content_type=content_type,
            is_rtl=is_rtl,
            disable_notification=args.silent,
            protect_content=args.protect,
            allow_paid_broadcast=args.paid_broadcast,
            message_thread_id=args.thread_id,
            direct_messages_topic_id=args.direct_topic_id,
            ephemeral_message_parameters=ephemeral_params,
            message_effect_id=args.effect_id,
            skip_entity_detection=args.skip_entity_detection,
            base_url=args.base_url,
            validate=not args.no_validate
        )

    if res.get("ok"):
        print("✅ Operation completed successfully!")
        if "result" in res and isinstance(res["result"], dict):
            msg_id = res["result"].get("message_id")
            if msg_id:
                print(f"📌 Telegram Message ID: {msg_id}")
    else:
        err = res.get("description") or res.get("error") or "Unknown error"
        print(f"❌ Operation failed: {err}")
        sys.exit(1)


if __name__ == "__main__":
    main()
