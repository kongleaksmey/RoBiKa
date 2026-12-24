import os
import asyncio
import gspread
from datetime import date as dt_date
from google.oauth2.service_account import Credentials
from datetime import datetime, time
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes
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


def create_group_spreadsheet(
    group_name: str,
    chat_id: int,
    admin_email: str | None = None,
) -> str:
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
    folder_id = os.getenv("GOOGLE_DRIVE_FOLDER_ID")
    if folder_id:
        spreadsheet = client.create(
            f"RoBiKa - {group_name} ({chat_id})",
            folder_id=folder_id,
        )
    else:
        spreadsheet = client.create(f"RoBiKa - {group_name} ({chat_id})")

    admin_emails = [
        email.strip()
        for email in os.getenv("GOOGLE_SHEET_ADMIN_EMAILS", "").split(",")
        if email.strip()
    ]
    if admin_email:
        admin_emails.append(admin_email.strip())
    seen = set()
    for email in admin_emails:
        if not email or email in seen:
            continue
        seen.add(email)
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
                company = await db.get(Company, group.company_id)
                spreadsheet_id = await asyncio.to_thread(
                    create_group_spreadsheet,
                    group_name,
                    chat_id,
                    company.admin_email,
                )
                wb = Workbook(
                    group_id=group.id,
                    company_id=company.id,
                    spreadsheet_id=spreadsheet_id,
                    spreadsheet_url=f"https://docs.google.com/spreadsheets/d/{spreadsheet_id}/edit",
                    admin_email=company.admin_email,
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
        await open_report_for_update(update, context, report_id)
        return

    async with AsyncSessionLocal() as db:
        employee_result = await db.execute(select(Employee).where(Employee.telegram_user_id == user_id))
        employee = employee_result.scalar_one_or_none()
        reports = []
        if employee:
            reports_result = await db.execute(
                select(Report).where(
                    Report.employee_id == employee.id,
                    Report.report_date == dt_date.today(),
                ).order_by(Report.created_at.desc()).limit(10)
            )
            reports = reports_result.scalars().all()
    if not reports:
        await update.message.reply_text("No reports available to update. Use /new to create one.")
        return
    if datetime.now().time() >= time(0, 0):
        pass
    cutoff = os.getenv("REPORT_EDIT_CUTOFF", "23:59")
    hour, minute = (int(value) for value in cutoff.split(":"))
    if datetime.now().time() >= time(hour, minute):
        await update.message.reply_text("This report is locked and cannot be updated.")
        return
    if len(reports) == 1:
        await open_report_for_update(update, context, str(reports[0].id))
        return

    keyboard = []
    for index, report in enumerate(reports, start=1):
        submitted = report.created_at.strftime("%I:%M %p") if report.created_at else "--"
        keyboard.append([InlineKeyboardButton(
            f"📅 Report #{index:03d} — {submitted}",
            callback_data=f"update_report:{report.id}",
        )])
    keyboard.append([InlineKeyboardButton("❌ Cancel", callback_data="update_cancel")])
    await update.message.reply_text(
        "📝 **Update Report**\n\n"
        "You have multiple reports available for editing. Please select a report:",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown",
    )


async def open_report_for_update(update: Update, context: ContextTypes.DEFAULT_TYPE, report_id: str):
    context.user_data["pending_update"] = report_id
    await update.effective_message.reply_text(
        "✏️ Opening report for editing.\n"
        "Send the corrected `REPORT` text now."
    )


async def update_report_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.data == "update_cancel":
        await query.edit_message_text("❌ Update cancelled.")
        return
    report_id = query.data.split(":", 1)[1]
    context.user_data["pending_update"] = report_id
    await query.edit_message_text(
        "✏️ Opening report for editing.\n"
        "Send the corrected `REPORT` text now."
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


async def register_company_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_type = update.effective_chat.type
    member = await context.bot.get_chat_member(update.effective_chat.id, update.effective_user.id)
    if chat_type in ("group", "supergroup") and member.status not in ("creator", "administrator"):
        await update.message.reply_text("Only Telegram group admins can register a company.")
        return

    text = " ".join(context.args).strip() if context.args else ""
    if text:
        parts = [part.strip() for part in text.rsplit("|", 1)]
        if len(parts) == 2:
            context.user_data["company_name"] = parts[0]
            context.user_data["pending_admin_email"] = True
            await update.message.reply_text(f"Company: {parts[0]}\nEnter the Super Admin Google email:")
            return
        context.user_data["pending_company_name"] = True
        context.user_data["pending_company_text"] = text
        await update.message.reply_text("Enter the Super Admin Google email:")
        return

    context.user_data["pending_company_name"] = True
    await update.message.reply_text("Register your company.\n\nCompany name:")


async def create_sheet_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await ensure_company_sheet(update, context)


async def sheet_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    async with AsyncSessionLocal() as db:
        group_result = await db.execute(select(TelegramGroup).where(TelegramGroup.chat_id == chat_id))
        group = group_result.scalar_one_or_none()
        workbook = None
        if group:
            workbook_result = await db.execute(select(Workbook).where(Workbook.group_id == group.id))
            workbook = workbook_result.scalar_one_or_none()
    if workbook:
        await update.message.reply_text(
            "📊 Google Spreadsheet:\n"
            f"https://docs.google.com/spreadsheets/d/{workbook.spreadsheet_id}/edit"
        )
    else:
        await update.message.reply_text("No spreadsheet attached yet. Run /create_sheet.")


async def add_manager_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    email = " ".join(context.args).strip()
    if not email:
        await update.message.reply_text("Usage: /add_manager manager@example.com")
        return

    chat_id = update.effective_chat.id
    async with AsyncSessionLocal() as db:
        group_result = await db.execute(select(TelegramGroup).where(TelegramGroup.chat_id == chat_id))
        group = group_result.scalar_one_or_none()
        workbook = None
        if group:
            workbook_result = await db.execute(select(Workbook).where(Workbook.group_id == group.id))
            workbook = workbook_result.scalar_one_or_none()
    if not workbook:
        await update.message.reply_text("No spreadsheet attached yet.")
        return

    credentials_file = os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE", "credentials.json")
    credentials = Credentials.from_service_account_file(
        credentials_file,
        scopes=["https://www.googleapis.com/auth/spreadsheets", "https://www.googleapis.com/auth/drive"],
    )
    client = gspread.authorize(credentials)
    spreadsheet = client.open_by_key(workbook.spreadsheet_id)
    spreadsheet.share(email, perm="reader", notify=True)
    await update.message.reply_text(f"Manager access granted to {email}.")


async def ensure_company_sheet(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    chat_name = update.effective_chat.title or update.effective_user.full_name
    async with AsyncSessionLocal() as db:
        group_result = await db.execute(select(TelegramGroup).where(TelegramGroup.chat_id == chat_id))
        group = group_result.scalar_one_or_none()
        if not group:
            await update.message.reply_text("Register the Telegram group by running /start first.")
            return

        workbook_result = await db.execute(select(Workbook).where(Workbook.group_id == group.id))
        workbook = workbook_result.scalar_one_or_none()
        if workbook:
            await update.message.reply_text(
                "Spreadsheet already created:\n"
                f"https://docs.google.com/spreadsheets/d/{workbook.spreadsheet_id}/edit"
            )
            return

        company_result = await db.execute(select(Company).where(Company.id == group.company_id))
        company = company_result.scalar_one()
        if not company.admin_email:
            await update.message.reply_text("No Super Admin Google email configured. Run /register_company.")
            return

        try:
            spreadsheet_id = await asyncio.to_thread(
                create_group_spreadsheet,
                company.name,
                chat_id,
                company.admin_email,
            )
        except Exception as exc:
            await update.message.reply_text(f"Spreadsheet creation failed: {exc}")
            return

        workbook = Workbook(
            group_id=group.id,
            company_id=company.id,
            spreadsheet_id=spreadsheet_id,
            spreadsheet_url=f"https://docs.google.com/spreadsheets/d/{spreadsheet_id}/edit",
            admin_email=company.admin_email,
            sheet_name=os.getenv("GOOGLE_SHEET_NAME", "Sheet1"),
        )
        db.add(workbook)
        await db.commit()
    await update.message.reply_text(
        "Spreadsheet created successfully!\n\n"
        f"Company: {company.name}\n"
        "Permission: Editor\n"
        "✓ Admin access granted\n\n"
        f"📊 https://docs.google.com/spreadsheets/d/{spreadsheet_id}/edit"
    )

async def handle_report_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    pending_company_name = context.user_data.pop("pending_company_name", False)
    pending_admin_email = context.user_data.pop("pending_admin_email", False)
    if pending_company_name or pending_admin_email:
        chat_id = update.effective_chat.id
        text = (update.message.text or "").strip()
        if pending_company_name:
            provided = context.user_data.pop("pending_company_text", None)
            company_name = provided or text
            context.user_data["company_name"] = company_name
            await update.message.reply_text(
                f"Company: {company_name}\nEnter the Super Admin Google email:"
            )
            context.user_data["pending_admin_email"] = True
            return

        company_name = context.user_data.pop("company_name", None)
        if not company_name:
            await update.message.reply_text("Company registration cancelled. Run /register_company again.")
            return
        async with AsyncSessionLocal() as db:
            group_result = await db.execute(select(TelegramGroup).where(TelegramGroup.chat_id == chat_id))
            group = group_result.scalar_one_or_none()
            if group:
                company = await db.get(Company, group.company_id)
                company.name = company_name
                company.admin_email = text
            else:
                company = Company(name=company_name, admin_email=text)
                db.add(company)
                await db.flush()
            await db.commit()
        await update.message.reply_text(
            f"Company registered: {company_name}\n"
            f"Super Admin email: {text}\n"
            "Run /create_sheet to create the company spreadsheet."
        )
        if group:
            await ensure_company_sheet(update, context)
        return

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
    application.add_handler(CommandHandler("register_company", register_company_command))
    application.add_handler(CommandHandler("create_sheet", create_sheet_command))
    application.add_handler(CommandHandler("sheet", sheet_command))
    application.add_handler(CommandHandler("add_manager", add_manager_command))
    application.add_handler(CallbackQueryHandler(update_report_callback, pattern=r"^(update_report:|update_cancel)"))
    application.add_handler(MessageHandler(filters.StatusUpdate.NEW_CHAT_MEMBERS, start_command))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_report_message))

    return application
