import calendar
from datetime import date
from decimal import Decimal, InvalidOperation

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.db.models import Sum
from django.utils import timezone

from employees.models import Employee, UserProfile
from .models import PayrollRun, PayrollRecord, MONTH_CHOICES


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
    return is_admin(user) or is_payroll_staff(user)


def can_delete_finalized_payroll(user):
    return is_admin(user)


# ─── Payroll Run Views ────────────────────────────────────────────────────────

@login_required
@user_passes_test(can_view_payroll)
def payroll_run_list(request):
    """List all payroll runs with summary stats."""
    runs = PayrollRun.objects.prefetch_related('records').filter(deleted_at__isnull=True)

    # Annotate each run with totals for display
    run_data = []
    for run in runs:
        run_data.append({
            'run': run,
            'total': run.total_net_salary(),
            'paid': run.paid_count(),
            'pending': run.pending_count(),
            'total_count': run.total_count(),
        })

    context = {'run_data': run_data}
    return render(request, 'payroll/payroll_run_list.html', context)


@login_required
@user_passes_test(can_view_payroll)
def generate_payroll(request):
    """Generate a new payroll run for a given month/year."""
    now = timezone.now()

    if request.method == 'POST':
        month = int(request.POST.get('month', now.month))
        year = int(request.POST.get('year', now.year))

        # Enforce one payroll run per month/year
        if PayrollRun.objects.filter(month=month, year=year).exists():
            messages.error(
                request,
                f'A payroll run for {calendar.month_name[month]} {year} already exists.'
            )
            return redirect('payroll_run_list')

        # Fetch all active employees who have salary structures
        active_employees = Employee.objects.filter(
            employment_status='Active'
        ).select_related('salary_structure')

        employees_with_salary = [e for e in active_employees if hasattr(e, 'salary_structure')]

        if not employees_with_salary:
            messages.warning(request, 'No active employees with salary structures found.')
            return redirect('payroll_run_list')

        # Create the PayrollRun
        run = PayrollRun.objects.create(
            month=month,
            year=year,
            generated_by=request.user,
        )

        # Create PayrollRecord for each eligible employee
        records = []
        for emp in employees_with_salary:
            ss = emp.salary_structure
            records.append(PayrollRecord(
                payroll_run=run,
                employee=emp,
                basic_salary=ss.basic_salary,
                allowance=ss.allowance,
                deduction=ss.default_deduction,
                payment_method=emp.payment_method,
            ))

        PayrollRecord.objects.bulk_create(records)

        # Recalculate net salary (bulk_create skips save() signal)
        for record in PayrollRecord.objects.filter(payroll_run=run):
            record.net_salary = record.basic_salary + record.allowance - record.deduction
            record.save(update_fields=['net_salary'])

        messages.success(
            request,
            f'Payroll for {calendar.month_name[month]} {year} generated with '
            f'{len(employees_with_salary)} employee(s).'
        )
        return redirect('payroll_record_list', run_pk=run.pk)

    # Build year range for dropdown (5 years back, 1 ahead)
    years = list(range(now.year - 4, now.year + 2))

    context = {
        'months': MONTH_CHOICES,
        'years': years,
        'current_month': now.month,
        'current_year': now.year,
    }
    return render(request, 'payroll/generate_payroll.html', context)


@login_required
@user_passes_test(can_finalize_payroll)
def payroll_finalize(request, run_pk):
    """Finalize a payroll run (makes it read-only)."""
    run = get_object_or_404(PayrollRun, pk=run_pk)

    if run.status == 'Finalized':
        messages.info(request, 'This payroll run is already finalized.')
    else:
        # Check if all records are paid
        unpaid_count = run.records.filter(payment_status='Pending').count()
        if unpaid_count > 0:
            messages.error(request, f'Cannot finalize payroll. {unpaid_count} employee(s) have not been marked as paid.')
            return redirect('payroll_record_list', run_pk=run.pk)
        
        run.status = 'Finalized'
        run.save()
        messages.success(request, f'{run.period_label} payroll has been finalized.')

    return redirect('payroll_record_list', run_pk=run.pk)


# ─── Payroll Record Views ─────────────────────────────────────────────────────

@login_required
@user_passes_test(can_view_payroll)
def payroll_record_list(request, run_pk):
    """Show all payroll records for a specific payroll run."""
    run = get_object_or_404(PayrollRun, pk=run_pk)
    records = run.records.select_related('employee').all()

    # Filter by payment status
    status_filter = request.GET.get('status', '')
    if status_filter:
        records = records.filter(payment_status=status_filter)

    # Search by employee name
    query = request.GET.get('q', '')
    if query:
        records = records.filter(
            employee__first_name__icontains=query
        ) | records.filter(
            employee__last_name__icontains=query
        ) | records.filter(
            employee__employee_code__icontains=query
        )

    # Summary totals
    all_records = run.records.all()
    total_net = all_records.aggregate(t=Sum('net_salary'))['t'] or 0
    total_basic = all_records.aggregate(t=Sum('basic_salary'))['t'] or 0
    total_allowance = all_records.aggregate(t=Sum('allowance'))['t'] or 0
    total_deduction = all_records.aggregate(t=Sum('deduction'))['t'] or 0

    context = {
        'run': run,
        'records': records,
        'query': query,
        'status_filter': status_filter,
        'total_net': total_net,
        'total_basic': total_basic,
        'total_allowance': total_allowance,
        'total_deduction': total_deduction,
        'paid_count': run.paid_count(),
        'pending_count': run.pending_count(),
        'can_finalize_payroll': can_finalize_payroll(request.user),
        'can_delete_finalized_payroll': can_delete_finalized_payroll(request.user),
    }
    return render(request, 'payroll/payroll_record_list.html', context)


@login_required
@user_passes_test(can_view_payroll)
def payroll_record_edit(request, pk):
    """Edit deduction, remarks, and mark as paid for a single payroll record."""
    record = get_object_or_404(PayrollRecord, pk=pk)

    if record.payroll_run.status == 'Finalized':
        messages.error(request, 'Cannot edit records in a finalized payroll run.')
        return redirect('payroll_record_list', run_pk=record.payroll_run.pk)

    if request.method == 'POST':
        try:
            record.deduction = Decimal(request.POST.get('deduction', record.deduction))
        except (InvalidOperation, TypeError):
            messages.error(request, 'Invalid deduction value.')
            return redirect('payroll_record_edit', pk=pk)

        record.remarks = request.POST.get('remarks', '').strip()
        payment_status = request.POST.get('payment_status', record.payment_status)
        record.payment_status = payment_status

        if payment_status == 'Paid':
            payment_date_str = request.POST.get('payment_date', '')
            record.payment_date = payment_date_str if payment_date_str else date.today()
            record.payment_method = request.POST.get('payment_method', record.payment_method)

        record.save()
        messages.success(request, f'Record for {record.employee.full_name} updated.')
        return redirect('payroll_record_list', run_pk=record.payroll_run.pk)

    context = {
        'record': record,
        'payment_methods': ['Cash', 'Bank Transfer', 'Other'],
        'today': date.today().isoformat(),
    }
    return render(request, 'payroll/payroll_record_edit.html', context)


@login_required
@user_passes_test(can_view_payroll)
def mark_paid_bulk(request, run_pk):
    """Mark all pending records in a payroll run as paid."""
    run = get_object_or_404(PayrollRun, pk=run_pk)

    if run.status == 'Finalized':
        messages.error(request, 'Cannot edit a finalized payroll run.')
        return redirect('payroll_record_list', run_pk=run_pk)

    updated = run.records.filter(payment_status='Pending').update(
        payment_status='Paid',
        payment_date=date.today()
    )
    messages.success(request, f'{updated} record(s) marked as Paid.')
    return redirect('payroll_record_list', run_pk=run_pk)


@login_required
@user_passes_test(can_view_payroll)
def payroll_record_detail(request, pk):
    """Show salary breakdown detail for a single payroll record."""
    record = get_object_or_404(
        PayrollRecord.objects.select_related('employee', 'payroll_run'), pk=pk
    )
    context = {'record': record}
    return render(request, 'payroll/payroll_record_detail.html', context)


@login_required
@user_passes_test(can_delete_finalized_payroll)
def payroll_delete(request, run_pk):
    """Delete a finalized payroll run with reason."""
    run = get_object_or_404(PayrollRun, pk=run_pk)

    if request.method == 'POST':
        reason = request.POST.get('deletion_reason', '').strip()
        if not reason:
            messages.error(request, 'Please provide a reason for deletion.')
            return redirect('payroll_record_list', run_pk=run.pk)
        
        if run.status != 'Finalized':
            messages.error(request, 'Only finalized payroll runs can be deleted.')
            return redirect('payroll_record_list', run_pk=run.pk)
        
        run.deleted_at = timezone.now()
        run.deleted_by = request.user
        run.deletion_reason = reason
        run.save()
        
        messages.success(request, f'Payroll run {run.period_label} has been deleted.')
        return redirect('payroll_run_list')
    
    # For GET, show confirmation form
    context = {'run': run}
    return render(request, 'payroll/payroll_delete.html', context)


@login_required
def salary_slip(request, pk):
    """Printable salary slip for a payroll record."""
    record = get_object_or_404(
        PayrollRecord.objects.select_related('employee', 'payroll_run'), pk=pk
    )
    from django.conf import settings
    context = {
        'record': record,
        'company_name': getattr(settings, 'COMPANY_NAME', 'Greenwood Academy'),
    }
    return render(request, 'payroll/salary_slip.html', context)
