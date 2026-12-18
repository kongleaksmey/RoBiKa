import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, ConversationHandler

# Conversation states for /new wizard
DATE, SALES, CUSTOMERS, EXPENSES, PROBLEMS = range(5)

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Welcome to **RoBiKa**!\n\n"
        "Use `/new` to submit your daily operational report.\n"
        "Use `/today` to check your submission status.\n"
        "Use `/update` to modify today's report before midnight."
    )

async def new_report_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [[InlineKeyboardButton("📅 Today", callback_data="TODAY")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        "📝 **RoBiKa Daily Report Wizard (Step 1/5)**\n\n"
        "Please enter today's date (YYYY-MM-DD) or click below:",
        reply_markup=reply_markup
    )
    return DATE

async def today_status_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    # Query database for today's report status
    await update.message.reply_text(f"🔍 Checking submission status for User ID `{user_id}` today...")

def create_bot_application():
    token = os.getenv("TELEGRAM_BOT_TOKEN", "DUMMY_TOKEN")
    application = Application.builder().token(token).build()

    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("today", today_status_command))

    return application
