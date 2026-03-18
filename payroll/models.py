from django.db import models
from django.contrib.auth.models import User
from employees.models import Employee


MONTH_CHOICES = [
    (1, 'January'), (2, 'February'), (3, 'March'), (4, 'April'),
    (5, 'May'), (6, 'June'), (7, 'July'), (8, 'August'),
    (9, 'September'), (10, 'October'), (11, 'November'), (12, 'December'),
]


class PayrollRun(models.Model):
    """Represents a payroll generation event for a specific month/year."""

    STATUS_CHOICES = [
        ('Draft', 'Draft'),
        ('Finalized', 'Finalized'),
    ]

    month = models.PositiveSmallIntegerField(choices=MONTH_CHOICES)
    year = models.PositiveIntegerField()
    generated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    generated_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='Draft')
    deleted_at = models.DateTimeField(null=True, blank=True)
    deleted_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='deleted_payrolls')
    deletion_reason = models.TextField(blank=True)

    class Meta:
        unique_together = ('month', 'year')
        ordering = ['-year', '-month']

    def __str__(self):
        return f"{self.get_month_display()} {self.year} Payroll ({self.status})"

    @property
    def period_label(self):
        return f"{self.get_month_display()} {self.year}"

    @property
    def is_deleted(self):
        return self.deleted_at is not None

    def total_net_salary(self):
        return self.records.aggregate(
            total=models.Sum('net_salary')
        )['total'] or 0

    def paid_count(self):
        return self.records.filter(payment_status='Paid').count()

    def pending_count(self):
        return self.records.filter(payment_status='Pending').count()

    def total_count(self):
        return self.records.count()


class PayrollRecord(models.Model):
    """Salary record for a single employee in a specific payroll run."""

    PAYMENT_STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Paid', 'Paid'),
    ]

    payroll_run = models.ForeignKey(
        PayrollRun, on_delete=models.CASCADE, related_name='records'
    )
    employee = models.ForeignKey(
        Employee, on_delete=models.CASCADE, related_name='payroll_records'
    )
    basic_salary = models.DecimalField(max_digits=12, decimal_places=2)
    allowance = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    deduction = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    net_salary = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    payment_status = models.CharField(
        max_length=10, choices=PAYMENT_STATUS_CHOICES, default='Pending'
    )
    payment_date = models.DateField(null=True, blank=True)
    payment_method = models.CharField(max_length=20, blank=True)
    remarks = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('payroll_run', 'employee')
        ordering = ['employee__employee_code']

    def __str__(self):
        return f"{self.employee.full_name} – {self.payroll_run.period_label}"

    def save(self, *args, **kwargs):
        # Auto-calculate net salary
        self.net_salary = self.basic_salary + self.allowance - self.deduction
        super().save(*args, **kwargs)

    @property
    def gross_salary(self):
        return self.basic_salary + self.allowance
