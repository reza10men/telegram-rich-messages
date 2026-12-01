<!--
  QUOTING A RICH MESSAGE — Bot API 10.4+
  Quoting is NOT done in the message text itself. It is done in the API call,
  via ReplyParameters.quote_rich_texts: a list of RichText, one element for
  each quoted text of the original rich message, in order of appearance.
  Limits: at most 32 quoted texts, total length at most 1,024 characters.
  The plain `quote` string must be an exact substring of the original
  (including its formatting entities), or the send fails.
  Example API payload (sendRichMessage):
  {
    "chat_id": 123456789,
    "rich_message": {"markdown": "# Reply\n\nSee the quoted part below."},
    "reply_parameters": {
      "message_id": 98765,
      "quote_rich_texts": ["Order Summary & Breakdown", "Total Charged: $28.49"]
    }
  }
  The Markdown below is the NEW message that carries the quote.
-->

# Reply to the invoice

As quoted above, the total charged was confirmed and the order is being prepared.

- [x] Payment confirmed
- [ ] Shipment dispatched
