#!/bin/bash
# =============================================================================
# School Payroll – Quick Setup Script
# =============================================================================
# Run this after cloning: bash setup.sh
# =============================================================================

set -e

echo ""
echo "========================================"
echo "  Company Payroll Management System"
echo "  Setup Script"
echo "========================================"
echo ""

# 1. Create virtual environment
if [ ! -d "venv" ]; then
  echo "Creating virtual environment..."
  python3 -m venv venv
fi

source venv/bin/activate
echo "✓ Virtual environment activated"

# 2. Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt -q
echo "✓ Dependencies installed"

# 3. Create .env from example if not present
if [ ! -f ".env" ]; then
  cp .env.example .env
  echo "✓ Created .env file (update SECRET_KEY for production!)"
fi

# 4. Run migrations
echo "Running database migrations..."
python manage.py migrate
echo "✓ Database migrated"

# 5. Seed demo data
echo "Seeding demo data..."
python manage.py seed_demo_data

# 6. Collect static files
echo "Collecting static files..."
python manage.py collectstatic --noinput -v 0
echo "✓ Static files collected"

echo ""
echo "========================================"
echo "  Setup Complete!"
echo "========================================"
echo ""
echo "Run the development server:"
echo "  source venv/bin/activate"
echo "  python manage.py runserver"
echo ""
echo "Then open: http://127.0.0.1:8000"
echo ""
echo "Login credentials:"
echo "  Admin:         admin / admin123"
echo "  Payroll Staff: payroll_staff / staff123"
echo ""
