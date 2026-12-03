# InputRichMessage Object
> Source: https://core.telegram.org/bots/api/types/inputrichmessage.md  
> Canonical Location: `https://core.telegram.org/bots/api#inputrichmessage`

Describes a rich message to be sent. Exactly **one** of the fields *html*, *markdown*, or *blocks* must be used. Combining more than one triggers an HTTP 400 Bad Request.

## Fields

| Field | Type | Description |
| :--- | :--- | :--- |
| `blocks` | Array of [InputRichBlock](/bots/api/types/inputrichblock.md) | *Optional*. Content of the rich message to send described as a list of blocks |
| `html` | String | *Optional*. Content of the rich message to send described using HTML formatting. See rich message formatting options for more details. Use `media` field to specify the media used in the message. |
| `markdown` | String | *Optional*. Content of the rich message to send described using Markdown formatting. See rich message formatting options for more details. Use `media` field to specify the media used in the message. |
| `media` | Array of [InputRichMessageMedia](/bots/api/types/inputrichmessagemedia.md) | *Optional*. List of media that are specified in the *markdown* or *html* fields using `tg://photo?id=`, `tg://video?id=`, `tg://document?id=`, and `tg://audio?id=` links |
| `is_rtl` | Boolean | *Optional*. Pass *True* if the rich message must be shown right-to-left |
| `skip_entity_detection` | Boolean | *Optional*. Pass *True* to skip automatic detection of entities (e.g., URLs, email addresses, username mentions, hashtags, cashtags, bot commands, phone numbers, or bank card numbers) in the text |

---

# InputRichMessageMedia Object
> Source: https://core.telegram.org/bots/api/types/inputrichmessagemedia.md

Describes a media element embedded in an outgoing rich message.

| Field | Type | Description |
| :--- | :--- | :--- |
| `id` | String | Unique identifier of the media used in a `tg://photo?id=`, `tg://video?id=`, `tg://document?id=`, or `tg://audio?id=` link. 1-64 characters, only `A-Z`, `a-z`, `0-9`, `_` and `-` are allowed. |
| `media` | InputMediaAnimation or InputMediaAudio or InputMediaDocument or InputMediaPhoto or InputMediaVideo or InputMediaVoiceNote | The media to be sent. Everything except the media itself and its properties is ignored. |
