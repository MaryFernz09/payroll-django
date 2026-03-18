from django.contrib import admin
from .models import PayrollRun, PayrollRecord


class PayrollRecordInline(admin.TabularInline):
    model = PayrollRecord
    extra = 0
    readonly_fields = ('net_salary',)
    fields = ('employee', 'basic_salary', 'allowance', 'deduction',
              'net_salary', 'payment_status', 'payment_date')


@admin.register(PayrollRun)
class PayrollRunAdmin(admin.ModelAdmin):
    list_display = ('period_label', 'status', 'generated_by', 'generated_at')
    list_filter = ('status', 'year', 'month')
    inlines = [PayrollRecordInline]


@admin.register(PayrollRecord)
class PayrollRecordAdmin(admin.ModelAdmin):
    list_display = ('employee', 'payroll_run', 'basic_salary', 'allowance',
                    'deduction', 'net_salary', 'payment_status')
    list_filter = ('payment_status', 'payroll_run__year', 'payroll_run__month')
    search_fields = ('employee__first_name', 'employee__last_name', 'employee__employee_code')
    readonly_fields = ('net_salary',)
