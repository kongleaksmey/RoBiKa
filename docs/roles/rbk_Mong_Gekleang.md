# Individual Role Specification: Mong Gekleang
## Role: Telegram Bot & State Machine Developer

### Core Responsibilities
1. **Telegram Bot Setup (`src/bot/`):**
   * Initialize the `python-telegram-bot` application.
   * Configure command handlers and conversation handlers.
2. **Interactive Wizard Flow (`/new` Command):**
   * Implement the multi-step conversational state machine for daily reporting.
   * Design prompts for Date, Sales, Customers, Expenses, and Problems.
   * Implement inline keyboards (`[📅 Today]`, `[🟢 No Issues]`, `[✅ Confirm]`) for frictionless mobile interaction.
3. **Shortcut & Management Commands:**
   * `/today`: Check submission status for the current day.
   * `/update`: Allow editing of submitted reports before midnight.
   * `/help`: Display user instructions.
4. **User Feedback & Notification Integration:**
   * Format success cards and error correction messages sent back to the Telegram group or chat.

### Key Deliverables
* `src/bot/main_bot.py`
* `src/bot/handlers/report_wizard.py`
* `src/bot/keyboards.py`
