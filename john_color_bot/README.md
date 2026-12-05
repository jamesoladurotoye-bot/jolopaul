# John Color Reset Portal – Telegram Bot

A simple Telegram bot that greets the user by name and offers 5 menu
options. Every option — Reset, Travel, Migration, Other Issues, and Other
Process — leads into the **same** flow: pick a color, watch a short loading
animation, then tap **Shop Now** to open the website as a Telegram Mini
App. No database, no customer-data storage, no code entry.

This matches the business goal directly: no matter which button someone
taps, they end up looking at designer clothes on the website.

**Test phase note:** every path currently opens `SHOP_URL` exactly as set —
no `?color=` or any other parameter is appended, regardless of which color
was picked. This is intentional for this test phase. See the comment above
`url = s.shop_url` in `on_color_selected()` in `bot.py` for how to turn
per-color linking back on later.

## Flow

```
/start
 └─ Hello {name}, Welcome to John Color Reset Portal
    ├─ Reset         ─┐
    ├─ Travel         │
    ├─ Migration       ├─→ Select your color (8 popular, 2/row,
    ├─ Other Issues    │     "Show all colors") [Cancel]
    └─ Other Process  ─┘       └─ tap a color →
                                   ▰▱▱▱▱▱▱▱▱▱ 0% → … → ▰▰▰▰▰▰▰▰▰▰ 100%  (~6s) [Cancel]
                                       └─ 🎉 Congratulations! → Shop Now
                                          (SHOP_URL?color=<slug>)
                                          [Back to Main Menu]
```

Cancel is available at every step (including mid-animation) and returns to
the main menu.

**Note on the loading bar:** it's a visual pause for pacing, not a claim
that anything is being verified or analyzed — it always completes and
always leads to the same "Congratulations" screen and shop link.

## Project structure

```
john_color_bot/
├── bot.py            # handlers, loading-bar animation + entry point
├── config.py         # loads/validates .env
├── keyboards.py      # inline keyboards + URL builder
├── colors.py         # the color catalog (edit here to add/remove colors)
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Setup

1. **Create the bot** in Telegram via **@BotFather** → `/newbot` → copy the token.
2. **Install**
   ```bash
   cd john_color_bot
   python -m venv .venv
   # Windows:  .venv\Scripts\activate
   # macOS/Linux: source .venv/bin/activate
   pip install -r requirements.txt
   ```
3. **Configure**
   ```bash
   cp .env.example .env
   ```
   Set `BOT_TOKEN` and `SHOP_URL` (the premiumwearsco.com shop/catalog page).
   That's the only website URL the bot needs now — every menu option ends
   up there.
4. **Run** — `python bot.py`, then open the bot in Telegram and press Start.

## Mini App configuration

The **Shop Now** button uses `InlineKeyboardButton(web_app=WebAppInfo(url=...))`,
which opens your page inside Telegram.

- `SHOP_URL` must be **HTTPS** and must actually resolve to a real page; the
  bot won't start otherwise, but it can't check that the page itself loads
  correctly inside Telegram.
- Inline Web App buttons only work in **private chats** with the bot.
- Make sure your page doesn't block iframe embedding with
  `X-Frame-Options: DENY` or a `Content-Security-Policy: frame-ancestors`
  that excludes `https://web.telegram.org`. This is the most common reason
  a page opens fine in a normal browser tab but shows blank inside Telegram.
- Optional, for a persistent menu button: in BotFather, **Bot Settings →
  Menu Button → Configure menu button**, and give it your shop URL.

## About the color parameter (currently off)

In the shipped code, `SHOP_URL` is opened as-is with **no parameters
added** — every color and every menu option lead to the exact same page.
A ready-to-use `add_url_param()` helper is still in `keyboards.py` for
later: once there are real per-color pages, change the one line noted
above in `bot.py` to:

```python
url = add_url_param(s.shop_url, color=slug)
```

which appends `?color=<slug>`, e.g. `https://www.mcttechnigeria.com.ng?color=red`,
and your page can read it with:

```js
const params = new URLSearchParams(location.search);
const color = params.get("color");
```

## Customising

- **Menu option labels**: edit `MAIN_OPTIONS` in `keyboards.py`. All five
  currently lead into the identical color→shop flow by design.
- **Colors**: edit the `COLORS` dict in `colors.py`. Set the second value to
  `True` for colors that should appear in the initial "Popular colors" screen.
- **Loading bar timing**: `LOADING_STEPS` and `LOADING_STEP_DELAY` in
  `bot.py` control the animation (default: 7 frames, 1 second apart, ~6
  seconds total).

## Running in production

Long polling is used, so no webhook or open port is required. Keep it alive
with a process manager, e.g. systemd:

```ini
[Service]
WorkingDirectory=/opt/john_color_bot
ExecStart=/opt/john_color_bot/.venv/bin/python bot.py
Restart=always
```

## Troubleshooting

| Problem | Fix |
|---|---|
| `Missing required environment variable: SHOP_URL` | Create `.env` from `.env.example` and set `SHOP_URL`. |
| `must be a valid HTTPS URL` | `SHOP_URL` must start with `https://`. |
| Shop Now button does nothing / blank page | Check the shop page's HTTPS cert and frame-embedding headers (see above). |
| Cancel doesn't stop the loading bar | Make sure `concurrent_updates(True)` wasn't removed from `build_application()` in `bot.py` — it's what lets a Cancel tap interrupt an in-progress animation. |
