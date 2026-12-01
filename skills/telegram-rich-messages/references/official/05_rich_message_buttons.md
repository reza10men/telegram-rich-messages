# Rich Message Buttons Specification
> Source: https://core.telegram.org/bots/api/types/richmessagebutton.md  
> Canonical Location: `https://core.telegram.org/bots/api#richmessagebutton` & `#inputrichblockbuttons`

Buttons in Telegram Rich Messages can be embedded inline directly within paragraphs (`<p>...<tg-button>...</tg-button></p>`) or organized into flex rows with custom alignment using `<tg-button-row align="left|center|right">`.

---

## 1. `RichMessageButton` Object

This object represents a button in a `RichMessage`. Exactly **one** of the fields other than `text` and `style` must be used to specify the type of the button.

| Field | Type | Description |
| :--- | :--- | :--- |
| `text` | [RichText](/bots/api/types/richtext.md) | Text of the button. May contain only plain text, `RichTextCustomEmoji` and `RichTextDateTime` entities. |
| `style` | String | *Optional*. Style of the button. Must be one of `"danger"`, `"success"`, `"primary"`, or `"link"` (the button is shown as a regular link without borders). Apps may use theme-specific colors for the button background and text based on the style. **The style "link" is allowed only for callback buttons.** |
| `url` | String | *Optional*. HTTP or tg:// URL to be opened when the button is pressed. Links `tg://user?id=<user_id>` can be used to mention a user by their identifier. |
| `callback_data` | String | *Optional*. Data to be sent in a callback query to the bot when the button is pressed, 1-64 bytes. |
| `web_app` | [WebAppInfo](/bots/api/types/webappinfo.md) | *Optional*. Description of the Web App (Mini App) that will be launched. Available only in private chats between a user and the bot. Not supported for messages sent on behalf of a business account. |
| `login_url` | [LoginUrl](/bots/api/types/loginurl.md) | *Optional*. An HTTPS URL used to automatically authorize the user via Telegram Login. In HTML syntax, attributes `forward-text` and `request-write-access` are supported. Not supported for ephemeral messages. |
| `switch_inline_query` | String | *Optional*. Prompts the user to select one of their chats, open that chat and insert the bot's username and the specified inline query in the input field. |
| `switch_inline_query_current_chat` | String | *Optional*. Inserts the bot's username and the specified inline query in the current chat's input field. Not supported in channels. |
| `switch_inline_query_chosen_chat` | [SwitchInlineQueryChosenChat](/bots/api/types/switchinlinequerychosenchat.md) | *Optional*. Prompts the user to select one of their chats of the specified type. Supports HTML attributes: `allow-user-chats`, `allow-bot-chats`, `allow-group-chats`, `allow-channel-chats`. |
| `copy_text` | [CopyTextButton](/bots/api/types/copytextbutton.md) | *Optional*. A button that copies the specified text to the clipboard. |
| `disabled` | [DisabledButton](/bots/api/types/disabledbutton.md) | *Optional*. If set, then the button is disabled and does nothing. Supports styles such as `style="primary"`. |

---

## 2. `InputRichBlockButtons` Object (`<tg-button-row>`)

A block containing a list of buttons that are shown in one row, corresponding to the custom HTML tag `<tg-button-row>`.

| Field | Type | Description |
| :--- | :--- | :--- |
| `type` | String | Type of the block, always `"buttons"` |
| `buttons` | Array of `RichMessageButton` | List of 1-8 buttons to send |
| `align` | String | *Optional*. Horizontal alignment of the buttons. Currently, must be one of `"left"`, `"center"`, or `"right"`. |

---

## 3. Formatting Inside Buttons (Bot API 10.3)

Buttons may contain rich nested entities:
- Custom Emoji: `<tg-emoji emoji-id="...">👍</tg-emoji>`
- Locale-Adaptive Date-Time: `<tg-time unix="1647531900" format="wDT">22:45 tomorrow</tg-time>`

Example in HTML mode:
```html
<p>
  Inline action:
  <tg-button type="callback_data" style="primary" data="ping">
    Ping <tg-emoji emoji-id="5368324170671202286">⚡️</tg-emoji>
  </tg-button>
</p>

<tg-button-row align="center">
  <tg-button type="copy_text" style="success" text="PROMO2026">📋 Copy Code</tg-button>
  <tg-button type="disabled" style="danger">Sold Out</tg-button>
</tg-button-row>
```

> **Note (Bot API 10.4/10.5):** `login_url` also requires a domain set up via @BotFather (see `01_rich_messages_specification.md`). `callback_data` is 1–64 bytes; exceeding it returns `BUTTON_DATA_INVALID`.
