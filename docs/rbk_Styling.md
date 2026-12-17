# RoBiKa — UI/UX Styling & Design System (Frontend Isolation)

## 1. Design Philosophy
RoBiKa provides two primary user-facing touchpoints:
1. **The Telegram Bot Interface:** Clean, mobile-first, emoji-enhanced conversational wizards with inline keyboards.
2. **The Super Admin Dashboard / Mini App:** A professional, data-dense monitoring interface built for operational clarity, maintaining strict visual consistency via a centralized styling directory.

---

## 2. Frontend Styling Architecture (`frontend/src/styles/`)
To ensure that styling is completely separated from individual page logic and component markup, all global styles, design tokens, and utility definitions reside in `frontend/src/styles/`:

```text
frontend/src/styles/
├── globals.css         # CSS reset, base typography, Tailwind directives (@tailwind base/components/utilities)
├── tokens.css          # Design system tokens (colors, spacing, shadows, border-radius variables)
└── components.css      # Reusable atomic classes (buttons, cards, badges, inputs)
```

### Design System Token Definitions (`frontend/src/styles/tokens.css`)
```css
:root {
  --bg-primary: #0f172a;        /* Slate 900 */
  --bg-surface: #1e293b;        /* Slate 800 */
  --bg-card: #334155;           /* Slate 700 */
  --text-primary: #f8fafc;      /* Slate 50 */
  --text-muted: #94a3b8;        /* Slate 400 */
  --accent-primary: #3b82f6;    /* Blue 500 */
  --accent-hover: #2563eb;      /* Blue 600 */
  --success: #22c55e;           /* Green 500 */
  --warning: #f59e0b;           /* Amber 500 */
  --danger: #ef4444;            /* Red 500 */
  --radius-sm: 0.375rem;
  --radius-md: 0.5rem;
  --radius-lg: 0.75rem;
}
```

---

## 3. Telegram Bot UI Styling Guidelines
* **Tone & Voice:** Professional, encouraging, concise, and structured.
* **Visual Hierarchy:** 
  * Use bold headers (`**RoBiKa — Daily Report Wizard**`) for steps.
  * Use clear status icons (`✅` for success, `⚠️` for warnings, `❌` for errors, `📅` for dates, `💰` for currency).
* **Inline Keyboards:** Limit buttons to 2 columns max for mobile legibility.
