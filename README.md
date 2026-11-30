# Smart Life Planner — Pakistan Trip & Monthly PKR Budget System

**Smart Life Planner** is a complete, production-ready Python **Flask** web application built for individuals, students, salaried professionals, business owners, and families in Pakistan. Using **PKR (Pakistani Rupee)** as the default currency and an exact fixed-decimal **SQLite** single-source ledger, it unifies **Module A: Pakistan Trip Planner** and **Module B: Monthly Personal Budget Manager** with downloadable **ReportLab PDF** reports.

---

## 1. Project Objectives

1. **Real-User Simplicity for Everyday Pakistanis**: Fast under-10-second expense entry, automatic Pakistan client-local (`YYYY-MM-DD`) date handling, minimum `16px` typography, `>= 44px` accessible touch targets, and confirmation modals before deletion.
2. **Dynamic Pakistan Trip Planning & Optimization (Module A)**: Explore 12 curated Pakistani destinations with seasonal advice, compare Economy / Standard / Comfort tiers across Bus / Car / Train / Air transport, estimate 5 core travel cost categories (`Transport`, `Accommodation`, `Food`, `Activities`, `Other`), run 1-Click Automatic Budget Optimization, check `Within Budget` vs. `Over Budget` feasibility, and download official Trip PDF reports.
3. **Complete Monthly Budget & Expense Management (Module B)**: Set monthly PKR budget caps, configurable warning threshold percentages (`1–100%`, default `80%`), base and itemized monthly income records, 9 Pakistan-household starter categories + private custom categories, per-category monthly limits, and downloadable Monthly Financial Statement PDFs.
4. **Single-Source Zero Double-Counting**: Pre-trip estimates live in `trip_budget_items` (never affecting monthly cash balances), while actual trip payments are saved once in `expenses` with `trip_id` linked—counting **once** in the Monthly Dashboard and updating the Trip Summary simultaneously.

---

## 2. Core Features

### Module A: Pakistan Trip Planner
- **Pakistan Destination Explorer (`/destinations`, `/destinations/<slug>`)**: 12 pre-seeded destinations (*Hunza Valley, Skardu & Deosai, Swat & Kalam, Murree & Nathia Gali, Naran Kaghan, Neelum Valley AJK, Fairy Meadows, Lahore Heritage, Karachi Coastal, Gwadar & Makran Coast, Chitral & Kalash Valleys, Ziarat & Quetta*) with region filters and multi-option cost comparison tables.
- **Live Interactive Trip Cost Calculator (`/`, `/api/v1/trip-calculator`)**: Instant client-side and API-driven cost calculation across duration, traveler count, travel style, and transport mode.
- **5-Category Trip Cost Estimator & Package Comparator (`/trips/<id>/estimate`)**: Atomic transaction upserts across `Transport`, `Accommodation`, `Food`, `Activities`, and `Other` with side-by-side travel package comparisons.
- **1-Click Automatic Budget Optimizer (`/trips/<id>/optimize`)**: Automatically scales and balances the 5 travel categories to fit safely within the user's PKR `budget_cap` (with a 4% contingency buffer).
- **Trip Summary, Confirmation & ReportLab PDF (`/trips/<id>`, `/trips/<id>/report.pdf`)**: 4 KPI cards, `Within Budget` vs. `Over Budget` feasibility status, visual dual-bar Estimated vs. Actual comparison charts, trip confirmation & lifecycle status transitions (`planned`, `ongoing`, `completed`), and official PDF export.

### Module B: Monthly Budget Manager
- **Protected Personal Dashboard (`/dashboard`)**: Month/Year switcher, 4 live KPI cards (`Monthly Budget Cap`, `Total Monthly Spent` split by Routine vs. Trip-linked, `Remaining Budget`, `Net Monthly Savings`), SVG Donut Chart, Category progress bars, and Smart Financial Insights.
- **4-State Alert State Machine**:
  - `NO_BUDGET`: Graceful expense logging before a monthly budget is configured.
  - `NORMAL`: Emerald status banner when spending is below the user's warning threshold.
  - `NEAR_LIMIT`: Amber warning banner when spending reaches the user's chosen `alert_threshold_percent` (default `80%`).
  - `OVER_BUDGET`: Red alert banner above `100%` displaying the exact PKR excess.
- **9 Pakistan-Household Starter Categories + Custom Categories (`/categories`)**: Pre-seeded defaults (*Food, Groceries, Home Rent, Bills, Medical, Transport, Education, Shopping, Other*) plus private user-scoped custom categories and per-category monthly limits (`Planned vs. Actual`).
- **Expense CRUD & Multi-Filter History (`/expenses`, `/expenses/new`, `/expenses/<id>/edit`)**: Filter by Month, Year, Category, Linked Trip, or keyword note with a live filtered PKR subtotal and pagination.
- **Monthly Summary Report & ReportLab PDF (`/reports`, `/reports/monthly/<year>/<month>/pdf`)**: Complete monthly reconciliation table and downloadable PDF statement.

### Security, Authentication & Profile Context
- **3-Field Registration & Login (`/auth/register`, `/auth/login`)**: Fast sign-up with password hashing (`werkzeug.security`) and persistent `HttpOnly`, `SameSite=Lax` session cookies.
- **Password Recovery & In-App Change Password (`/auth/forgot-password`, `/auth/reset-password/<token>`, `/profile`)**: 30-minute single-use SHA-256 hashed reset tokens (plaintext tokens are never stored in SQLite).
- **Optional Profile Context (`/profile`)**: Optional `role` (*Student, Salaried, Business*) and `marital_status` (*Single, Married*).
- **Strict Tenant Isolation (IDOR Protection)**: Every route verifies `user_id` ownership and cross-table references (`category_id`, `trip_id`), returning `404` on unowned UUIDs.

---

## 3. Technologies Used

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Backend Framework** | Python 3.10+ & **Flask 3.0** | Modular Application Factory & Blueprints (`main`, `auth`, `budget`, `trips`, `api`) |
| **Database & ORM** | **SQLite 3** & **Flask-SQLAlchemy / SQLAlchemy 2.0** | Persistent 9-table relational storage with `PRAGMA foreign_keys=ON` and exact `NUMERIC(12, 2)` precision |
| **PDF Engine** | **ReportLab 4.2** | Dynamic server-side PDF report generation for Monthly Financial Statements & Pakistan Trip Reports |
| **Frontend UI** | **HTML5 (Jinja2), Custom CSS3, Vanilla ES6 JS** | Original responsive design system (`360px` mobile to `1440px` desktop), SVG charts, live calculators |
| **Automated QA** | **Pytest** | End-to-end functional, mathematical, IDOR security, and PDF generation tests |
| **Deployment** | **WSGI (`wsgi.py`)** | Ready for **PythonAnywhere** and GitHub |

---

## 4. System Architecture & Folder Structure

```text
smart_life_planner/
├── app/
│   ├── __init__.py              # Flask Application Factory, Jinja2 filters, DB init & seeding
│   ├── config.py                # Development, Testing, and Production (PythonAnywhere) configs
│   ├── extensions.py            # SQLAlchemy instance, SQLite PRAGMA foreign_keys=ON, PKR Decimal helpers
│   ├── models/
│   │   ├── __init__.py          # Exports all 9 SQLite models
│   │   ├── user.py              # User & PasswordResetToken models
│   │   ├── budget.py            # Budget, IncomeRecord, Category, CategoryBudgetLimit, Expense models
│   │   └── trip.py              # Destination, Trip, TripBudgetItem models
│   ├── services/
│   │   ├── seed_service.py      # Seeds 9 Pakistan household categories & 12 Pakistan destinations
│   │   ├── auth_service.py      # Registration, login, SHA-256 reset tokens, profile management
│   │   ├── budget_service.py    # Exact Decimal monthly aggregations, 4-state alerts, insights
│   │   ├── trip_service.py      # Destination estimator, option comparator, 1-Click optimizer, feasibility
│   │   └── pdf_service.py       # ReportLab PDF generators for Monthly Report & Trip Report
│   ├── blueprints/
│   │   ├── main.py              # Public homepage (/), /about, /health
│   │   ├── auth.py              # /auth/* and /profile routes
│   │   ├── budget.py            # /dashboard, /budget, /categories, /expenses, /reports, monthly PDF
│   │   ├── trips.py             # /destinations, /trips/*, estimator, optimizer, trip PDF
│   │   └── api.py               # /api/v1/* JSON endpoints
│   ├── templates/               # 20 responsive Jinja2 HTML5 templates
│   └── static/
│       ├── css/main.css         # Original Emerald (#14532D) responsive design system
│       └── js/app.js            # Interactive calculators, client-local dates, modals & SVG donut chart
├── tests/
│   ├── conftest.py              # Isolated in-memory SQLite fixtures
│   ├── test_auth.py             # Auth, single-use reset tokens, profile & session tests
│   ├── test_budget.py           # 9 categories, worked PKR example, zero double-counting & alert tests
│   ├── test_trips.py            # Destination explorer, optimizer, feasibility, confirmation & IDOR tests
│   └── test_pdf.py              # ReportLab PDF verification for both modules
├── run.py                       # Local development server entry point
├── wsgi.py                      # PythonAnywhere WSGI entry point
├── requirements.txt             # Pinned Python dependencies
├── .env.example                 # Environment variables template
└── README.md                    # Project documentation
```

---

## 5. Database Overview (9 Normalized SQLite Tables)

1. **`users`**: UUID primary key, `name`, lowercase unique `email`, `password_hash`, optional `role` (`Student`, `Salaried`, `Business`), and `marital_status` (`Single`, `Married`).
2. **`password_reset_tokens`**: UUID primary key, `user_id` (`ON DELETE CASCADE`), unique `token_hash` (SHA-256), `expires_at` (30 minutes), `used_at`.
3. **`destinations`**: 12 curated Pakistan destinations with `slug`, `region`, `best_season`, `recommended_days`, `daily_economy_pkr`, `daily_standard_pkr`, `daily_comfort_pkr`, `transport_bus_pkr`, `transport_car_pkr`, `transport_air_pkr`, and `highlights`.
4. **`budgets`**: Unique per `(user_id, year, month)`, storing `budget_amount`, optional `income_amount`, `alert_threshold_percent` (default `80`), and `currency = 'PKR'`.
5. **`income_records`**: Itemized monthly income sources (`source_name`, `amount`, `received_date`) per user.
6. **`categories`**: 9 shared starter defaults (`user_id IS NULL, is_default = TRUE`) plus private custom categories (`user_id IS NOT NULL`).
7. **`category_budget_limits`**: Optional per-category monthly PKR caps for Planned vs. Actual category comparisons.
8. **`trips`**: User trip plans storing `destination`, `departure_city`, `start_date`, `end_date`, `travelers`, `travel_style`, `transport_mode`, `budget_cap`, `alert_threshold_percent`, `status` (`planned`, `ongoing`, `completed`), and `is_confirmed`.
9. **`trip_budget_items`** & **`expenses`**: `trip_budget_items` stores atomic 5-category pre-trip estimates (`Transport`, `Accommodation`, `Food`, `Activities`, `Other`), while `expenses` is the single-source ledger with `trip_id` (`ON DELETE SET NULL`) guaranteeing **zero double-counting**.

---

## 6. Local Installation & Execution Instructions

### Prerequisites
- Python 3.10 or higher

### Step 1: Create and Activate a Virtual Environment
```bash
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
source .venv/bin/activate
```

### Step 2: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 3: Run the Application
```bash
python run.py
```
The SQLite database (`smart_life_planner.db`), all 9 tables, the 9 Pakistan-household starter categories, and the 12 Pakistan travel destinations are initialized automatically on first startup. Open `http://127.0.0.1:5000` in your browser.

---

## 7. Running Automated Tests

Run the complete automated `pytest` verification suite:
```bash
pytest -v
```

---

## 8. PythonAnywhere Deployment Instructions

1. **Upload or Clone Repository**:
   Log in to [PythonAnywhere](https://www.pythonanywhere.com/), open a **Bash Console**, and clone your GitHub repository:
   ```bash
   git clone https://github.com/<your-username>/smart-life-planner.git
   cd smart-life-planner
   ```
2. **Create Virtual Environment & Install Packages**:
   ```bash
   mkvirtualenv --python=/usr/bin/python3.10 smartlife-venv
   pip install -r requirements.txt
   ```
3. **Configure Web App & WSGI**:
   - In the PythonAnywhere **Web** tab, click **Add a new web app** → **Manual configuration** → **Python 3.10**.
   - Set **Source code** and **Working directory** to `/home/<your-username>/smart-life-planner`.
   - Set **Virtualenv** to `/home/<your-username>/.virtualenvs/smartlife-venv`.
   - Open the **WSGI configuration file** link and replace its contents with:
     ```python
     import os
     import sys

     project_home = '/home/<your-username>/smart-life-planner'
     if project_home not in sys.path:
         sys.path.insert(0, project_home)

     os.environ['FLASK_ENV'] = 'production'
     os.environ['SECRET_KEY'] = 'replace-with-a-long-random-production-secret-key'

     from wsgi import application
     ```
4. **Configure Static Files Mapping**:
   - In the PythonAnywhere **Web** tab under **Static files**, add:
     - **URL**: `/static/`
     - **Directory**: `/home/<your-username>/smart-life-planner/app/static`
5. **Reload Web App**:
   - Click the green **Reload** button at the top of the **Web** tab. Your SQLite database will automatically initialize and seed on the first request.

---

## 9. Future Improvements (Version 2+ Roadmap)
- Automated recurring monthly bill reminders and savings goal trackers.
- Excel/CSV ledger import & export alongside ReportLab PDF statements.
- Optional SMTP/Resend live email dispatch for password reset links and weekly budget digests.
- Shared family household wallets and multi-currency conversion for international trips.
