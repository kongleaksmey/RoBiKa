import os
import asyncio
import gspread
from datetime import date as dt_date
from google.oauth2.service_account import Credentials
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from src.services.parser import parse_report_text
from src.database import AsyncSessionLocal
from src.models.group import TelegramGroup
from src.models.employee import Employee
from src.models.company import Company
from src.models.template import ReportTemplate, TemplateField
from src.models.report import Report
from src.models.workbook import Workbook
from src.services.validator import ValidationEngine
from src.services.exporter import GoogleSheetsExporter
from src.schemas.report import ReportSubmissionSchema
from sqlalchemy import select, delete


def create_group_spreadsheet(group_name: str, chat_id: int) -> str:
    credentials_file = os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE", "credentials.json")
    if not os.path.exists(credentials_file):
        raise FileNotFoundError(
            f"Google service account credentials file not found at {credentials_file}"
        )

    credentials = Credentials.from_service_account_file(
        credentials_file,
        scopes=[
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive",
        ],
    )
    client = gspread.authorize(credentials)
    spreadsheet = client.create(f"RoBiKa - {group_name} ({chat_id})")

    admin_emails = [
        email.strip()
        for email in os.getenv("GOOGLE_SHEET_ADMIN_EMAILS", "").split(",")
        if email.strip()
    ]
    for email in admin_emails:
        spreadsheet.share(email, perm="writer", notify=True)

    return spreadsheet.id


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        chat_type = update.effective_chat.type
        chat_id = update.effective_chat.id
        group_name = update.effective_chat.title or update.effective_user.full_name

        async with AsyncSessionLocal() as db:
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
                await db.commit()
                await db.refresh(group)

            wb_stmt = select(Workbook).where(Workbook.group_id == group.id)
            wb_res = await db.execute(wb_stmt)
            wb = wb_res.scalar_one_or_none()
            if not wb:
                spreadsheet_id = await asyncio.to_thread(
                    create_group_spreadsheet,
                    group_name,
                    chat_id,
                )
                wb = Workbook(
                    group_id=group.id,
                    spreadsheet_id=spreadsheet_id,
                    sheet_name=os.getenv("GOOGLE_SHEET_NAME", "Sheet1"),
                )
                db.add(wb)
                await db.commit()
                await db.refresh(wb)
            sheet_url = f"https://docs.google.com/spreadsheets/d/{wb.spreadsheet_id}/edit" if wb else "https://docs.google.com/spreadsheets"

        webapp_url = os.getenv("MINI_APP_URL", "https://robika.vercel.app")
        keyboard = []
        is_admin = False
        if chat_type in ("group", "supergroup"):
            member = await context.bot.get_chat_member(chat_id, update.effective_user.id)
            is_admin = member.status in ("creator", "administrator")
        if is_admin and wb:
            keyboard.append([InlineKeyboardButton("📊 Open Admin Google Sheet", url=sheet_url)])
        keyboard.append([InlineKeyboardButton("🚀 Open Super Admin Mini App", web_app=WebAppInfo(url=webapp_url))])
        reply_markup = InlineKeyboardMarkup(keyboard)

        await update.message.reply_text(
            f"🤖 **RoBiKa Bot Connected!**\n\n"
            f"Welcome to automated SME reporting for *{group_name}*.\n"
            f"Send your daily reports starting with `REPORT` or use `/new` for templates.\n\n"
            f"📎 **Quick Access:**",
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )
    except Exception as e:
        print(f"Error in start_command: {e}")
        await update.message.reply_text(f"🤖 **RoBiKa Bot Connected!**\n\nWelcome to automated SME reporting.")

async def new_report_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    async with AsyncSessionLocal() as db:
        group_result = await db.execute(select(TelegramGroup).where(TelegramGroup.chat_id == update.effective_chat.id))
        group = group_result.scalar_one_or_none()
        template = None
        if group:
            template_result = await db.execute(
                select(ReportTemplate).where(ReportTemplate.group_id == group.id, ReportTemplate.is_active == True)
            )
            template = template_result.scalars().first()
        lines = ["REPORT", f"Date: {dt_date.today().isoformat()}"]
        if template:
            fields_result = await db.execute(select(TemplateField).where(TemplateField.template_id == template.id))
            for field in fields_result.scalars().all():
                lines.append(f"{field.field_key}: ")
        else:
            lines.extend(["Sales: ", "Customers: ", "Expenses: ", "Problems: "])
        await update.message.reply_text(
            f"📝 **{template.name if template else 'RoBiKa Daily Report'} Template**\n\n"
            "Please send:\n\n" + "\n".join(lines)
        )

async def today_status_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_name = update.effective_user.full_name
    chat_id = update.effective_chat.id

    try:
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

            today_date = dt_date.today()
            rep_stmt = select(Report).where(Report.employee_id == emp.id, Report.report_date == today_date)
            rep_res = await db.execute(rep_stmt)
            rep = rep_res.scalar_one_or_none()

            status_text = f"✅ Submitted for today ({today_date})." if rep else "⚠️ Not submitted yet today."
            await update.message.reply_text(f"🔍 Employee `{emp.full_name}`\nStatus: {status_text}")
    except Exception as e:
        print(f"Error in today_status_command: {e}")
        await update.message.reply_text(f"⚠️ Status check error: {str(e)}")

async def update_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    report_id = context.args[0] if context.args else None
    if report_id:
        context.user_data["pending_update"] = report_id
        await update.message.reply_text(
            "✏️ Send the corrected `REPORT` text now. "
            f"It will replace report `{report_id}`."
        )
        return

    async with AsyncSessionLocal() as db:
        employee_result = await db.execute(select(Employee).where(Employee.telegram_user_id == user_id))
        employee = employee_result.scalar_one_or_none()
        reports = []
        if employee:
            reports_result = await db.execute(
                select(Report).where(Report.employee_id == employee.id).order_by(Report.created_at.desc()).limit(10)
            )
            reports = reports_result.scalars().all()
    if not reports:
        await update.message.reply_text("No reports found.")
        return
    listing = "\n".join(
        f"{r.report_date} • `{r.id}`" for r in reports
    )
    await update.message.reply_text(
        "✏️ Choose a report to update:\n"
        f"{listing}\n\n"
        "Then run `/update <report_id>` and send the corrected REPORT."
    )

async def delete_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    report_id = context.args[0] if context.args else None

    try:
        async with AsyncSessionLocal() as db:
            emp_stmt = select(Employee).where(Employee.telegram_user_id == user_id)
            emp_res = await db.execute(emp_stmt)
            emp = emp_res.scalar_one_or_none()

            if not emp:
                await update.message.reply_text("⚠️ You are not registered as an employee.")
                return

            if report_id:
                rep_res = await db.execute(select(Report).where(Report.id == report_id, Report.employee_id == emp.id))
                rep = rep_res.scalar_one_or_none()
            else:
                rep_res = await db.execute(
                    select(Report).where(Report.employee_id == emp.id).order_by(Report.created_at.desc()).limit(10)
                )
                reports = rep_res.scalars().all()
                if not reports:
                    await update.message.reply_text("No reports found.")
                    return
                listing = "\n".join(f"{r.report_date} • `{r.id}`" for r in reports)
                await update.message.reply_text(
                    "Choose a report to delete:\n"
                    f"{listing}\n\n"
                    "Then run `/delete <report_id>`."
                )
                return

            if not rep:
                await update.message.reply_text("Report not found.")
                return

            await db.delete(rep)
            await db.commit()

            await update.message.reply_text("🗑️ Report deleted successfully.")
    except Exception as e:
        print(f"Error in delete_command: {e}")
        await update.message.reply_text(f"❌ Error deleting report: {str(e)}")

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

            # Robustly ensure report_date is a datetime.date object using dt_date
            report_date_val = parsed_data["report_date"]
            if isinstance(report_date_val, str):
                report_date_val = dt_date.fromisoformat(report_date_val)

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

            tpl_stmt = select(ReportTemplate).where(
                ReportTemplate.group_id == group.id,
                ReportTemplate.is_active == True
            )
            tpl_res = await db.execute(tpl_stmt)
            template = tpl_res.scalar_one_or_none()
            if not template:
                tpl_stmt = select(ReportTemplate).where(
                    ReportTemplate.company_id == group.company_id,
                    ReportTemplate.is_active == True
                )
                tpl_res = await db.execute(tpl_stmt)
                template = tpl_res.scalar_one_or_none()

            if not template:
                template = ReportTemplate(company_id=group.company_id, group_id=group.id, name="Standard Daily Report", version=1)
                db.add(template)
                await db.commit()
                await db.refresh(template)

            submission = ReportSubmissionSchema(
                chat_id=chat_id,
                telegram_user_id=user_id,
                report_date=report_date_val,
                data={key: value for key, value in parsed_data.items() if key != "report_date"}
            )

            pending_update = context.user_data.pop("pending_update", None)
            if pending_update:
                existing_result = await db.execute(
                    select(Report).where(Report.id == pending_update, Report.employee_id == employee.id)
                )
                existing_report = existing_result.scalar_one_or_none()
                if not existing_report:
                    await update.message.reply_text("Report not found or you do not own it.")
                    return
                existing_report.data = submission.data
                existing_report.report_date = report_date_val
                existing_report.status = "STORED"
                await db.commit()
                await db.refresh(existing_report)
                report_obj = existing_report
                action_title = "REPORT UPDATED"
            else:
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

                new_report = Report(
                    group_id=group.id,
                    employee_id=employee.id,
                    template_id=template.id,
                    report_date=report_date_val,
                    data=submission.data,
                    status="STORED"
                )
                db.add(new_report)
                await db.commit()
                await db.refresh(new_report)
                report_obj = new_report
                action_title = "REPORT RECORDED & SYNCED"

            exporter = GoogleSheetsExporter(db)
            sync_success = await exporter.sync_report_to_sheet(str(report_obj.id))
            sync_msg = "✅ Synced to Google Sheet live!" if sync_success else "⚠️ Stored in DB, Google Sheet sync pending."

            summary = "\n".join(f"• {key}: {value}" for key, value in submission.data.items())
            await update.message.reply_text(
                f"✅ **{action_title}**\n"
                "──────────────────\n"
                f"📅 Date: {report_date_val}\n"
                f"👤 Employee: {employee.full_name}\n"
                f"{summary}\n"
                "──────────────────\n"
                f"{sync_msg}"
            )

        except ValueError as ve:
            await update.message.reply_text(f"❌ **Parsing Error:**\n{str(ve)}")
        except Exception as e:
            print(f"Error handling report message: {e}")
            await update.message.reply_text(f"❌ **System Error:** Could not process report. ({str(e)})")

def create_bot_application():
    token = os.getenv("TELEGRAM_BOT_TOKEN", "DUMMY_TOKEN")
    application = Application.builder().token(token).build()

    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("new", new_report_command))
    application.add_handler(CommandHandler("today", today_status_command))
    application.add_handler(CommandHandler("update", update_command))
    application.add_handler(CommandHandler("delete", delete_command))
    application.add_handler(MessageHandler(filters.StatusUpdate.NEW_CHAT_MEMBERS, start_command))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_report_message))

    return application
