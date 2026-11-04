# Telegram Bot API 10.1, 10.2 & 10.3 Changelog
> Source: https://core.telegram.org/bots/api-changelog

Official changelog entries regarding Rich Messages, drafts, and canvas updates.

---

## August 24, 2026 — Bot API 10.3

### Rich Messages
- Added the class `RichMessageButton` representing a button in a `RichMessage`.
- Added the class `RichTextButton`.
- Added the classes `RichBlockButtons` and `InputRichBlockButtons`.
- Added the field `is_compact` to the classes `RichBlockTable` and `InputRichBlockTable`.
- Added the classes `RichBlockExpandableBlockQuotation` and `InputRichBlockExpandableBlockQuotation` representing a block quotation, which can be expanded or collapsed back.
- Added the classes `RichBlockDocument` and `InputRichBlockDocument`, containing a file.
- Added support for links of the form `tg://document?id=` for general file uploads in rich messages.

### Ephemeral Messages
- Added the parameter `ephemeral_message_parameters` to the method `sendRichMessage`.
- Added the field `replace_callback_query_message` to the class `EphemeralMessageParameters`, which allows bots to show an ephemeral message in place of the original message.
- Supported upload of new files in `editEphemeralMessageMedia`.
- Added the parameter `show_caption_above_media` to the method `editEphemeralMessageCaption`.
- Added the parameter `rich_message` to the method `editEphemeralMessageText`.

### General
- Added the parameters `can_stop` and `keep_on_stop` to the methods `sendMessageDraft` and `sendRichMessageDraft`.
- Added updates about user stopping message generation, represented by the class `MessageGenerationStopped` and the field `stopped_message_generation` in the class `Update`.

---

## July 14, 2026 — Bot API 10.2

### Rich Messages
- Added the class `InputRichMessageMedia` and the field `media` to the class `InputRichMessage`, allowing bots to explicitly specify media used in `markdown` or `html` formatting when sending a rich message.
- Added the class `InputMediaVoiceNote`, representing a voice message to be sent.
- Added the class `InputRichBlockListItem`, which represents an item in a list to be sent.
- Added the classes `InputRichBlockParagraph`, `InputRichBlockSectionHeading`, `InputRichBlockPreformatted`, `InputRichBlockFooter`, `InputRichBlockDivider`, `InputRichBlockMathematicalExpression`, `InputRichBlockAnchor`, `InputRichBlockList`, `InputRichBlockBlockQuotation`, `InputRichBlockPullQuotation`, `InputRichBlockCollage`, `InputRichBlockSlideshow`, `InputRichBlockTable`, `InputRichBlockDetails`, `InputRichBlockMap`, `InputRichBlockAnimation`, `InputRichBlockAudio`, `InputRichBlockPhoto`, `InputRichBlockVideo`, `InputRichBlockVoiceNote` and `InputRichBlockThinking`.
- Added the field `blocks` to the class `InputRichMessage`, allowing bots to specify rich message formatting via block entities.

---

## June 11, 2026 — Bot API 10.1

### Rich Messages
- Added support for Rich Messages, allowing bots to send highly structured text and stream AI-generated replies with seamless rich formatting.
- Added all `RichText*` entity classes (Bold, Italic, Underline, Strikethrough, Spoiler, DateTime, TextMention, Subscript, Superscript, Marked, Code, CustomEmoji, MathematicalExpression, Url, EmailAddress, PhoneNumber, BankCardNumber, Mention, Hashtag, Cashtag, BotCommand, Anchor, Reference).
- Added `RichBlock*` classes (Paragraph, SectionHeading, Preformatted, Footer, Divider, MathematicalExpression, Anchor, List, BlockQuotation, PullQuotation, Collage, Slideshow, Table, Details, Map, Animation, Audio, Photo, Video, VoiceNote, Thinking).
- Added the method `sendRichMessage`, allowing bots to send rich messages.
- Added the method `sendRichMessageDraft`, allowing bots to stream partial rich messages.
- Added the parameter `rich_message` to the method `editMessageText`, allowing bots to edit rich messages.
- Added `InputRichMessageContent` for inline queries and Web Apps.
