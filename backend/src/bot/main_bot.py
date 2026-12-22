import os
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from src.services.parser import parse_report_text
from src.database import AsyncSessionLocal
from src.models.group import TelegramGroup
from src.models.employee import Employee
from src.models.template import ReportTemplate
from src.models.report import Report, ValidationError
from src.services.validator import ValidationEngine
from src.services.exporter import GoogleSheetsExporter
from src.schemas.report import ReportSubmissionSchema
from sqlalchemy import select

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Welcome to **RoBiKa**!\n\n"
        "Use `/new` to see the report format.\n"
        "Send your daily report starting with `REPORT`.\n"
        "Use `/today` to check submission status."
    )

async def new_report_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📝 **RoBiKa Daily Report Template**\n\n"
        "Please send your report in this exact format:\n\n"
        "REPORT\n"
        "Date: 2026-12-22\n"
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
        return # Ignore non-report conversational messages

    chat_id = update.effective_chat.id
    user_id = update.effective_user.id

    async with AsyncSessionLocal() as db:
        try:
            # 1. Parse text report
            parsed_data = parse_report_text(message_text)

            # 2. Construct submission schema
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

            # 3. Run validation engine
            validator = ValidationEngine(db)
            val_result = await validator.validate_submission(submission)

            if not val_result.is_valid:
                # Log error and reply with accurate error code & message
                await update.message.reply_text(
                    f"❌ **RoBiKa Report Validation Failed**\n\n"
                    f"Issue detected (`{val_result.error_code}`):\n"
                    f"• {val_result.error_message}\n\n"
                    f"Please correct and resend your report."
                )
                return

            # 4. Fetch group, employee, and template IDs for commit
            group_res = await db.execute(select(TelegramGroup).where(TelegramGroup.chat_id == chat_id))
            group = group_res.scalar_one()

            emp_res = await db.execute(select(Employee).where(Employee.telegram_user_id == user_id))
            employee = emp_res.scalar_one()

            tpl_res = await db.execute(select(ReportTemplate).where(ReportTemplate.company_id == group.company_id, ReportTemplate.is_active == True))
            template = tpl_res.scalar_one()

            # 5. Save report to PostgreSQL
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

            # 6. Asynchronously sync to Google Sheets
            exporter = GoogleSheetsExporter(db)
            sync_success = await exporter.sync_report_to_sheet(str(new_report.id))

            sync_msg = "✅ Synced to Google Sheets live!" if sync_success else "⚠️ Stored in DB, but Google Sheets sync pending retry."

            await update.message.reply_text(
                f"✅ **Report Successfully Recorded!**\n"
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

    # Handle incoming report messages starting with REPORT
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_report_message))

    return application
