from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from decimal import Decimal, InvalidOperation

from .models import Department, Designation, Employee, SalaryStructure, UserProfile
from payroll.models import PayrollRecord


def is_super_admin(user):
    try:
        return user.userprofile.role == 'Super Admin'
    except UserProfile.DoesNotExist:
        return user.is_superuser


def is_admin(user):
    try:
        return user.userprofile.role in ['Super Admin', 'Admin']
    except UserProfile.DoesNotExist:
        return user.is_superuser


def is_payroll_staff(user):
    try:
        return user.userprofile.role == 'Payroll Staff'
    except UserProfile.DoesNotExist:
        return False


def can_manage_employees(user):
    return is_admin(user)


def can_manage_salary_structures(user):
    return is_admin(user) or is_payroll_staff(user)


def can_view_payroll(user):
    return is_admin(user) or is_payroll_staff(user)


def can_finalize_payroll(user):
    return is_admin(user)


def can_delete_finalized_payroll(user):
    return is_admin(user)


@login_required
def employee_list(request):
    """Paginated, searchable list of all employees."""
    query = request.GET.get('q', '')
    status_filter = request.GET.get('status', '')
    dept_filter = request.GET.get('department', '')

    employees = Employee.objects.select_related('department', 'designation', 'salary_structure').all()

    if query:
        employees = employees.filter(
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query) |
            Q(employee_code__icontains=query) |
            Q(email__icontains=query) |
            Q(designation__name__icontains=query)
        )

    if status_filter:
        employees = employees.filter(employment_status=status_filter)

    if dept_filter:
        employees = employees.filter(department_id=dept_filter)

    paginator = Paginator(employees, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    departments = Department.objects.all()

    context = {
        'page_obj': page_obj,
        'query': query,
        'status_filter': status_filter,
        'dept_filter': dept_filter,
        'departments': departments,
        'total_count': employees.count(),
    }
    return render(request, 'employees/employee_list.html', context)


@login_required
def employee_detail(request, pk):
    """Show employee profile with salary structure and payroll history."""
    employee = get_object_or_404(Employee.objects.select_related('department', 'designation'), pk=pk)
    salary_structure = getattr(employee, 'salary_structure', None)
    payroll_history = PayrollRecord.objects.filter(
        employee=employee
    ).select_related('payroll_run').order_by('-payroll_run__year', '-payroll_run__month')[:12]

    context = {
        'employee': employee,
        'salary_structure': salary_structure,
        'payroll_history': payroll_history,
    }
    return render(request, 'employees/employee_detail.html', context)


@login_required
@user_passes_test(can_manage_employees)
def employee_create(request):
    """Create a new employee record."""
    departments = Department.objects.all()
    designations = Designation.objects.all()

    if request.method == 'POST':
        department_id = request.POST.get('department', '').strip()
        designation_id = request.POST.get('designation', '').strip()

        # Collect form data
        data = {
            'employee_code': request.POST.get('employee_code', '').strip(),
            'first_name': request.POST.get('first_name', '').strip(),
            'last_name': request.POST.get('last_name', '').strip(),
            'email': request.POST.get('email', '').strip(),
            'phone': request.POST.get('phone', '').strip(),
            'department': department_id,
            'designation': designation_id,
            'joining_date': request.POST.get('joining_date', ''),
            'employment_status': request.POST.get('employment_status', 'Active'),
            'employment_type': request.POST.get('employment_type', 'Permanent'),
            'payment_method': request.POST.get('payment_method', 'Bank Transfer'),
        }

        department = Department.objects.filter(pk=department_id).first()
        designation = Designation.objects.filter(pk=designation_id).first()

        # Basic validation
        if not all([data['employee_code'], data['first_name'], data['last_name'],
                    data['email'], data['joining_date'], department, designation]):
            messages.error(request, 'Please fill in all required fields.')
            return render(request, 'employees/employee_form.html', {
                'action': 'Create', 'form_data': data,
                'departments': departments,
                'status_choices': Employee.EMPLOYMENT_STATUS_CHOICES,
                'employment_types': Employee.EMPLOYMENT_TYPE_CHOICES,
                'payment_choices': Employee.PAYMENT_METHOD_CHOICES,
                'designations': designations,
            })

        if Employee.objects.filter(employee_code=data['employee_code']).exists():
            messages.error(request, f"Employee code '{data['employee_code']}' already exists.")
            return render(request, 'employees/employee_form.html', {
                'action': 'Create', 'form_data': data,
                'departments': departments,
                'status_choices': Employee.EMPLOYMENT_STATUS_CHOICES,
                'employment_types': Employee.EMPLOYMENT_TYPE_CHOICES,
                'payment_choices': Employee.PAYMENT_METHOD_CHOICES,
                'designations': designations,
            })

        try:
            data['department'] = department
            data['designation'] = designation
            employee = Employee.objects.create(**data)
            messages.success(request, f'Employee {employee.full_name} created successfully.')
            return redirect('employee_detail', pk=employee.pk)
        except Exception as e:
            messages.error(request, f'Error creating employee: {e}')

    return render(request, 'employees/employee_form.html', {
        'action': 'Create',
        'form_data': {
            'employee_code': '',
            'first_name': '',
            'last_name': '',
            'email': '',
            'phone': '',
            'department': '',
            'designation': '',
            'joining_date': '',
            'employment_status': 'Active',
            'employment_type': 'Permanent',
            'payment_method': 'Bank Transfer',
        },
        'departments': departments,
        'status_choices': Employee.EMPLOYMENT_STATUS_CHOICES,
        'employment_types': Employee.EMPLOYMENT_TYPE_CHOICES,
        'payment_choices': Employee.PAYMENT_METHOD_CHOICES,
        'designations': designations,
    })


@login_required
@user_passes_test(can_manage_employees)
def employee_edit(request, pk):
    """Edit an existing employee record."""
    employee = get_object_or_404(Employee.objects.select_related('department', 'designation'), pk=pk)
    departments = Department.objects.all()
    designations = Designation.objects.all()

    if request.method == 'POST':
        department_id = request.POST.get('department', '').strip()
        designation_id = request.POST.get('designation', '').strip()

        employee.first_name = request.POST.get('first_name', '').strip()
        employee.last_name = request.POST.get('last_name', '').strip()
        employee.email = request.POST.get('email', '').strip()
        employee.phone = request.POST.get('phone', '').strip()
        employee.joining_date = request.POST.get('joining_date', '')
        employee.employment_status = request.POST.get('employment_status', 'Active')
        employee.employment_type = request.POST.get('employment_type', 'Permanent')
        employee.payment_method = request.POST.get('payment_method', 'Bank Transfer')

        department = Department.objects.filter(pk=department_id).first()
        designation = Designation.objects.filter(pk=designation_id).first()
        if not department or not designation:
            messages.error(request, 'Please select a valid department and designation.')
            return render(request, 'employees/employee_form.html', {
                'action': 'Edit',
                'employee': employee,
                'form_data': {
                    'employee_code': employee.employee_code,
                    'first_name': employee.first_name,
                    'last_name': employee.last_name,
                    'email': employee.email,
                    'phone': employee.phone or '',
                    'department': department_id,
                    'designation': designation_id,
                    'joining_date': employee.joining_date,
                    'employment_status': employee.employment_status,
                    'employment_type': employee.employment_type,
                    'payment_method': employee.payment_method,
                },
                'departments': departments,
                'status_choices': Employee.EMPLOYMENT_STATUS_CHOICES,
                'employment_types': Employee.EMPLOYMENT_TYPE_CHOICES,
                'payment_choices': Employee.PAYMENT_METHOD_CHOICES,
                'designations': designations,
            })

        employee.department = department
        employee.designation = designation

        try:
            employee.save()
            messages.success(request, f'Employee {employee.full_name} updated successfully.')
            return redirect('employee_detail', pk=employee.pk)
        except Exception as e:
            messages.error(request, f'Error updating employee: {e}')

    context = {
        'action': 'Edit',
        'employee': employee,
        'form_data': {
            'employee_code': employee.employee_code,
            'first_name': employee.first_name,
            'last_name': employee.last_name,
            'email': employee.email,
            'phone': employee.phone or '',
            'department': str(employee.department_id or ''),
            'designation': str(employee.designation_id or ''),
            'joining_date': employee.joining_date.strftime('%Y-%m-%d') if employee.joining_date else '',
            'employment_status': employee.employment_status,
            'employment_type': employee.employment_type,
            'payment_method': employee.payment_method,
        },
        'departments': departments,
        'status_choices': Employee.EMPLOYMENT_STATUS_CHOICES,
        'employment_types': Employee.EMPLOYMENT_TYPE_CHOICES,
        'payment_choices': Employee.PAYMENT_METHOD_CHOICES,
        'designations': designations,
    }
    return render(request, 'employees/employee_form.html', context)


@login_required
@user_passes_test(can_manage_salary_structures)
def salary_structure_create_or_edit(request, pk):
    """Create or update salary structure for an employee."""
    employee = get_object_or_404(Employee, pk=pk)
    salary_structure = getattr(employee, 'salary_structure', None)
    is_edit = salary_structure is not None

    if request.method == 'POST':
        try:
            basic_salary = Decimal(request.POST.get('basic_salary', 0))
            allowance = Decimal(request.POST.get('allowance', 0))
            default_deduction = Decimal(request.POST.get('default_deduction', 0))
        except (InvalidOperation, TypeError):
            messages.error(request, 'Invalid salary values.')
            return redirect('salary_structure_edit', pk=pk)

        if salary_structure:
            salary_structure.basic_salary = basic_salary
            salary_structure.allowance = allowance
            salary_structure.default_deduction = default_deduction
            salary_structure.save()
        else:
            salary_structure = SalaryStructure.objects.create(
                employee=employee,
                basic_salary=basic_salary,
                allowance=allowance,
                default_deduction=default_deduction,
            )

        messages.success(request, f'Salary structure for {employee.full_name} saved.')
        return redirect('employee_detail', pk=employee.pk)

    context = {
        'employee': employee,
        'salary_structure': salary_structure,
        'is_edit': is_edit,
    }
    return render(request, 'employees/salary_structure_form.html', context)


@login_required
def salary_structure_list(request):
    """Show all employees with their salary structures."""
    employees = Employee.objects.select_related('department', 'designation', 'salary_structure').filter(
        employment_status='Active'
    ).order_by('employee_code')

    context = {'employees': employees}
    return render(request, 'employees/salary_structure_list.html', context)
