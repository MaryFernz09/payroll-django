# Company Payroll Management System

A clean, production-structured Django MVP for company payroll management.

## Features

- **Employee Management** – Create, edit, and track employee records
- **Salary Structures** – Define basic salary, allowances, and deductions per employee
- **Payroll Generation** – One-click payroll run for any month/year
- **Payment Tracking** – Mark salaries as paid, add remarks and payment dates
- **Salary Slips** – Printable salary slips for each employee
- **Dashboard** – At-a-glance summary of payroll status
- **User Management** – Admin creates users and resets passwords
- **Django Admin** – Full admin panel for all models

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Django 4.2 |
| Frontend | Bootstrap 5 + Django Templates |
| Database | SQLite (dev) / PostgreSQL (prod) |
| Server | Gunicorn |
| Auth | Django built-in |

## Quick Start

```bash
# Clone the repo
git clone <repo-url>
cd company_payroll

# Run setup script (creates venv, migrates, seeds data)
bash setup.sh

# Start development server
source venv/bin/activate
python manage.py runserver
```

Open **http://127.0.0.1:8000**

**Login credentials (demo):**
| User | Password | Role |
|---|---|---|
| `admin` | `admin123` | Super Admin |
| `payroll_staff` | `staff123` | Payroll Admin |

## Manual Setup

```bash
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env            # Edit SECRET_KEY etc.

python manage.py migrate
python manage.py seed_demo_data
python manage.py runserver
```

## PostgreSQL Setup

Edit `.env`:
```
USE_POSTGRES=True
DB_NAME=company_payroll
DB_USER=postgres
DB_PASSWORD=yourpassword
DB_HOST=localhost
DB_PORT=5432
```

## Production (Gunicorn)

```bash
python manage.py collectstatic
gunicorn -c gunicorn.conf.py company_payroll.wsgi:application
```

## Project Structure

```
school_payroll/
├── school_payroll/       # Project config
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── core/                 # Dashboard, user management
│   ├── views.py
│   ├── urls.py
│   └── management/commands/seed_demo_data.py
├── employees/            # Employee & salary structure
│   ├── models.py
│   ├── views.py
│   └── urls.py
├── payroll/              # Payroll runs & records
│   ├── models.py
│   ├── views.py
│   └── urls.py
├── templates/            # All Django templates
│   ├── base.html         # Sidebar layout
│   ├── core/
│   ├── employees/
│   ├── payroll/
│   └── registration/
├── requirements.txt
├── setup.sh
└── gunicorn.conf.py
```

## Business Rules

- Only **one payroll run** per month/year (enforced at DB and view level)
- Only **active employees** with salary structures appear in payroll runs
- **Net salary** = Basic + Allowance − Deduction
- **Gross salary** is auto-calculated on SalaryStructure save
- Finalized payroll runs are **locked** (no edits)

## User Roles

| Role | Can Do |
|---|---|
| Regular User | View employees, view payroll, change own password |
| Staff/Admin | All of the above + create employees, generate payroll, mark paid, manage users |
| Superuser | All of the above + Django admin panel |
