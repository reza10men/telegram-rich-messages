# Ephemeral Message Parameters in Rich Messages
> Source: https://core.telegram.org/bots/api/types/ephemeralmessageparameters.md  
> Canonical Location: `https://core.telegram.org/bots/api#ephemeralmessageparameters`

Introduced in Bot API 10.2 and enhanced in Bot API 10.3, ephemeral messages allow bots to display private views, whispers, or personalized Rich Messages inside groups and supergroups, visible only to a specific user.

In Bot API 10.3, the parameter `ephemeral_message_parameters` was added directly to `sendRichMessage`.

In Bot API 10.4, a callback-only ephemeral reply is possible: `ephemeral_message_parameters` with only `callback_query_id`, without `receiver_user_id`, and `chat_id` is optional in that case.

---

## `EphemeralMessageParameters` Object

| Field | Type | Description |
| :--- | :--- | :--- |
| `receiver_user_id` | Integer | Identifier of the user who will receive the message. It is not guaranteed that the user will receive the message, especially if they are offline. |
| `callback_query_id` | String | *Optional*. Identifier of the callback query which triggered the message, if any. |
| `replace_callback_query_message` | Boolean | *Optional*. Pass *True* if the ephemeral message must be shown in place of the original message (overlay view). Must be *False* for callback queries from ephemeral messages. |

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
