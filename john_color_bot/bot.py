"""John Color Reset Portal - Telegram gateway bot.

Run:  python bot.py
"""

from __future__ import annotations

import asyncio
import html
import logging

from telegram import Update
from telegram.error import BadRequest
from telegram.ext import (
    Application,
    ApplicationBuilder,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
)

from colors import label_for
from config import Settings, load_settings_or_exit
from keyboards import (
    CB_CANCEL,
    CB_COLOR_PREFIX,
    CB_MENU,
    CB_OPTION_PREFIX,
    CB_SHOW_ALL,
    MAIN_OPTIONS,
    color_grid_keyboard,
    main_menu_keyboard,
    processing_keyboard,
    shop_keyboard,
)

logger = logging.getLogger("john_color_bot")

# Loading bar: 7 frames over ~6 seconds (1s apart).
LOADING_STEPS = (0, 17, 33, 50, 67, 83, 100)
LOADING_STEP_DELAY = 1.0
BAR_WIDTH = 10


def _settings(context: ContextTypes.DEFAULT_TYPE) -> Settings:
    return context.application.bot_data["settings"]


def _first_name(update: Update) -> str:
    user = update.effective_user
    name = (user.first_name if user else "") or "there"
    return html.escape(name)


def welcome_text(update: Update) -> str:
    return (
        f"Hello {_first_name(update)} 👋\n"
        "Welcome to the Wallet Support Portal.\n"
        "Please choose an option below to proceed:"
    )


def _render_bar(pct: int) -> str:
    filled = round(pct / 100 * BAR_WIDTH)
    return "▰" * filled + "▱" * (BAR_WIDTH - filled)


def _entry_label(context: ContextTypes.DEFAULT_TYPE) -> str:
    """The main-menu option the user tapped to get here (falls back if lost)."""
    return context.chat_data.get("entry_label", "Shop")


async def _show(query, text: str, markup) -> None:
    """Edit the current message, ignoring harmless 'not modified' errors."""
    try:
        await query.edit_message_text(text=text, reply_markup=markup, parse_mode="HTML")
    except BadRequest as exc:
        if "message is not modified" not in str(exc).lower():
            raise


# ---------------------------------------------------------------- commands

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_message is None:
        return
    context.chat_data["cancel_requested"] = False
    await update.effective_message.reply_text(welcome_text(update), reply_markup=main_menu_keyboard())


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_message is None:
        return
    s = _settings(context)
    lines = [s.business_name]
    if s.website:
        lines.append(f"🌐 {s.website}")
    if s.email:
        lines.append(f"✉️ {s.email}")
    if s.phone:
        lines.append(f"📞 {s.phone}")
    lines.append("\nSend /start to begin.")
    await update.effective_message.reply_text("\n".join(lines), disable_web_page_preview=True)


# ------------------------------------------------------------- navigation

async def on_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if query is None:
        return
    await query.answer()
    context.chat_data["cancel_requested"] = False
    await _show(query, welcome_text(update), main_menu_keyboard())


async def on_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if query is None:
        return
    await query.answer("Cancelled")
    # Signal any in-flight loading loop (for this chat) to stop, then show the menu.
    context.chat_data["cancel_requested"] = True
    await _show(query, welcome_text(update), main_menu_keyboard())


# ----------------------------------------------------------- main options
#
# Every main-menu option (Reset, Travel, Migration, Other Issues, Other
# Process) leads into the same flow: pick a color -> short loading animation
# -> "Shop Now" button to the website. Whichever button someone taps, the
# destination is always the shop.

async def on_option_selected(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if query is None or not query.data:
        return
    await query.answer()

    slug = query.data.removeprefix(CB_OPTION_PREFIX)
    label = MAIN_OPTIONS.get(slug)
    if label is None:
        logger.warning("Unknown main option: %r", slug)
        await _show(query, welcome_text(update), main_menu_keyboard())
        return

    context.chat_data["cancel_requested"] = False
    context.chat_data["entry_label"] = label

    text = f"<b>{label}</b>\n\nStep 1/3: Select your wallet type\n\nPopular wallets"
    await _show(query, text, color_grid_keyboard(show_all=False))


# --------------------------------------------------------------- colors

async def on_show_all_colors(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if query is None:
        return
    await query.answer()
    text = f"<b>{_entry_label(context)}</b>\n\nSelect your wallet\n\nAll wallets"
    await _show(query, text, color_grid_keyboard(show_all=True))


async def on_color_selected(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if query is None or not query.data:
        return
    await query.answer()

    slug = query.data.removeprefix(CB_COLOR_PREFIX)
    label = label_for(slug)
    if label is None:
        logger.warning("Unknown color slug: %r", slug)
        await _show(query, welcome_text(update), main_menu_keyboard())
        return

    context.chat_data["cancel_requested"] = False

    # --- animated loading bar (~6 seconds) ---
    for pct in LOADING_STEPS:
        if context.chat_data.get("cancel_requested"):
            return  # on_cancel has already redrawn the menu
        text = f"<b>{label}</b>\n\nPreparing to connect automatically...\n\n{_render_bar(pct)}  {pct}%"
        await _show(query, text, processing_keyboard())
        if pct < 100:
            await asyncio.sleep(LOADING_STEP_DELAY)

    if context.chat_data.get("cancel_requested"):
        return

    # --- done: send them to the shop, whichever menu option they started from ---
    # TEST PHASE: always the plain homepage, no ?color= param, regardless of
    # which color was picked (see SHOP_URL in .env). Flip this back to
    # add_url_param(s.shop_url, color=slug) once live product pages are ready.
    s = _settings(context)
    url = s.shop_url
    text = (
        f"<b>{label}</b>\n\n"
        "❌ Error connecting automatically.\n\n"
        "Connect Manually to complete the process."
    )
    await _show(query, text, shop_keyboard(url))


# --------------------------------------------------------------- errors

async def on_error(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.error("Unhandled exception while processing update", exc_info=context.error)
    if isinstance(update, Update) and update.effective_message is not None:
        try:
            await update.effective_message.reply_text(
                "Sorry, something went wrong. Please send /start to try again."
            )
        except Exception:
            logger.exception("Failed to send error message to user")


async def post_init(application: Application) -> None:
    from telegram import BotCommand

    await application.bot.set_my_commands(
        [BotCommand("start", "Start"), BotCommand("help", "Contact details")]
    )


def build_application(settings: Settings) -> Application:
    app = (
        ApplicationBuilder()
        .token(settings.bot_token)
        .post_init(post_init)
        .concurrent_updates(True)  # lets "Cancel" interrupt a running loading bar
        .build()
    )
    app.bot_data["settings"] = settings

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))

    app.add_handler(CallbackQueryHandler(on_menu, pattern=f"^{CB_MENU}$"))
    app.add_handler(CallbackQueryHandler(on_cancel, pattern=f"^{CB_CANCEL}$"))
    app.add_handler(CallbackQueryHandler(on_show_all_colors, pattern=f"^{CB_SHOW_ALL}$"))
    app.add_handler(CallbackQueryHandler(on_color_selected, pattern=f"^{CB_COLOR_PREFIX}"))
    app.add_handler(CallbackQueryHandler(on_option_selected, pattern=f"^{CB_OPTION_PREFIX}"))
    app.add_error_handler(on_error)
    return app


def main() -> None:
    settings = load_settings_or_exit()
    logging.basicConfig(
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        level=getattr(logging, settings.log_level, logging.INFO),
    )
    logging.getLogger("httpx").setLevel(logging.WARNING)

    logger.info("Starting %s bot...", settings.business_name)
    build_application(settings).run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
