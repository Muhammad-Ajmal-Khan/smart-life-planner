<div align="center">

![Smart Life Planner Animated Banner](assets/banner.svg)

# Smart Life Planner
### Pakistan Trip Planner & Monthly PKR Personal Budget System

**Author:** [Muhammad-Ajmal-Khan](https://github.com/Muhammad-Ajmal-Khan)  
**Live Preview:** https://testakstudio.pythonanywhere.com/

[![Live Demo](https://img.shields.io/badge/Live%20Demo-PythonAnywhere-14532D?style=for-the-badge)](https://testakstudio.pythonanywhere.com/)
[![Python](https://img.shields.io/badge/Python-3.10%2B-166534?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-3.0.3-111827?style=for-the-badge&logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![SQLite](https://img.shields.io/badge/SQLite-9%20Tables-15803d?style=for-the-badge&logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![Tests](https://img.shields.io/badge/Pytest-10%2F10%20Passed-16a34a?style=for-the-badge)](tests/)

</div>

---

## 1. Live Application & Visual Output Preview

> **Try it Live:** Visit **[https://testakstudio.pythonanywhere.com/](https://testakstudio.pythonanywhere.com/)** to explore the 12 Pakistani destinations, run the live PKR Trip Cost Estimator, create a personal account, manage monthly budgets, and download ReportLab PDF statements.

![Smart Life Planner Dashboard & Trip Output Preview](assets/dashboard_preview.svg)

---

## 2. Topic Key Points & Core Engineering Concepts

1. **Single-Source Zero Double-Counting Ledger**:
   - Pre-trip cost estimates live in `trip_budget_items` across 5 travel categories (`Transport`, `Accommodation`, `Food`, `Activities`, `Other`) and **never** deduct from monthly household spending.
   - Actual trip payments are logged once in `expenses` with `trip_id` attached—counting **once** in the Monthly Dashboard while simultaneously updating the Trip Summary (`ON DELETE SET NULL` preserves monthly history if a trip is deleted).
2. **Exact Fixed-Decimal PKR Arithmetic**:
   - All monetary columns use `NUMERIC(12, 2)` paired with Python `Decimal` (`ROUND_HALF_UP`), eliminating binary floating-point rounding drift.
3. **4-State Configurable Budget Alert Machine**:
   - `NO_BUDGET` (graceful expense logging before setting a budget) → `NORMAL` (Emerald) → `NEAR_LIMIT` (Amber banner at user-configured threshold %, default `80%`) → `OVER_BUDGET` (Red banner showing exact PKR excess).
4. **Pakistan-First Domain Design**:
   - Pre-seeded with **9 Pakistan-household starter categories** (*Food, Groceries, Home Rent, Bills, Medical, Transport, Education, Shopping, Other*) + private custom categories, and **12 curated Pakistani travel destinations** (*Hunza, Skardu, Swat, Murree, Naran, Neelum Valley, Fairy Meadows, Lahore, Karachi, Gwadar, Chitral, Ziarat*).
5. **Client-Local Date Isolation (`YYYY-MM-DD`)**:
   - Half-open month queries (`expense_date >= YYYY-MM-01 AND expense_date < next_month_01`) prevent UTC+5 midnight day-shift and leap-year February boundary bugs.
6. **1-Click Trip Budget Optimizer & Feasibility Check**:
   - Evaluates `Estimated Trip Cost <= budget_cap` (`Within Budget` vs. `Over Budget`) and can automatically scale/rebalance the 5 travel categories to fit within `96%` of the user's PKR cap.
7. **Tenant Isolation & Security (IDOR Defense)**:
   - Password hashing via `werkzeug.security`, `HttpOnly` rotating session cookies, 30-minute single-use SHA-256 password reset tokens, and strict `user_id` ownership verification on every route.

---

## 3. System Architecture & Database Diagram

![Smart Life Planner System Architecture](assets/architecture.svg)

### Entity Relationship Overview (9 Normalized SQLite Tables)

```mermaid
erDiagram
    USERS ||--o{ PASSWORD_RESET_TOKENS : "requests"
    USERS ||--o{ BUDGETS : "configures"
    USERS ||--o{ INCOME_RECORDS : "earns"
    USERS ||--o{ CATEGORIES : "creates custom"
    USERS ||--o{ CATEGORY_BUDGET_LIMITS : "sets caps"
    USERS ||--o{ EXPENSES : "logs"
    USERS ||--o{ TRIPS : "plans"
    DESTINATIONS ||--o{ TRIPS : "benchmarks"
    CATEGORIES ||--o{ EXPENSES : "classifies"
    TRIPS ||--o{ TRIP_BUDGET_ITEMS : "5-category estimates"
    TRIPS ||--o{ EXPENSES : "links actual spend (SET NULL)"
```

---

## 4. Folder Structure

```text
smart-life-planner/
├── assets/                          # Animated SVG banner, architecture & preview diagrams
│   ├── banner.svg
│   ├── architecture.svg
│   └── dashboard_preview.svg
├── app/
│   ├── __init__.py                  # Flask Application Factory, Jinja2 filters, DB init & seeding
│   ├── config.py                    # Development, Testing, and Production configs
│   ├── extensions.py                # SQLAlchemy, SQLite PRAGMA foreign_keys=ON, PKR Decimal helpers
│   ├── models/                      # 9 SQLite models (user.py, budget.py, trip.py)
│   ├── services/                    # Business logic (auth, budget, trip, seed, ReportLab PDF)
│   ├── blueprints/                  # Modular routes (main, auth, budget, trips, api)
│   ├── templates/                   # 20 responsive HTML5/Jinja2 templates
│   └── static/
│       ├── css/main.css             # Minimalist Emerald (#14532D) responsive design system
│       └── js/app.js                # Client-local dates, live calculators, SVG donut chart, modals
├── tests/                           # Automated Pytest verification suite (10/10 passing)
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_budget.py
│   ├── test_trips.py
│   └── test_pdf.py
├── run.py                           # Local development entry point
├── wsgi.py                          # PythonAnywhere WSGI entry point
├── requirements.txt                 # Pinned Python dependencies
├── .env.example                     # Safe environment variable template
├── .gitignore                       # Excludes .env, *.db, caches & local artifacts
└── README.md
```

---

## 5. Installation, Git & How to Use

### Local Installation & Execution
```bash
# 1. Clone the repository
git clone https://github.com/Muhammad-Ajmal-Khan/smart-life-planner.git
cd smart-life-planner

# 2. Create & activate virtual environment
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
source .venv/bin/activate

# 3. Install dependencies & run
pip install -r requirements.txt
python run.py
```
Open `http://127.0.0.1:5000` in your browser. The SQLite database (`smart_life_planner.db`), 9 default categories, and 12 Pakistan destinations are automatically initialized on first startup.

### Git Push Workflow (Updating Your Repository)
```bash
git add .
git commit -m "Update README with live link, assets, diagrams, and test results"
git push origin main
```

### How to Use Smart Life Planner
1. **Explore Pakistan Destinations (`/destinations`)**: Browse 12 destinations with seasonal tips, daily Economy/Standard/Comfort benchmarks, and Bus/Car/Air comparisons.
2. **Create Account (`/auth/register`)**: Fast 3-field sign-up (`Name`, `Email`, `Password`) with optional `Role` and `Marital Status`.
3. **Configure Monthly Budget (`/budget`)**: Set your monthly PKR cap, optional monthly income/extra income records, and custom alert threshold %.
4. **Log Daily or Trip Expenses (`/expenses/new`)**: Enter PKR amount, category, local date, and optionally link to a Pakistan trip.
5. **Plan & Optimize Trips (`/trips/new` → `/trips/<id>/estimate`)**: Estimate the 5 travel categories, compare travel tiers, click **Auto-Optimize** if over cap, confirm your trip, and export **ReportLab PDF Reports** (`/reports/monthly/<year>/<month>/pdf` & `/trips/<id>/report.pdf`).

---

## 6. Automated Test Case Results (`Pytest`)

All **10 automated test suites** pass with **100% pass rate** (`10 passed in 6.01s`):

```text
$ pytest -v
============================= test session starts =============================
tests/test_auth.py::test_public_homepage_and_health PASSED               [ 10%]
tests/test_auth.py::test_registration_login_logout_and_protected_routes PASSED [ 20%]
tests/test_auth.py::test_forgot_reset_password_single_use_token_and_change_password PASSED [ 30%]
tests/test_budget.py::test_nine_starter_categories_and_custom_category_isolation PASSED [ 40%]
tests/test_budget.py::test_graceful_no_budget_and_month_boundary_isolation PASSED [ 50%]
tests/test_budget.py::test_worked_pkr_verification_example_and_zero_double_counting PASSED [ 60%]
tests/test_budget.py::test_income_records_category_limits_expense_edit_and_all_views PASSED [ 70%]
tests/test_pdf.py::test_monthly_budget_and_trip_pdf_generation PASSED    [ 80%]
tests/test_trips.py::test_public_destination_explorer_and_trip_calculator_api PASSED [ 90%]
tests/test_trips.py::test_trip_over_budget_feasibility_optimizer_confirmation_and_idor PASSED [100%]
============================= 10 passed in 6.01s ==============================
```

| Test Suite | Verified Coverage | Status |
| :--- | :--- | :--- |
| `test_auth.py` | Public homepage/health, registration, login/logout, protected route redirects, 30-min single-use SHA-256 reset tokens, profile & password change | **PASSED** |
| `test_budget.py` | 9 starter categories, private custom category isolation, `NO_BUDGET` state, Oct 31/Nov 01/Feb 29 date boundaries, Worked PKR Verification Example (`PKR 86,000` single-count, `86% NEAR_LIMIT`, `PKR 54,000` savings), `ON DELETE SET NULL`, income records, category limits, and all 14 UI routes | **PASSED** |
| `test_trips.py` | 12 Pakistan destinations, live trip calculator API, `Over Budget` → 1-Click Auto-Optimizer → `Within Budget`, trip confirmation, and cross-user IDOR (`404`) | **PASSED** |
| `test_pdf.py` | ReportLab PDF generation (`application/pdf`, `%PDF-1.`) for both Monthly Budget Statements and Pakistan Trip Reports | **PASSED** |

---

## 7. PythonAnywhere Deployment Guide

Live Instance: **https://testakstudio.pythonanywhere.com/**

1. Clone repository in PythonAnywhere Bash console & install `requirements.txt` inside a Python 3.10+ virtualenv (`smartlife-venv`).
2. Configure **Source code**, **Working directory**, **Virtualenv**, and `/static/` mapping in the **Web** tab.
3. Point the WSGI file to `from wsgi import application` with `FLASK_ENV=production` and a strong `SECRET_KEY`, then click **Reload**.

---

<div align="center">
  <strong>Developed by Muhammad-Ajmal-Khan</strong> • Smart Life Planner
</div>
