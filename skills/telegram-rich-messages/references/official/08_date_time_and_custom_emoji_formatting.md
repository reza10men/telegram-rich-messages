# Date-Time & Custom Emoji Formatting Specification
> Source: https://core.telegram.org/bots/api/formatting.md#date-time-entity-formatting

Telegram Bot API supports dynamic, localized date-time rendering and custom animated emojis inside text and rich buttons.

---

## 1. Date-Time Entity Formatting (`<tg-time>`)

Date-time entity formatting is specified by a format string adhering strictly to the following regular expression:
```
^r$|^w?[dD]?[tT]?$
```

### Control Characters

* **`r`**: Displays relative time (e.g., "in 5 minutes", "2 hours ago"). **Cannot be combined with any other character.**
* **`w`**: Displays the day of the week in the user's localized language (e.g., "Monday", "دوشنبه").
* **`d`**: Displays the date in short form (e.g., "17.03.26").
* **`D`**: Displays the date in long form (e.g., "March 17, 2026").
* **`t`**: Displays the time in short form (e.g., "22:45").
* **`T`**: Displays the time in long form with seconds (e.g., "22:45:00").

### Syntax
- **HTML Mode:**
  ```html
  <tg-time unix="1727827200" format="wDT">October 1, 2026</tg-time>
  <tg-time unix="1727827200" format="r">in 2 hours</tg-time>
  ```
- **Markdown Mode:**
  ```markdown
  ![October 1, 2026](tg://time?unix=1727827200&format=wDT)
  ![in 2 hours](tg://time?unix=1727827200&format=r)
  ```

---

## 2. Custom Telegram Emojis (`<tg-emoji>`)

Custom Premium Emojis can be used by bots whose owner has Telegram Premium or that purchased usernames on Fragment.

### Syntax
- **HTML Mode:**
  ```html
  <tg-emoji emoji-id="5368324170671202286">👍</tg-emoji>
  <!-- or image tag alternative -->
  <img src="tg://emoji?id=5368324170671202286" alt="👍"/>
  ```
- **Markdown Mode:**
  ```markdown
  ![👍](tg://emoji?id=5368324170671202286)
  ```

Always provide a standard Unicode fallback emoji inside the tag/brackets for clients or notifications that do not render custom animations.
