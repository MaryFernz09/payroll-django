from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.contrib import messages
from django.db.models import Sum, Count
from django.utils import timezone

from employees.models import Employee, UserProfile
from payroll.models import PayrollRun, PayrollRecord


def is_admin(user):
    try:
        return user.userprofile.role in ['Super Admin', 'Admin']
    except UserProfile.DoesNotExist:
        return user.is_superuser


@login_required
def dashboard(request):
    """Main dashboard showing summary cards and recent payroll runs."""
    now = timezone.now()
    current_month = now.month
    current_year = now.year

    # Summary stats
    total_employees = Employee.objects.filter(employment_status='Active').count()

    # Current month payroll run
    current_run = PayrollRun.objects.filter(
        month=current_month, year=current_year
    ).first()

    current_month_total = 0
    paid_count = 0
    pending_count = 0

    if current_run:
        records = PayrollRecord.objects.filter(payroll_run=current_run)
        current_month_total = records.aggregate(total=Sum('net_salary'))['total'] or 0
        paid_count = records.filter(payment_status='Paid').count()
        pending_count = records.filter(payment_status='Pending').count()

    # Recent payroll runs (last 6)
    recent_runs = PayrollRun.objects.select_related('generated_by').order_by('-year', '-month')[:6]

    context = {
        'total_employees': total_employees,
        'current_month_total': current_month_total,
        'paid_count': paid_count,
        'pending_count': pending_count,
        'current_run': current_run,
        'recent_runs': recent_runs,
        'current_month_name': now.strftime('%B %Y'),
    }
    return render(request, 'core/dashboard.html', context)


@login_required
@user_passes_test(is_admin)
def user_list(request):
    """List all system users."""
    users = User.objects.all().order_by('username')
    return render(request, 'core/user_list.html', {'users': users})


@login_required
@user_passes_test(is_admin)
def user_create(request):
    """Create a new user."""
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        password1 = request.POST.get('password1', '')
        password2 = request.POST.get('password2', '')
        is_staff = request.POST.get('is_staff') == 'on'

        # Validation
        if not username or not password1:
            messages.error(request, 'Username and password are required.')
        elif password1 != password2:
            messages.error(request, 'Passwords do not match.')
        elif User.objects.filter(username=username).exists():
            messages.error(request, f'Username "{username}" is already taken.')
        else:
            user = User.objects.create_user(
                username=username,
                email=email,
                first_name=first_name,
                last_name=last_name,
                password=password1,
                is_staff=is_staff,
            )
            messages.success(request, f'User "{username}" created successfully.')
            return redirect('user_list')

    return render(request, 'core/user_form.html', {'action': 'Create'})


@login_required
@user_passes_test(is_admin)
def user_reset_password(request, pk):
    """Reset a user's password."""
    user = get_object_or_404(User, pk=pk)

    if request.method == 'POST':
        password1 = request.POST.get('password1', '')
        password2 = request.POST.get('password2', '')

        if not password1:
            messages.error(request, 'Password cannot be empty.')
        elif password1 != password2:
            messages.error(request, 'Passwords do not match.')
        else:
            user.set_password(password1)
            user.save()
            messages.success(request, f'Password for "{user.username}" has been reset.')
            return redirect('user_list')

    return render(request, 'core/user_reset_password.html', {'target_user': user})


def permission_denied(request, exception=None):
    """Custom 403 handler to show permission denied message."""
    return render(request, 'core/permission_denied.html', status=403)
