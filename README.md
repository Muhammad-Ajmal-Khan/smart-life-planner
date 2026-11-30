<p align="center"><img src="assets/banner.svg" alt="banner" width="100%"></p>

> **Live Application:** **[https://testakstudio.pythonanywhere.com/](https://testakstudio.pythonanywhere.com/)**  
> **Author:** **Muhammad-Ajmal-Khan** | **GitHub:** [Muhammad-Ajmal-Khan](https://github.com/Muhammad-Ajmal-Khan)

---

## 1. Project Overview

**Smart Life Planner** is an independent, full-stack Python **Flask** + **SQLite** + **ReportLab** web application built for everyday users in Pakistan using **PKR (Pakistani Rupee)** as the native currency. It unifies personal monthly budgeting with dynamic Pakistan trip planning through a single-source ledger that prevents double-counting.

| Module / Task | Core Files | Topic |
| :--- | :--- | :--- |
| **Module A: Pakistan Trip Planner** | `app/blueprints/trips.py`, `app/services/trip_service.py`, `app/models/trip.py` | 12 Pakistan destinations, 5-category cost estimator, tier/transport comparator, 1-Click Auto-Optimizer & feasibility |
| **Module B: Monthly Budget Manager** | `app/blueprints/budget.py`, `app/services/budget_service.py`, `app/models/budget.py` | Monthly PKR budget & income, 9 starter + custom categories, category limits, 4-state alert machine, insights |
| **Module C: Auth, Security & PDF Engine** | `app/blueprints/auth.py`, `app/services/auth_service.py`, `app/services/pdf_service.py` | `HttpOnly` sessions, 30-min SHA-256 reset tokens, IDOR defense, ReportLab PDF statements |

<p align="center"><img src="assets/overview.svg" alt="Project Overview" width="100%"></p>

---

## 2. Folder Structure

```text
smart-life-planner/
├── assets/
│   ├── banner.svg                 # Animated SVG project banner with code preview
│   ├── overview.svg               # Module overview cards
│   ├── trip_planner_flow.svg      # Module A flowchart
│   ├── budget_manager_flow.svg    # Module B flowchart
│   └── uml_diagram.svg            # 9-table ER & class model diagram
├── app/
│   ├── __init__.py                # Flask Application Factory, Jinja2 filters & DB seeding
│   ├── config.py                  # Development, Testing & Production configs
│   ├── extensions.py              # SQLAlchemy, SQLite PRAGMA foreign_keys=ON & Decimal PKR helpers
│   ├── models/
│   │   ├── user.py                # User & PasswordResetToken
│   │   ├── budget.py              # Budget, IncomeRecord, Category, CategoryBudgetLimit, Expense
│   │   └── trip.py                # Destination, Trip, TripBudgetItem
│   ├── services/
│   │   ├── seed_service.py        # Seeds 9 Pakistan categories & 12 Pakistan destinations
│   │   ├── auth_service.py        # Hashing, sessions, SHA-256 tokens, profile updates
│   │   ├── budget_service.py      # Decimal aggregations, 4-state alert engine, insights
│   │   ├── trip_service.py        # Cost calculator, comparator, 1-Click optimizer, feasibility
│   │   └── pdf_service.py         # ReportLab Monthly & Trip PDF generators
│   ├── blueprints/                # main.py, auth.py, budget.py, trips.py, api.py
│   ├── templates/                 # 20 responsive HTML5 / Jinja2 templates
│   └── static/
│       ├── css/main.css           # Minimalist Emerald (#14532D) responsive design system
│       └── js/app.js              # Client-local dates, live calculators, SVG donut, modals
├── tests/
│   ├── conftest.py                # Isolated in-memory SQLite fixtures
│   ├── test_auth.py               # Auth, reset token & profile tests
│   ├── test_budget.py             # Budget math, Worked PKR Example & zero double-counting tests
│   ├── test_trips.py              # Destination explorer, optimizer & IDOR tests
│   └── test_pdf.py                # ReportLab PDF generation tests
├── run.py                         # Local development server entry point
├── wsgi.py                        # PythonAnywhere WSGI entry point
├── requirements.txt               # Pinned dependencies
├── .env.example                   # Environment variable template
├── .gitignore                     # Excludes .env, *.db, .packages/, caches & reference_docs/
└── README.md
```

---

## 3. Module Breakdown

### Module A: Pakistan Trip Planner

#### Summary
Provides a public and authenticated **Pakistan Destination Explorer** (`12` curated destinations across Gilgit-Baltistan, KP, AJK, Punjab, Sindh, and Balochistan), a live trip cost calculator, a **5-category atomic cost estimator** (`Transport`, `Accommodation`, `Food`, `Activities`, `Other`), a travel tier & transport comparator, a **1-Click Budget Optimizer**, and downloadable **ReportLab Trip PDF** reports.

#### Rules & Requirements
- `travelers >= 1`, `budget_cap > 0`, `alert_threshold_percent` in `1..100`, and `end_date >= start_date`.
- Pre-trip estimates are stored in `trip_budget_items` and **never** affect monthly household spending.
- Actual trip payments are stored once in `expenses` with `trip_id` linked (**Zero Double-Counting**).
- Feasibility evaluates `Estimated Trip Cost <= budget_cap` (`Within Budget` vs. `Over Budget`).

#### Program Flow
<p align="center"><img src="assets/trip_planner_flow.svg" alt="Pakistan Trip Planner Flow" width="100%"></p>

#### Code Methods Description
| Method / Function | Purpose |
| :--- | :--- |
| `calculate_destination_estimate()` | Computes 5-category PKR breakdown from destination benchmarks, days, travelers, style & transport |
| `compare_travel_options_for_trip()` | Compares Economy/Standard/Comfort & Bus/Car/Air packages against `trip.budget_cap` |
| `upsert_trip_budget_items()` | Atomically saves all 5 travel cost estimates inside a single database transaction |
| `optimize_trip_budget_to_cap()` | Scales/rebalances 5 travel categories to fit within `96%` of `budget_cap` (4% emergency buffer) |
| `compute_trip_summary()` | Reconciles pre-trip estimates with single-source `expenses.trip_id` actuals |

#### Input Validation & Expected Results
- Rejects negative/zero `budget_cap`, invalid date ranges (`end_date < start_date`), and `travelers < 1` with clear HTTP 400 error banners.
- Produces exact PKR variance, `Within Budget` / `Over Budget` status, visual comparison bars, and a downloadable PDF report.

---

### Module B: Monthly Budget Manager

#### Summary
Provides a protected personal financial workspace with monthly PKR budget caps, base + itemized monthly income records, **9 Pakistan-household starter categories** (*Food, Groceries, Home Rent, Bills, Medical, Transport, Education, Shopping, Other*) plus private custom categories, per-category monthly limits, and **ReportLab Monthly Financial Statement PDFs**.

#### Rules & Requirements
- One unique budget per `(user_id, year, month)` with exact `NUMERIC(12, 2)` / `Decimal` arithmetic.
- Half-open month window `[YYYY-MM-01, next_month_01)` prevents 30/31-day and leap-year February bugs.
- 4-State Alert Machine: `NO_BUDGET` → `NORMAL` → `NEAR_LIMIT` (Amber at user-set %) → `OVER_BUDGET` (Red > 100%).
- Deleting a trip triggers `ON DELETE SET NULL` on `expenses.trip_id`, preserving historical monthly totals.

#### Program Flow
<p align="center"><img src="assets/budget_manager_flow.svg" alt="Monthly Budget Manager Flow" width="100%"></p>

#### Code Methods Description
| Method / Function | Purpose |
| :--- | :--- |
| `get_month_window()` | Computes half-open `[start_date, next_month_start)` range for exact monthly SQL queries |
| `upsert_monthly_budget()` | Creates/updates monthly PKR cap, optional income, and custom `alert_threshold_percent` |
| `create_custom_category()` | Creates private user-scoped category with case-insensitive duplicate protection (`409`) |
| `create_expense()` / `update_expense()` | Validates positive amount, category/trip ownership (IDOR defense), and client-local date |
| `compute_monthly_summary()` | Dynamically computes total spent, routine vs. trip spend, net savings, alerts & insights |

#### Input Validation & Expected Results
- Rejects `amount <= 0`, invalid `YYYY-MM-DD` dates, and cross-user `category_id` / `trip_id` references.
- Computes real-time KPIs, SVG Donut Chart proportions, category limit warnings, and downloadable PDF statements.

---

### Module C: Authentication, Security & ReportLab PDF Engine

#### Summary
Handles 3-field registration, login/logout with `HttpOnly` session cookies, 30-minute single-use **SHA-256** password reset tokens, in-app password change, optional lifestyle profile context (`role`, `marital_status`), strict tenant isolation (`404` on unowned records), and server-side **ReportLab** PDF generation.

#### Code Methods Description
| Method / Function | Purpose |
| :--- | :--- |
| `register_user()` / `authenticate_user()` | Validates input, hashes passwords via `werkzeug.security`, normalizes email to lowercase |
| `create_password_reset_token()` / `reset_password_with_token()` | Generates 30-min single-use SHA-256 hashed tokens and invalidates immediately after use |
| `generate_monthly_budget_pdf()` / `generate_trip_report_pdf()` | Builds publication-grade ReportLab A4 PDF documents in memory (`application/pdf`) |

---

## 4. UML Diagram

We chose a **Unified Entity-Relationship & Class Model (`uml_diagram.svg`)** because Smart Life Planner is a database-backed Flask application whose core integrity depends on UUID foreign keys, single-source `expenses.trip_id` linkage, and 9 normalized SQLite tables.

<p align="center"><img src="assets/uml_diagram.svg" alt="UML ER Diagram" width="100%"></p>

---

## 5. Concepts and Techniques Used

- **Modular Flask Application Factory & Blueprints**: Clean separation across `main`, `auth`, `budget`, `trips`, and `api` blueprints.
- **Service-Layer Architecture**: Domain calculations, optimization, and PDF generation isolated in `app/services/`.
- **Exact Fixed-Decimal Monetary Math**: `NUMERIC(12, 2)` and Python `Decimal` (`ROUND_HALF_UP`) for zero floating-point drift.
- **Single-Source Relational Integrity**: SQLite `PRAGMA foreign_keys=ON` with `ON DELETE CASCADE`, `RESTRICT`, and `SET NULL`.
- **Responsive Minimalist UI**: Custom CSS3 design system (`360px` mobile to `1440px` desktop) + Vanilla JS SVG Donut Charts.
- **Automated Regression Testing**: Isolated in-memory SQLite Pytest fixtures covering math, security, and PDFs.

---

## 6. How to Run

### Live Website
- Open directly in your browser: **https://testakstudio.pythonanywhere.com/**

### Local Execution
**Prerequisites:** Python `3.10+`

```bash
# 1. Clone repository
git clone https://github.com/Muhammad-Ajmal-Khan/smart-life-planner.git
cd smart-life-planner

# 2. Create and activate virtual environment
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
source .venv/bin/activate

# 3. Install dependencies and start server
pip install -r requirements.txt
python run.py
```

**Alternative Run Commands:**
```bash
py run.py              # Windows Python Launcher
python3 run.py         # macOS / Linux
pytest -v              # Run automated test suite
```

---

## 7. Sample Execution

### Case 1 (Success — Worked PKR Verification & Zero Double-Counting)
- **Setup:** Monthly Budget = `PKR 100,000.00`, Income = `PKR 140,000.00`, Alert Threshold = `80%`.
- **Routine Expense:** `PKR 55,000.00` (Groceries).
- **Swat Trip Plan:** Cap = `PKR 35,000.00`, 5-category estimates = `PKR 34,000.00` → **`Within Budget` (`+PKR 1,000.00` buffer)**.
- **Actual Trip Expense:** `PKR 31,000.00` linked via `trip_id`.
- **Real Output (`/api/v1/dashboard/summary`):**
  - `total_spent`: `"86000.00"` (`55,000 + 31,000` counted once!)
  - `utilization_percent`: `"86.0"` → **`alert_state`: `"NEAR_LIMIT"`**
  - `remaining_budget`: `"14000.00"` | `net_savings`: `"54000.00"`

### Case 2 (Edge / Failure Cases — Over-Budget Optimizer & IDOR Protection)
- **Over-Budget Trip:** Hunza Comfort Air trip with `PKR 50,000.00` cap → initially **`Over Budget`**. Running `POST /trips/<id>/optimize` scales all 5 categories cleanly to `<= PKR 50,000.00` (**`Within Budget`**).
- **IDOR Attempt:** User B requesting User A's trip (`GET /trips/<id>`) → **`HTTP 404`** (strict tenant isolation).
- **Token Reuse:** Re-submitting an already-used password reset token → **`HTTP 400`** (`"invalid or has expired"`).

---

## 8. Test Cases

Real automated test suite output (`$env:PYTHONPATH=".packages;."; python -m pytest -v` → **`10 passed in 6.01s`**):

### Module A: Pakistan Trip Planner (`tests/test_trips.py` & `tests/test_pdf.py`)
| # | Scenario | Inputs | Expected Result |
| :---: | :--- | :--- | :--- |
| 1 | Public Destination Explorer & Calculator | `GET /destinations`, `GET /api/v1/trip-calculator?destination=hunza-valley&days=5&travelers=2` | HTTP 200, 12 seeded destinations, 5-category PKR JSON breakdown |
| 2 | Over-Budget Feasibility & 1-Click Optimizer | Hunza Comfort Air trip with `budget_cap=50000.00`, then `POST /trips/<id>/optimize` | Transitions from `Over Budget` to `Within Budget` (`estimated_total <= 50000.00`) |
| 3 | Trip Confirmation & Lifecycle Status | `POST /trips/<id>/confirm` with `status="ongoing"` | `is_confirmed=True`, `status="ongoing"` persisted |
| 4 | Cross-User Trip IDOR Defense | User B calls `GET/POST /trips/<user_a_trip_id>` | Returns `HTTP 404` for all unowned trip lookups |
| 5 | Trip Report PDF Generation | `GET /trips/<id>/report.pdf` | HTTP 200, `application/pdf`, valid `%PDF-1.` ReportLab binary |

### Module B: Monthly Budget Manager (`tests/test_budget.py` & `tests/test_pdf.py`)
| # | Scenario | Inputs | Expected Result |
| :---: | :--- | :--- | :--- |
| 6 | 9 Starter & Private Custom Categories | Seeded defaults + User 1 creates `"Hostel Rent"`; User 2 queries/posts | 9 defaults seeded; duplicate returns `409`; User 2 blocked (`400`) |
| 7 | `NO_BUDGET` & Month Boundary Isolation | Expenses on `2026-10-31`, `2026-11-01`, `2024-02-29` before budget setup | Each month isolated cleanly with `alert_state="NO_BUDGET"` |
| 8 | Worked PKR Example & Zero Double-Counting | Budget `100k`, Income `140k`, Routine `55k`, Swat Trip `31k` | `total_spent="86000.00"`, `86.0% NEAR_LIMIT`, `net_savings="54000.00"`, preserved on trip delete |
| 9 | Income Records, Category Limits & Edit | Extra income `45k`, Food limit `10k`, Expense `12.5k` → edited to `8.5k` | Dynamic recalculation + all 14 UI routes return `HTTP 200` |
| 10 | Monthly Financial Report PDF | `GET /reports/monthly/2026/11/pdf` | HTTP 200, `application/pdf`, valid `%PDF-1.` ReportLab binary |

### Module C: Authentication & Security (`tests/test_auth.py`)
| # | Scenario | Inputs | Expected Result |
| :---: | :--- | :--- | :--- |
| 11 | Protected Route & Registration | `GET /dashboard` logged out; `POST /auth/register` (`Ajmal Khan`) | Redirects to `/login`; lowercase email saved; `password_hash` omitted |
| 12 | Single-Use 30-Min Password Reset Token | Reset token consumed once, then reused | First reset succeeds (`200`); second reuse rejected (`400`) |

---

<p align="center">
  <strong>Author:</strong> <a href="https://github.com/Muhammad-Ajmal-Khan">Muhammad-Ajmal-Khan</a> • <strong>Live Demo:</strong> <a href="https://testakstudio.pythonanywhere.com/">testakstudio.pythonanywhere.com</a>
</p>
