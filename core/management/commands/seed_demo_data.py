"""
Management command to seed the database with demo data.
Usage: python manage.py seed_demo_data
"""

from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from decimal import Decimal
import random

from employees.models import Department, Designation, Employee, SalaryStructure, UserProfile


DEMO_EMPLOYEES = [
    ("EMP001", "Sarah", "Johnson", "sarah.johnson@company.local", "+1-555-0101", "Teaching", "Head Teacher", "2018-03-15", 5500, 800, 400),
    ("EMP002", "Michael", "Williams", "m.williams@company.local", "+1-555-0102", "Teaching", "Senior Teacher", "2019-07-01", 4800, 600, 350),
    ("EMP003", "Emily", "Brown", "e.brown@company.local", "+1-555-0103", "Teaching", "Teacher", "2020-01-10", 4200, 500, 300),
    ("EMP004", "David", "Jones", "d.jones@company.local", "+1-555-0104", "Administration", "Operations Manager", "2017-06-20", 5000, 700, 380),
    ("EMP005", "Jennifer", "Davis", "j.davis@company.local", "+1-555-0105", "Administration", "Executive Assistant", "2021-02-14", 3500, 400, 250),
    ("EMP006", "Robert", "Miller", "r.miller@company.local", "+1-555-0106", "Finance", "Accountant", "2019-09-05", 4500, 550, 320),
    ("EMP007", "Lisa", "Wilson", "l.wilson@company.local", "+1-555-0107", "Teaching", "Science Teacher", "2018-08-22", 4600, 580, 340),
    ("EMP008", "James", "Moore", "j.moore@company.local", "+1-555-0108", "IT", "IT Technician", "2020-05-18", 4000, 450, 280),
    ("EMP009", "Amanda", "Taylor", "a.taylor@company.local", "+1-555-0109", "Library", "Librarian", "2016-11-30", 3800, 420, 260),
    ("EMP010", "Daniel", "Anderson", "d.anderson@company.local", "+1-555-0110", "Sports", "Program Coordinator", "2021-08-01", 4100, 480, 290),
    ("EMP011", "Jessica", "Thomas", "j.thomas@company.local", "+1-555-0111", "Teaching", "Math Teacher", "2019-01-07", 4400, 520, 310),
    ("EMP012", "Christopher", "Jackson", "c.jackson@company.local", "+1-555-0112", "Support Staff", "Facilities Assistant", "2015-04-12", 2800, 300, 180),
]


class Command(BaseCommand):
    help = 'Seed the database with demo employees, users, and sample data.'

    def handle(self, *args, **kwargs):
        self.stdout.write('Seeding demo data...')

        # Create admin user
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser('admin', 'admin@company.local', 'admin123')
            self.stdout.write(self.style.SUCCESS('  ✓ Created superuser: admin / admin123'))
        else:
            self.stdout.write('  – Superuser "admin" already exists.')

        # Create a regular staff user
        if not User.objects.filter(username='payroll_staff').exists():
            User.objects.create_user(
                'payroll_staff', 'payroll@company.local', 'staff123', is_staff=True
            )
            self.stdout.write(self.style.SUCCESS('  ✓ Created staff user: payroll_staff / staff123'))

        # Create admin user (not superuser)
        if not User.objects.filter(username='company_admin').exists():
            User.objects.create_user(
                'company_admin', 'admin@company.local', 'admin123', is_staff=True
            )
            self.stdout.write(self.style.SUCCESS('  ✓ Created admin user: company_admin / admin123'))

        # Create user profiles
        admin_user = User.objects.filter(username='admin').first()
        if admin_user:
            profile, created = UserProfile.objects.get_or_create(
                user=admin_user,
                defaults={'role': 'Super Admin'}
            )
            if not created:
                profile.role = 'Super Admin'
                profile.save()
            self.stdout.write(self.style.SUCCESS('  ✓ Ensured Super Admin profile for admin'))

        staff_user = User.objects.filter(username='payroll_staff').first()
        if staff_user:
            profile, created = UserProfile.objects.get_or_create(
                user=staff_user,
                defaults={'role': 'Payroll Staff'}
            )
            if not created:
                profile.role = 'Payroll Staff'
                profile.save()
            self.stdout.write(self.style.SUCCESS('  ✓ Ensured Payroll Staff profile for payroll_staff'))

        admin_user_regular = User.objects.filter(username='company_admin').first()
        if admin_user_regular:
            profile, created = UserProfile.objects.get_or_create(
                user=admin_user_regular,
                defaults={'role': 'Admin'}
            )
            if not created:
                profile.role = 'Admin'
                profile.save()
            self.stdout.write(self.style.SUCCESS('  ✓ Ensured Admin profile for company_admin'))

        # Create employees
        created = 0
        for code, fn, ln, email, phone, dept, desig, join, basic, allow, deduct in DEMO_EMPLOYEES:
            department, _ = Department.objects.get_or_create(name=dept)
            designation, _ = Designation.objects.get_or_create(name=desig)
            emp, new = Employee.objects.get_or_create(
                employee_code=code,
                defaults=dict(
                    first_name=fn, last_name=ln, email=email, phone=phone,
                    department=department, designation=designation, joining_date=join,
                    employment_status='Active', payment_method='Bank Transfer'
                )
            )
            if new:
                SalaryStructure.objects.create(
                    employee=emp,
                    basic_salary=Decimal(basic),
                    allowance=Decimal(allow),
                    default_deduction=Decimal(deduct),
                )
                created += 1

        self.stdout.write(self.style.SUCCESS(f'  ✓ Created {created} employees with salary structures.'))
        self.stdout.write(self.style.SUCCESS('\nDemo data seeded successfully!'))
        self.stdout.write('\nLogin credentials:')
        self.stdout.write('  Super Admin:    admin / admin123')
        self.stdout.write('  Admin:          company_admin / admin123')
        self.stdout.write('  Payroll Staff:  payroll_staff / staff123')
