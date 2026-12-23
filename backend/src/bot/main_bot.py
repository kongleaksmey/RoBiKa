import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from src.services.parser import parse_report_text
from src.database import AsyncSessionLocal
from src.models.group import TelegramGroup
from src.models.employee import Employee
from src.models.company import Company
from src.models.template import ReportTemplate
from src.models.report import Report, ValidationError
from src.models.workbook import Workbook
from src.services.validator import ValidationEngine
from src.services.exporter import GoogleSheetsExporter
from src.schemas.report import ReportSubmissionSchema
from sqlalchemy import select

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_type = update.effective_chat.type
    chat_id = update.effective_chat.id
    group_name = update.effective_chat.title or update.effective_user.full_name

    async with AsyncSessionLocal() as db:
        # Auto-register group or chat if not exists
        group_stmt = select(TelegramGroup).where(TelegramGroup.chat_id == chat_id)
        group_res = await db.execute(group_stmt)
        group = group_res.scalar_one_or_none()

        if not group:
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

            workbook = Workbook(group_id=group.id, spreadsheet_id="1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgvE2upms", sheet_name="Sheet1")
            db.add(workbook)
            await db.commit()
            await db.refresh(group)

        wb_stmt = select(Workbook).where(Workbook.group_id == group.id)
        wb_res = await db.execute(wb_stmt)
        wb = wb_res.scalar_one_or_none()
        sheet_url = f"https://docs.google.com/spreadsheets/d/{wb.spreadsheet_id}/edit" if wb else "https://docs.google.com/spreadsheets"

    webapp_url = os.getenv("MINI_APP_URL", "https://robika.up.railway.app")
    keyboard = [
        [InlineKeyboardButton("📊 Open Group Google Sheet", url=sheet_url)],
        [InlineKeyboardButton("🚀 Open Super Admin Mini App", web_app=WebAppInfo(url=webapp_url))]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        f"🤖 **RoBiKa Bot Connected!**\n\n"
        f"Welcome to automated SME reporting for *{group_name}*.\n"
        f"Send your daily reports or use `/new` for templates.\n\n"
        f"📎 **Quick Access:**",
        reply_markup=reply_markup,
        parse_mode="Markdown"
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
    user_name = update.effective_user.full_name
    chat_id = update.effective_chat.id

    async with AsyncSessionLocal() as db:
        group_stmt = select(TelegramGroup).where(TelegramGroup.chat_id == chat_id)
        group_res = await db.execute(group_stmt)
        group = group_res.scalar_one_or_none()
        company_id = group.company_id if group else None

        if not company_id:
            comp_stmt = select(Company).limit(1)
            comp_res = await db.execute(comp_stmt)
            company = comp_res.scalar_one()
            company_id = company.id

        emp_stmt = select(Employee).where(Employee.telegram_user_id == user_id)
        emp_res = await db.execute(emp_stmt.limit(1))
        emp = emp_res.scalar_one_or_none()

        if not emp:
            # Auto-register employee for smooth onboarding
            emp = Employee(
                company_id=company_id,
                group_id=group.id if group else None,
                telegram_user_id=user_id,
                full_name=user_name,
                username=update.effective_user.username
            )
            db.add(emp)
            await db.commit()
            await db.refresh(emp)

        await update.message.reply_text(f"🔍 Employee `{emp.full_name}` is registered and active in RoBiKa.")

async def handle_report_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message_text = update.message.text
    if not message_text or not message_text.strip().startswith("REPORT"):
        return

    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    user_name = update.effective_user.full_name

    async with AsyncSessionLocal() as db:
        try:
            parsed_data = parse_report_text(message_text)

            # Ensure group exists
            group_stmt = select(TelegramGroup).where(TelegramGroup.chat_id == chat_id)
            group_res = await db.execute(group_stmt)
            group = group_res.scalar_one_or_none()

            if not group:
                comp_stmt = select(Company).limit(1)
                comp_res = await db.execute(comp_stmt)
                company = comp_res.scalar_one_or_none()
                if not company:
                    company = Company(name="Default SME Company")
                    db.add(company)
                    await db.commit()
                    await db.refresh(company)

                group = TelegramGroup(company_id=company.id, chat_id=chat_id, group_name=update.effective_chat.title or "Group")
                db.add(group)
                await db.commit()
                await db.refresh(group)

            # Ensure employee exists (Auto-register on report submission)
            emp_stmt = select(Employee).where(Employee.telegram_user_id == user_id)
            emp_res = await db.execute(emp_stmt.limit(1))
            employee = emp_res.scalar_one_or_none()

            if not employee:
                employee = Employee(
                    company_id=group.company_id,
                    group_id=group.id,
                    telegram_user_id=user_id,
                    full_name=user_name,
                    username=update.effective_user.username
                )
                db.add(employee)
                await db.commit()
                await db.refresh(employee)

            # Ensure active report template exists
            tpl_stmt = select(ReportTemplate).where(ReportTemplate.company_id == group.company_id, ReportTemplate.is_active == True)
            tpl_res = await db.execute(tpl_stmt)
            template = tpl_res.scalar_one_or_none()

            if not template:
                template = ReportTemplate(company_id=group.company_id, name="Standard Daily Report", version=1)
                db.add(template)
                await db.commit()
                await db.refresh(template)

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

            if not val_result.is_valid and val_result.error_code != "E006": # Allow duplicate warning or handle cleanly
                # If error is E006 (duplicate), let's inform them or allow update
                if val_result.error_code == "E006":
                    await update.message.reply_text(f"⚠️ **Duplicate Report:** You have already submitted a report for {parsed_data['report_date']}. Use `/update` to modify it.")
                    return

                await update.message.reply_text(
                    f"❌ **RoBiKa Report Validation Failed**\n\n"
                    f"Issue detected (`{val_result.error_code}`):\n"
                    f"• {val_result.error_message}\n\n"
                    f"Please correct and resend your report."
                )
                return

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
            sync_msg = "✅ Synced to Google Sheet live!" if sync_success else "⚠️ Stored in DB, Google Sheet sync pending."

            await update.message.reply_text(
                f"✅ **REPORT RECORDED & SYNCED**\n"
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
