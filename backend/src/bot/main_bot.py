import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from src.services.parser import parse_report_text
from src.database import AsyncSessionLocal
from src.models.group import TelegramGroup
from src.models.employee import Employee
from src.models.template import ReportTemplate
from src.models.report import Report, ValidationError
from src.models.workbook import Workbook
from src.services.validator import ValidationEngine
from src.services.exporter import GoogleSheetsExporter
from src.schemas.report import ReportSubmissionSchema
from sqlalchemy import select

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_type = update.effective_chat.type
    if chat_type in ["group", "supergroup"]:
        chat_id = update.effective_chat.id
        group_name = update.effective_chat.title

        async with AsyncSessionLocal() as db:
            # Check or register group
            group_stmt = select(TelegramGroup).where(TelegramGroup.chat_id == chat_id)
            group_res = await db.execute(group_stmt)
            group = group_res.scalar_one_or_none()

            if not group:
                # Default auto-registration for MVP
                # In production, link to a company
                from src.models.company import Company
                comp_stmt = select(Company).limit(1)
                comp_res = await db.execute(comp_stmt)
                company = comp_res.scalar_one_or_none()
                if not company:
                    company = Company(name="Default SME Company")
                    db.add(company)
                    await db.commit()
                    await db.refresh(company)

                group = TelegramGroup(company_id=company.id, chat_id=chat_id, group_name=group_name)
                db.add(group)

                # Create default workbook mapping
                workbook = Workbook(group_id=group.id, spreadsheet_id="1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgvE2upms", sheet_name="Sheet1")
                db.add(workbook)
                await db.commit()
                await db.refresh(group)
                await db.refresh(workbook)

            wb_stmt = select(Workbook).where(Workbook.group_id == group.id)
            wb_res = await db.execute(wb_stmt)
            wb = wb_res.scalar_one_or_none()
            sheet_url = f"https://docs.google.com/spreadsheets/d/{wb.spreadsheet_id}/edit" if wb else "https://docs.google.com/spreadsheets"

        webapp_url = os.getenv("MINI_APP_URL", "https://robika.vercel.app")
        keyboard = [
            [InlineKeyboardButton("📊 Open Group Google Sheet", url=sheet_url)],
            [InlineKeyboardButton("🚀 Open Super Admin Mini App", web_app=WebAppInfo(url=webapp_url))]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await update.message.reply_text(
            f"🎉 **RoBiKa Connected Successfully!**\n\n"
            f"Group: *{group_name}*\n"
            f"This Telegram group is now linked to RoBiKa's automated data pipeline.\n\n"
            f"📎 **Access Points:**",
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )
    else:
        await update.message.reply_text(
            "👋 Welcome to **RoBiKa**!\n\n"
            "Add me to your Telegram work group to start automated reporting."
        )

async def new_report_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📝 **RoBiKa Daily Report Template**\n\n"
        "Please send your report in this exact format:\n\n"
        "REPORT\n"
        "Date: 2026-12-23\n"
        "Sales: 250\n"
        "Customers: 15\n"
        "Expenses: 40\n"
        "Problems: No issues"
    )

async def today_status_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    async with AsyncSessionLocal() as db:
        emp_stmt = select(Employee).where(Employee.telegram_user_id == user_id)
        emp_res = await db.execute(emp_stmt)
        emp = emp_res.scalar_one_or_none()

        if not emp:
            await update.message.reply_text("⚠️ You are not registered as an employee in RoBiKa yet. Please contact your Super Admin.")
            return

        await update.message.reply_text(f"🔍 Employee `{emp.full_name}` is registered and active in RoBiKa.")

async def handle_report_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message_text = update.message.text
    if not message_text or not message_text.strip().startswith("REPORT"):
        return

    chat_id = update.effective_chat.id
    user_id = update.effective_user.id

    async with AsyncSessionLocal() as db:
        try:
            parsed_data = parse_report_text(message_text)

            submission = ReportSubmissionSchema(
                chat_id=chat_id,
                telegram_user_id=user_id,
                report_date=parsed_data["report_date"],
                data={
                    "sales": parsed_data["sales"],
                    "customers": parsed_data["customers"],
                    "expenses": parsed_data["expenses"],
                    "problems": parsed_data["problems"]
                }
            )

            validator = ValidationEngine(db)
            val_result = await validator.validate_submission(submission)

            if not val_result.is_valid:
                await update.message.reply_text(
                    f"❌ **RoBiKa Report Validation Failed**\n\n"
                    f"Issue detected (`{val_result.error_code}`):\n"
                    f"• {val_result.error_message}\n\n"
                    f"Please correct and resend your report."
                )
                return

            group_res = await db.execute(select(TelegramGroup).where(TelegramGroup.chat_id == chat_id))
            group = group_res.scalar_one()

            emp_res = await db.execute(select(Employee).where(Employee.telegram_user_id == user_id))
            employee = emp_res.scalar_one()

            tpl_res = await db.execute(select(ReportTemplate).where(ReportTemplate.company_id == group.company_id, ReportTemplate.is_active == True))
            template = tpl_res.scalar_one()

            new_report = Report(
                group_id=group.id,
                employee_id=employee.id,
                template_id=template.id,
                report_date=parsed_data["report_date"],
                data=submission.data,
                status="STORED"
            )
            db.add(new_report)
            await db.commit()
            await db.refresh(new_report)

            exporter = GoogleSheetsExporter(db)
            sync_success = await exporter.sync_report_to_sheet(str(new_report.id))
            sync_msg = "✅ Synced to Google Sheets live!" if sync_success else "⚠️ Stored in DB, Google Sheets sync pending retry."

            await update.message.reply_text(
                f"✅ **NEW REPORT RECORDED & SYNCED**\n"
                f"──────────────────\n"
                f"📅 Date: {parsed_data['report_date']}\n"
                f"👤 Employee: {employee.full_name}\n"
                f"💰 Sales: ${parsed_data['sales']}\n"
                f"👥 Customers: {parsed_data['customers']}\n"
                f"💸 Expenses: ${parsed_data['expenses']}\n"
                f"⚠️ Problems: {parsed_data['problems']}\n"
                f"──────────────────\n"
                f"{sync_msg}"
            )

        except ValueError as ve:
            await update.message.reply_text(f"❌ **Parsing Error:**\n{str(ve)}")
        except Exception as e:
            await update.message.reply_text(f"❌ **System Error:** Could not process report. ({str(e)})")

def create_bot_application():
    token = os.getenv("TELEGRAM_BOT_TOKEN", "DUMMY_TOKEN")
    application = Application.builder().token(token).build()

    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("new", new_report_command))
    application.add_handler(CommandHandler("today", today_status_command))
    application.add_handler(MessageHandler(filters.StatusUpdate.NEW_CHAT_MEMBERS, start_command))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_report_message))

    return application
