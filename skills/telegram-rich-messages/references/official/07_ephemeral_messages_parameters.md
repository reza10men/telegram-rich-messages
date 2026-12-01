# Ephemeral Message Parameters in Rich Messages
> Source: https://core.telegram.org/bots/api/types/ephemeralmessageparameters.md  
> Canonical Location: `https://core.telegram.org/bots/api#ephemeralmessageparameters`

Introduced in Bot API 10.2 and enhanced in Bot API 10.3, ephemeral messages allow bots to display private views, whispers, or personalized Rich Messages inside groups and supergroups, visible only to a specific user.

In Bot API 10.3, the parameter `ephemeral_message_parameters` was added directly to `sendRichMessage`.

**Bot API 10.4:** a callback-only ephemeral reply is possible — `ephemeral_message_parameters` with only `callback_query_id`, without `receiver_user_id`, and `chat_id` is optional in that case (except channel direct-message chats).

---

## `EphemeralMessageParameters` Object

| Field | Type | Description |
| :--- | :--- | :--- |
| `receiver_user_id` | Integer | *Optional in 10.4 (callback-only case).* Identifier of the user who will receive the message. It is not guaranteed that the user will receive the message, especially if they are offline. |
| `callback_query_id` | String | *Optional*. Identifier of the callback query which triggered the message, if any. |
| `replace_callback_query_message` | Boolean | *Optional*. Pass *True* if the ephemeral message must be shown in place of the original message (overlay view). Must be *False* for callback queries from ephemeral messages. |

**Rules (Bot API 10.2–10.4):** exactly one of `receiver_user_id` / `callback_query_id` must be present. If both are given, `receiver_user_id` must be the user who pressed the button. `receiver_user_id` must be omitted for messages sent in chats where the bot isn't a member, unless the message is a reply to an ephemeral message. Any bot may answer ephemerally only **within 15 seconds** of an eligible action (a callback query, or an incoming ephemeral message); a bot that is a chat administrator may send an ephemeral message to any non-bot member at any time. Delivery is **not guaranteed**, especially if the user is offline. `answerCallbackQuery` must still be called.

---

## Use Cases with Rich Messages

1. **Overlay Cart / Personal Breakdown:**
   When a user clicks "View My Order" on a public group post, the bot calls `sendRichMessage` with:
   ```json
   {
     "chat_id": -1001234567890,
     "ephemeral_message_parameters": {
       "receiver_user_id": 987654321,
       "callback_query_id": "cb_query_102",
       "replace_callback_query_message": true
     },
     "rich_message": {
       "html": "<h3>Your Personal Order</h3><table bordered compact>...</table>"
     }
   }
   ```
   The message is seamlessly rendered exclusively for that user without disturbing other group participants.

2. **Ephemeral Editing & Deletion:**
   - `editEphemeralMessageText` (supports `rich_message` parameter)
   - `deleteEphemeralMessage`

## Ephemeral Edit / Delete Methods (Bot API 10.2–10.3)

Ephemeral messages have `message_id` **0**; they are addressed by the triple (`chat_id`, `receiver_user_id`, `ephemeral_message_id`):

| Method | Key parameters | Returns |
| :--- | :--- | :--- |
| `editEphemeralMessageText` | Same triple (all required); `text` 1–4,096 **or** `rich_message`; `parse_mode`, `entities`, `link_preview_options`, `reply_markup` | `True` (delivery not guaranteed) |
| `editEphemeralMessageMedia` | Same triple; new media (new-file upload since 10.3) | `True` |
| `editEphemeralMessageCaption` | Same triple; caption (`show_caption_above_media` since 10.3) | `True` |
| `editEphemeralMessageReplyMarkup` | Same triple; `reply_markup` | `True` |
| `deleteEphemeralMessage` | Same triple | `True` |
