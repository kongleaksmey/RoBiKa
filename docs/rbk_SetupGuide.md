# RoBiKa — Developer Setup Guide

Welcome to the RoBiKa project! Follow this step-by-step guide to set up your local development environment using the latest stable technology stack (Python 3.12+, PostgreSQL 17, and decoupled Frontend/Backend).

## 1. Prerequisites
* **Python 3.12+** installed on your machine.
* **Node.js 20+ & npm** (for the React Frontend).
* **Docker & Docker Compose** installed and running.
* A **Telegram Bot Token** (obtained via [@BotFather](https://t.me/botfather)).
* A **Google Cloud Service Account JSON Key** (for Google Sheets API access).

---

## 2. Repository Structure & Setup
Navigate to your local project directory:
```bash
cd "C:\Users\U-ser\OneDrive - Cambodia Academy of Digital Technology\me\y3\t1\de\pj"
```

---

## 3. Environment Variables (`.env`)
Create a `.env` file in the root directory:
```env
# Application
APP_ENV=development
DEBUG=true

# Database (PostgreSQL 17)
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/robika_db

# Telegram Bot
TELEGRAM_BOT_TOKEN=your_telegram_bot_token_here
WEBHOOK_URL=https://your-domain.ngrok-free.app/api/v1/webhook/telegram

# Google Sheets
GOOGLE_SERVICE_ACCOUNT_FILE=path/to/service_account.json
```

---

## 4. Running Infrastructure with Docker Compose
Start PostgreSQL 17 using Docker Compose:
```bash
docker-compose up -d
```

---

## 5. Backend Setup (Python 3.12+)
Navigate to `backend/`, create a virtual environment, and install dependencies:
```bash
cd backend
python -m venv venv
# On Windows PowerShell:
.\venv\Scripts\Activate.ps1

pip install --upgrade pip
pip install -e .
```

Run database migrations:
```bash
alembic upgrade head
```

Start the FastAPI development server:
```bash
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

---

## 6. Frontend Setup (React + Vite + Tailwind CSS)
In a separate terminal, navigate to `frontend/`:
```bash
cd frontend
npm install
npm run dev
```
*(Frontend styles are strictly isolated under `frontend/src/styles/`)*
