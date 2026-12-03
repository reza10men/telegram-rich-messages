# Bot Settings — Bot API 10.5 (Nov 22, 2026)

Official mirror of the Bot Settings surface from core.telegram.org/bots/api
(`setMySettings`, `BotFullInfo`, `User`, `CallbackQuery`, `getMe`).
Verified 2026-12-02. Canonical source: https://core.telegram.org/bots/api

## 1. `setMySettings`

Use this method to change the settings of the bot. Settings that aren't specified
remain unchanged. Returns `True` on success.

| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `supports_inline_queries` | Boolean | Optional | Pass `True` to enable inline mode for the bot or `False` to disable it |
| `inline_query_placeholder` | String | Optional | New placeholder for inline queries, which is shown in the input field after the bot's username. Pass an empty string to use the default placeholder. |
| `needs_inline_query_location` | Boolean | Optional | Pass `True` to request the location of the user with every inline query to the bot or `False` to stop requesting it |
| `inline_feedback_share_denominator` | Integer | Optional | Denominator of the share of chosen inline results received by the bot; the bot receives 1 out of `inline_feedback_share_denominator` chosen results. Must be one of 1, 10, 100, or 1000. Pass 0 to stop receiving chosen inline results. |
| `can_join_groups` | Boolean | Optional | Pass `True` to allow adding the bot to groups or `False` to disallow it |
| `can_read_all_group_messages` | Boolean | Optional | Pass `True` to disable privacy mode for the bot or `False` to enable it |
| `can_connect_to_business` | Boolean | Optional | Pass `True` to allow connecting the bot to user accounts to manage them or `False` to disallow it |
| `can_manage_bots` | Boolean | Optional | Pass `True` to allow creating other bots that will be controlled by the bot or `False` to disallow it |
| `supports_guest_queries` | Boolean | Optional | Pass `True` to allow guest queries to the bot from chats it isn't a member of or `False` to disallow them |
| `supports_join_request_queries` | Boolean | Optional | Pass `True` to allow assigning the bot to process join request queries or `False` to disallow it |
| `has_topics_enabled` | Boolean | Optional | Pass `True` to enable forum topic mode in private chats with the bot or `False` to disable it |
| `allows_users_to_create_topics` | Boolean | Optional | Pass `True` to allow users to create and delete topics in private chats with the bot or `False` to disallow it |
| `has_topic_sidebar` | Boolean | Optional | Pass `True` to show topics in private chats with the bot in a sidebar or `False` to stop showing them in a sidebar |
| `can_communicate_with_bots` | Boolean | Optional | Pass `True` to allow the bot to communicate with other bots in groups, private chats, and through business accounts or `False` to disallow it |
| `callback_query_mode` | String | Optional | Mode in which the bot receives callback queries from buttons in messages sent by the bot. Must be one of "default" (the field `message` is always used and contains an InaccessibleMessage if the message is inaccessible to the bot), "auto" (the field `inline_message_id` is used instead of the field `message` if the message is inaccessible to the bot; the field `message` can still contain an inaccessible message if the message has just been deleted), or "inline" (the field `inline_message_id` is always used instead of the field `message`). |

## 2. `getMe`

A simple method for testing your bot's authentication token. Requires no
parameters. Returns information about the bot in the form of a `BotFullInfo`
object.

## 3. `BotFullInfo`

This object contains full information about the bot itself.

| Field | Type | Description |
| :--- | :--- | :--- |
| `id` | Integer | Unique identifier for this bot. This number may have more than 32 significant bits and some programming languages may have difficulty/silent defects in interpreting it. But it has at most 52 significant bits, so a 64-bit integer or double-precision float type is safe for storing this identifier. |
| `is_bot` | True | Always `True` |
| `first_name` | String | Bot's first name |
| `username` | String | *Optional*. Bot's username |
| `active_usernames` | Array of String | *Optional*. If non-empty, the list of all active usernames of the bot |
| `can_join_groups` | Boolean | `True`, if the bot can be added to groups |
| `can_read_all_group_messages` | Boolean | `True`, if privacy mode is disabled for the bot |
| `supports_guest_queries` | Boolean | `True`, if the bot supports guest queries from chats it is not a member of |
| `supports_inline_queries` | Boolean | `True`, if the bot supports inline queries |
| `inline_query_placeholder` | String | *Optional*. Placeholder for inline queries, which is shown in the input field after the bot's username; omitted if the default placeholder is used |
| `needs_inline_query_location` | Boolean | `True`, if the bot requests the location of the user with every inline query |
| `can_connect_to_business` | Boolean | `True`, if the bot can be connected to a user account to manage it |
| `has_main_web_app` | Boolean | `True`, if the bot has a main Web App |
| `has_topics_enabled` | Boolean | `True`, if the bot has forum topic mode enabled in private chats |
| `allows_users_to_create_topics` | Boolean | `True`, if the bot allows users to create and delete topics in private chats |
| `has_topic_sidebar` | Boolean | `True`, if topics in private chats with the bot are shown in a sidebar |
| `can_manage_bots` | Boolean | `True`, if other bots can be created to be controlled by the bot |
| `supports_join_request_queries` | Boolean | `True`, if the bot supports join request queries and can be assigned to process them |

Note: `inline_feedback_share_denominator`, `can_communicate_with_bots`, and
`callback_query_mode` are `setMySettings` parameters only — `getMe` never
returns them.

## 4. `User`

This object represents a Telegram user or bot.

| Field | Type | Description |
| :--- | :--- | :--- |
| `id` | Integer | Unique identifier for this user or bot. This number may have more than 32 significant bits and some programming languages may have difficulty/silent defects in interpreting it. But it has at most 52 significant bits, so a 64-bit integer or double-precision float type is safe for storing this identifier. |
| `is_bot` | Boolean | `True`, if this user is a bot |
| `first_name` | String | User's or bot's first name |
| `last_name` | String | *Optional*. User's or bot's last name |
| `username` | String | *Optional*. User's or bot's username |
| `language_code` | String | *Optional*. IETF language tag of the user's language |
| `is_premium` | True | *Optional*. `True`, if this user is a Telegram Premium user |
| `added_to_attachment_menu` | True | *Optional*. `True`, if this user added the bot to the attachment menu |

In Bot API 10.5 the fields that were returned only in `getMe`
(`can_join_groups`, `can_read_all_group_messages`, `supports_inline_queries`,
etc.) were split out into `BotFullInfo` and removed from `User`.

## 5. `CallbackQuery`

This object represents an incoming callback query from a callback button in an
inline keyboard or in a rich message. If the button that originated the query
belongs to a message sent by the bot, the field `message` will be present,
unless the field `inline_message_id` is used instead as specified by the
parameter `callback_query_mode` of the method `setMySettings`. If the button
belongs to a message sent via the bot (in inline mode), the field
`inline_message_id` will be present. Exactly one of the fields `data` or
`game_short_name` will be present.

| Field | Type | Description |
| :--- | :--- | :--- |
| `id` | String | Unique identifier for this query |
| `from` | User | Sender |
| `message` | MaybeInaccessibleMessage | *Optional*. Message sent by the bot with the callback button that originated the query |
| `inline_message_id` | String | *Optional*. Identifier of the message sent via the bot in inline mode, that originated the query. Can also be present for messages sent by the bot, depending on the parameter `callback_query_mode` of the method `setMySettings`. |
| `chat_instance` | String | Global identifier, uniquely corresponding to the chat to which the message with the callback button was sent. Useful for high scores in games. |
| `data` | String | *Optional*. Data associated with the callback button. Be aware that the message that originated the query can contain no callback buttons with this data. |
| `game_short_name` | String | *Optional*. Short name of a Game to be returned, serves as the unique identifier for the game |

> **NOTE:** After the user presses a callback button, Telegram clients will
> display a progress bar until you call `answerCallbackQuery`. It is,
> therefore, necessary to react by calling `answerCallbackQuery` even if no
> notification to the user is needed (e.g., without specifying any of the
> optional parameters).
