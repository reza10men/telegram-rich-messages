# sendRichMessageDraft API Method
> Source: https://core.telegram.org/bots/api/methods/sendrichmessagedraft.md  
> Canonical Location: `https://core.telegram.org/bots/api#sendrichmessagedraft`

Use this method to stream a partial rich message to a user while the message is being generated. Note that the streamed draft is ephemeral and acts as a temporary 30-second preview — once the output is finalized, you **must** call [sendRichMessage](/bots/api/methods/sendrichmessage.md) with the complete message to persist it in the user's chat. Returns *True* on success.

## Parameters

| Parameter | Type | Required | Description |
| :--- | :--- | :---: | :--- |
| `chat_id` | Integer | Yes | Unique identifier for the target private chat |
| `message_thread_id` | Integer | Optional | Unique identifier for the target message thread |
| `draft_id` | Integer | Yes | Unique identifier of the message draft; must be non-zero. Changes to drafts with the same identifier are animated. Otherwise, the draft is replaced without animation. |
| `rich_message` | [InputRichMessage](/bots/api/types/inputrichmessage.md) | Yes | The partial message to be streamed. Direct upload of new files and explicit upload of files by a URL isn't supported. |
| `can_stop` | Boolean | Optional | Pass *True* to show the user a button to stop further drafts. The bot will receive an Update `stopped_message_generation` if the user presses the button. |
| `keep_on_stop` | Boolean | Optional | Pass *True* to keep the draft in the chat when the button is pressed. The draft will still disappear after a short time or if the bot sends a message. To fully preserve the partial draft, the bot should send it as a new message. |

## Lifecycle & Client Behavior

1. **Animated Updates:** Keeping the same non-zero `draft_id` across consecutive updates allows Telegram clients to smoothly animate the appending text chunks and stream changes.
2. **Thinking Placeholder:** Sending an empty draft or using `<tg-thinking>Thinking...</tg-thinking>` (or `InputRichBlockThinking`) renders an animated placeholder on client screens.
3. **Draft Expiration:** Ephemeral drafts expire in ~30 seconds. They are cleared when the permanent message is sent with `sendRichMessage`.
4. **User Interruption Handling:** When `can_stop: true` is set, a native Stop button is displayed. If clicked, Telegram delivers `MessageGenerationStopped` via webhook with `{ chat, draft_id, message_thread_id }`.
