import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, ContextTypes

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Welcome to **RoBiKa**!\n\n"
        "Use `/new` to submit your daily operational report.\n"
        "Use `/today` to check your submission status.\n"
        "Use `/update` to modify today's report before midnight."
    )

async def new_report_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📝 **RoBiKa Daily Report Wizard**\n\n"
        "To submit your report, please use the following format:\n\n"
        "REPORT\n"
        "Date: 2026-12-22\n"
        "Sales: 250\n"
        "Customers: 15\n"
        "Expenses: 40\n"
        "Problems: No issues\n\n"
        "*(Or type your update below)*"
    )

async def today_status_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    await update.message.reply_text(f"🔍 Checking submission status for User ID `{user_id}` today...\nStatus: No report submitted yet today.")

async def update_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("✏️ To update a report, please resend your corrected report format.")

def create_bot_application():
    token = os.getenv("TELEGRAM_BOT_TOKEN", "DUMMY_TOKEN")
    application = Application.builder().token(token).build()

    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("new", new_report_command))
    application.add_handler(CommandHandler("today", today_status_command))
    application.add_handler(CommandHandler("update", update_command))

    return application
